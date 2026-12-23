#!/usr/bin/env python3
"""Build everything that is generated from data/: the bundle the two libraries read, SOURCES.md and FACTS.md.

    python3 tools/build.py           # write the generated files
    python3 tools/build.py --check   # fail if a generated file is out of date or a record breaks a rule

Rules checked on every run:
  * every record names at least one source id, and every source id exists in data/sources.json;
  * every source has a publisher, an address, the day it was checked and how it can be read;
  * dates are ISO dates, periods do not overlap, schedules cover all 24 hours;
  * every zone in the fare table exists in the zone table, and the other way round; a longer ticket never costs
    less than a shorter one; peak hours lie inside paid hours.

Standard library only.
"""
import csv
import datetime
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DAYNAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def rows(name):
    with open(os.path.join(D, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load(name):
    with open(os.path.join(D, name), encoding="utf-8") as f:
        return json.load(f)


def num(x):
    v = float(x)
    return int(v) if v == int(v) else v


def src_list(cell):
    return [s for s in re.split(r"[;\s]+", cell.strip()) if s]


def fail(msg):
    sys.exit("build: " + msg)


def check_date(value, where, optional=False):
    if (value in ("", None)) and optional:
        return
    if not ISO.match(value or ""):
        fail("%s: %r is not a date" % (where, value))
    datetime.date(*[int(p) for p in value.split("-")])


def mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def bundle():
    sources = load("sources.json")
    for sid, s in sources.items():
        for key in ("title", "publisher", "url", "checked", "read"):
            if not s.get(key):
                fail("source %s has no %s" % (sid, key))
        check_date(s["checked"], "source " + sid)
        if s["read"] not in ("script", "browser", "pdf", "archive"):
            fail("source %s: read must be script, browser, pdf or archive" % sid)
    used = set()

    def need(ids, where):
        if not ids:
            fail("%s names no source" % where)
        for i in ids:
            if i not in sources:
                fail("%s names unknown source %r" % (where, i))
            used.add(i)

    # ---- Salik
    gates = []
    for r in rows("salik_gates.csv"):
        check_date(r["opened"], "gate " + r["gate"])
        need(src_list(r["sources"]), "gate " + r["gate"])
        gates.append({"gate": r["gate"], "also": [a for a in r["also"].split("|") if a], "road": r["road"],
                      "opened": r["opened"], "opened_source": r["opened_source"],
                      "sources": src_list(r["sources"]), "note": r["note"]})
    gates.sort(key=lambda g: (g["opened"], g["gate"]))
    names = set(g["gate"] for g in gates)

    t = load("salik_tariffs.json")
    prev_to = None
    for p in t["periods"]:
        check_date(p["from"], "period " + p["id"])
        check_date(p["to"], "period " + p["id"], optional=True)
        need(p["sources"], "period " + p["id"])
        if prev_to is not None:
            nxt = datetime.date(*map(int, prev_to.split("-"))) + datetime.timedelta(days=1)
            if nxt.isoformat() != p["from"]:
                fail("period %s does not start the day after the one before" % p["id"])
        prev_to = p["to"]
        if p["type"] == "variable" and p["schedule"] not in t["schedules"]:
            fail("period %s: unknown schedule" % p["id"])
    if prev_to is not None:
        fail("the last tariff period must be open-ended")
    for sid, s in t["schedules"].items():
        need(s["sources"], "schedule " + sid)
        for season in ("normal", "ramadan"):
            for kind in ("mon_sat", "sunday"):
                covered = 0
                for a, b, band, aed in s[season][kind]:
                    span = mins(b) - mins(a)
                    covered += span if span > 0 else span + 1440
                if covered != 1440:
                    fail("schedule %s %s %s covers %d minutes, not 1440" % (sid, season, kind, covered))
    for group in ("pairs", "daily_caps", "free_windows"):
        for r in t[group]:
            check_date(r["from"], "%s %s" % (group, r["id"]))
            check_date(r["to"], "%s %s" % (group, r["id"]), optional=True)
            need(r["sources"], "%s %s" % (group, r["id"]))
            for g in r.get("gates", [r["gate"]] if "gate" in r else []):
                if g not in names:
                    fail("%s %s: unknown gate %s" % (group, r["id"], g))
            for span in r.get("weekly", []):
                if span[0] not in DAYNAMES or span[2] not in DAYNAMES:
                    fail("%s %s: unknown day in %s" % (group, r["id"], span))
                mins(span[1]), mins(span[3])

    def table(name, key_dates=(), numbers=()):
        out = []
        for r in rows(name):
            need(src_list(r["sources"]), "%s: %s" % (name, list(r.values())[0]))
            for k in key_dates:
                check_date(r[k], "%s %s" % (name, k), optional=True)
            rec = dict(r)
            rec["sources"] = src_list(r["sources"])
            for k in numbers:
                rec[k] = num(r[k]) if r[k] != "" else None
            out.append(rec)
        return out

    violations = table("salik_violations.csv", numbers=("amount_aed",))
    fees = table("salik_fees.csv", numbers=("amount_aed",))
    salik_events = table("salik_history.csv", key_dates=("date",))
    ramadan = table("ramadan.csv", key_dates=("start", "end"))

    # ---- parking
    zones = []
    for r in rows("parkin_zones.csv"):
        need(src_list(r["sources"]), "zone " + r["zone"])
        zones.append({"zone": r["zone"], "category": r["category"], "kind": r["kind"],
                      "premium": r["premium"] == "yes", "always": r["always"] == "yes",
                      "description": r["description"], "sources": src_list(r["sources"]), "note": r["note"]})
    tariffs = []
    for r in rows("parkin_tariffs.csv"):
        need(src_list(r["sources"]), "fare %s %s" % (r["zone"], r["hours"]))
        tariffs.append({"zone": r["zone"], "hours": num(r["hours"]), "off_peak_aed": num(r["off_peak_aed"]),
                        "peak_aed": num(r["peak_aed"]), "sources": src_list(r["sources"])})
    zt, zz = set(x["zone"] for x in tariffs), set(z["zone"] for z in zones)
    if zt != zz:
        fail("zones and tariffs differ: %s" % sorted(zt ^ zz))
    for z in zones:
        mine = sorted((x for x in tariffs if x["zone"] == z["zone"]), key=lambda x: x["hours"])
        for x, y in zip(mine, mine[1:]):
            if y["off_peak_aed"] < x["off_peak_aed"] or y["peak_aed"] < x["peak_aed"]:
                fail("zone %s: a longer ticket is cheaper than a shorter one" % z["zone"])
        if any(x["peak_aed"] < x["off_peak_aed"] for x in mine):
            fail("zone %s: a peak fare below the off-peak fare" % z["zone"])
    park = load("parkin_rules.json")
    for season in ("normal", "ramadan"):
        for a_, b_ in park["hours"][season]["peak"]:
            if not any(mins(pa) <= mins(a_) and mins(b_) <= mins(pb) for pa, pb in park["hours"][season]["paid"]):
                fail("parking %s: peak hours outside paid hours" % season)
    need(park["hours"]["sources"], "parking hours")
    need(park["vat"]["sources"], "parking VAT")
    special = table("parkin_special_zones.csv")
    fines = table("parkin_fines.csv", numbers=("amount_aed",))
    cards = table("parkin_subscriptions.csv", numbers=("months", "amount_aed"))
    parking_events = table("parkin_history.csv", key_dates=("date",))
    fare_history = table("parkin_tariff_history.csv", key_dates=("from", "to"),
                         numbers=("hours", "fee_aed"))

    unused = sorted(set(sources) - used)
    if unused:
        fail("sources never used: %s" % ", ".join(unused))

    checked = max(s["checked"] for s in sources.values())
    return {
        "name": "dubai-salik-parkin", "version": load("meta.json")["version"], "checked": checked,
        "credit": "Source: Taza (https://taza.ae), dubai-salik-parkin",
        "salik": {"gates": gates, "periods": t["periods"], "schedules": t["schedules"], "pairs": t["pairs"],
                  "daily_caps": t["daily_caps"], "free_windows": t["free_windows"], "violations": violations,
                  "fees": fees, "history": salik_events},
        "parking": {"zones": zones, "tariffs": tariffs, "hours": park["hours"], "vat": park["vat"],
                    "special_zones": special, "fines": fines, "subscriptions": cards, "history": parking_events,
                    "tariff_history": fare_history},
        "ramadan": ramadan,
        "sources": sources,
    }


def sources_md(b):
    out = io.StringIO()
    w = out.write
    w("# Sources\n\n")
    w("Every record in `data/` names the sources below by id. `read` says how the page can be read: `script` (a plain\n"
      "request works), `browser` (the site refuses scripts or draws its text in the browser, so a person reads it),\n"
      "`pdf`, or `archive` (the page is gone and a dated copy in the Internet Archive is cited).\n\n"
      "Generated by `tools/build.py` from `data/sources.json`. Do not edit by hand.\n\n")
    w("| id | Publisher | Document | Dated | Checked | Read | Reuse terms |\n|---|---|---|---|---|---|---|\n")
    for sid in sorted(b["sources"]):
        s = b["sources"][sid]
        link = "[%s](%s)" % (s["title"].replace("|", "/"), s.get("archive") or s["url"])
        if s.get("archive"):
            link += " (archived copy; the page itself is gone)"
        w("| `%s` | %s | %s | %s | %s | %s | %s |\n" % (sid, s["publisher"], link, s.get("date") or "", s["checked"],
                                                    s["read"], s.get("terms", "")))
    w("\n## Reuse terms, in short\n\n")
    for line in load("meta.json")["terms_notes"]:
        w("- %s\n" % line)
    return out.getvalue()


def write(path, text, check):
    full = os.path.join(ROOT, path)
    old = open(full, encoding="utf-8").read() if os.path.exists(full) else None
    if old == text:
        return False
    if check:
        fail("%s is out of date: run python3 tools/build.py" % path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", path)
    return True


def main():
    check = "--check" in sys.argv
    b = bundle()
    js = json.dumps(b, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    write("python/dubai_salik_parkin/data.json", js, check)
    write("data.json", js, check)
    mod = "// Generated by tools/build.py from data/. Do not edit by hand.\nexport const data = " + js.rstrip("\n") + ";\n"
    write("js/src/data.js", mod, check)
    write("docs/js/data.js", mod, check)
    src = open(os.path.join(ROOT, "js/src/index.js"), encoding="utf-8").read()
    write("docs/js/index.js", src, check)
    write("SOURCES.md", sources_md(b), check)
    print("ok: %d gates, %d tariff periods, %d parking zones, %d ticket fares, %d sources, checked %s" % (
        len(b["salik"]["gates"]), len(b["salik"]["periods"]), len(b["parking"]["zones"]),
        len(b["parking"]["tariffs"]), len(b["sources"]), b["checked"]))


if __name__ == "__main__":
    main()
