#!/usr/bin/env python3
"""Once a month: are the official pages still there, and do they still say what the tables say?

    python3 tools/check_sources.py [--report report.md] [--record]

Three checks:
  1. Parkin's zone table (source `parkin_general_info`) is read and compared with data/: the fee of every ticket in the
     standard zones with VAT, the paid hours and the days of every zone, and the list of zone letters. Only the
     differences are reported; nothing of the page is kept.
  2. Every other address in data/sources.json is asked whether it still answers.
  3. Salik's terms of use do not allow programs to read or monitor its site, so its pages are NOT read here. The report
     says so, with the day each was last opened in a browser (data/hand_checks.csv), and asks a person to read them when that
     day is more than 35 days ago.

A page that cannot be read is reported, never passed over. `--record` writes the outcome to data/last_check.json.
It always exits 0: the monthly workflow turns the report into an issue for a person. Standard library only.
"""
import concurrent.futures
import csv
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (compatible; dubai-salik-parkin source check; +https://github.com/taza-ae/dubai-salik-parkin)"
BY_HAND = ("salik.ae",)
PARKIN = "parkin_general_info"
HAND_DAYS = 35


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8", newline="") as f:
        return json.load(f) if name.endswith(".json") else list(csv.DictReader(f))


# ---------------------------------------------------------------- 1. the zone table of Parkin

def field(part, name):
    m = re.search(r'field--name-field-%s .*?field__item">(.*?)</div>' % name, part, re.S)
    return re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""


def clock(text):
    """'8AM -10PM', '8:00am to 11:59pm', '24 Hours' -> '08:00-22:00', '08:00-24:00', '00:00-24:00'; None if unclear."""
    low = text.lower().replace(" ", "")
    if low.startswith("24"):
        return "00:00-24:00"
    out = []
    for h, m, half in re.findall(r"(\d{1,2})(?::(\d{2}))?(am|pm)?", low):
        h, m = int(h), int(m or 0)
        if half == "pm" and h < 12:
            h += 12
        if half == "am" and h == 12:
            h = 0
        out.append(h * 60 + m)
    if len(out) != 2:
        return None
    if out[1] in (0, 1439):
        out[1] = 1440
    return "%02d:%02d-%02d:%02d" % (divmod(out[0], 60) + divmod(out[1], 60))


def days(text):
    low = re.sub(r"\s+", "", text.lower())
    if low in ("everyday", "mondaytosunday", "monday-sunday"):
        return "every day"
    return "mon-sat" if low in ("mondaytosaturday", "monday-saturday") else None


def tables(page):
    """[{letters, area, hours, days, fees: {hours: (off_peak, peak)}}] of the zones on the page."""
    out = []
    for part in page.split("paragraph--type--time-table ")[1:]:
        title, sub = field(part, "time-table-title"), field(part, "time-table-sub-title")
        code = re.search(r"code\s+([A-Z]{1,2})\s*\)?$", sub, re.I)
        if not code:
            continue  # shopping malls and multi-storey car parks
        fees = {}
        for cell in part.split("field--name-field-cell ")[1:]:
            c = [html.unescape(x).strip() for x in re.findall(r'field__item">([^<]*)</div>', cell)]
            size = re.match(r"([\d.]+)\s*(hour|minute)", c[0], re.I) if len(c) == 3 else None
            if size:
                try:
                    n = float(size.group(1)) / (60 if size.group(2).lower() == "minute" else 1)
                    fees[n] = (float(c[1]), float(c[2]))
                except ValueError:
                    pass
        out.append({"title": title, "letters": code.group(1).upper(), "area": sub, "fees": fees,
                    "hours": clock(field(part, "time-slot")), "days": days(field(part, "day-slot"))})
    return out


def words(area):
    skip = {"zone", "code", "dubai", "al", "and", "the", "first", "second", "city", "parks", "car", "around"}
    return {w for w in re.findall(r"[a-z]{3,}", area.lower()) if w not in skip}


def compare_parkin(page):
    """What differs between the page and data/. Raises ValueError when the page does not hold the table."""
    found = tables(page)
    letters = {t["letters"] for t in found}
    standard = {z["zone"] for z in load("parkin_zones.csv") if z["zone"] != "MS"}
    if len(found) < 15 or not standard <= letters or any(not t["fees"] for t in found):
        raise ValueError("the zone table was not found on the page (%d zones read)" % len(found))
    diff = []
    vat = 1 + load("parkin_rules.json")["vat"]["rate"]
    fares = {}
    for r in load("parkin_tariffs.csv"):
        fares.setdefault(r["zone"], {})[float(r["hours"])] = (float(r["off_peak_aed"]), float(r["peak_aed"]))
    special = load("parkin_special_zones.csv")
    for t in found:
        z = t["letters"]
        if t["hours"] is None or t["days"] is None:
            diff.append("zone %s (%s): the hours or days could not be read" % (z, t["area"]))
            continue
        if z in standard:
            if (t["hours"], t["days"]) != ("08:00-22:00", "mon-sat"):
                diff.append("zone %s: the page says %s, %s" % (z, t["hours"], t["days"]))
            for n, pair in sorted(t["fees"].items()):
                ours = fares[z].get(24.0 if n == 14 else n)  # the page calls the day ticket 14 hours
                if ours is None:
                    if n <= 4:
                        diff.append("zone %s: a %g-hour ticket is on the page, not in the table" % (z, n))
                elif any(abs(a * vat - b) > 0.011 for a, b in zip(ours, pair)):
                    diff.append("zone %s, %g h: the page says %s, the table with VAT %s"
                                % (z, n, pair, tuple(round(a * vat, 2) for a in ours)))
            continue
        same = [s for s in special if s["zone"] == z and s["hours"]]
        near = [s for s in same if words(s["area"]) & words(t["area"])] or same
        if not near:
            diff.append("zone %s (%s) is on the page, not in the table" % (z, t["area"]))
        elif not any((s["hours"], s["days"]) == (t["hours"], t["days"]) for s in near):
            diff.append("zone %s (%s): the page says %s, %s; the table %s, %s"
                        % (z, t["area"], t["hours"], t["days"], near[0]["hours"], near[0]["days"]))
    on_page = {s["zone"] for s in special if PARKIN in s["sources"].split()}
    for z in sorted(on_page - letters):
        diff.append("zone %s is in the table, no longer on the page" % z)
    return diff


# ---------------------------------------------------------------- 2. addresses, 3. pages for a person

def get(url, limit=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
        return r.status, r.read(limit) if limit else r.read()


def ask(item):
    sid, url = item
    try:
        return sid, url, get(url, 256)[0], ""
    except urllib.error.HTTPError as e:
        return sid, url, e.code, ""
    except Exception as e:  # DNS, TLS, timeout
        return sid, url, 0, str(e)[:90]


def ask_site(items, pause=5):
    """The addresses of one site, one at a time with a pause; a busy or silent answer gets one more try a minute later."""
    out = []
    for i, item in enumerate(items):
        time.sleep(pause if i else 0)
        got = ask(item)
        if got[2] in (0, 429) or got[2] >= 500:
            time.sleep(pause * 12)
            got = ask(item)
        out.append(got)
    return out


def by_hand(sources, today):
    """[(id, address, day last read or None, overdue)] for the pages programs may not read."""
    seen = {}
    for r in load("hand_checks.csv"):
        for sid in r["pages"].split():
            seen[sid] = max(seen.get(sid, ""), r["date"])
    out = []
    for sid, s in sorted(sources.items()):
        if s.get("archive") or not s["url"].split("/")[2].endswith(BY_HAND):
            continue
        last = seen.get(sid)
        old = last is None or (today - datetime.date(*map(int, last.split("-")))).days > HAND_DAYS
        out.append((sid, s["url"], last, old))
    return out


def report(parkin, res, hand):
    """The text of the issue, or '' when there is nothing for a person to do."""
    out = []
    if parkin["state"] == "not read":
        out += ["### Parkin's zone table could NOT be read", "", parkin["detail"],
                "- [ ] open %s and compare it with the tables by hand" % parkin["url"], ""]
    elif parkin["state"] == "differs":
        out += ["### Parkin's zone table differs from ours", ""] + ["- [ ] " + d for d in parkin["differences"]]
        out += ["", parkin["url"], ""]
    odd = [r for r in res if not 200 <= r[2] < 400]
    if odd:
        out += ["### Addresses that did not answer", ""] + ["- [ ] `%s` %s (%s %s)" % r for r in odd] + [""]
    due = [h for h in hand if h[3]]
    if due:
        out += ["### Salik's pages were NOT read by this check", "",
                "The site's terms do not allow programs. A person should open each page, compare it with the tables and add",
                "a line to `data/hand_checks.csv`.", ""]
        out += ["- [ ] `%s` %s (last opened in a browser: %s)" % (h[0], h[1], h[2] or "never") for h in due]
    return "\n".join(out).strip()


def main():
    src = load("sources.json")
    today = datetime.date.today()
    url = src[PARKIN]["url"]
    try:
        diff = compare_parkin(get(url)[1].decode("utf-8", "replace"))
        parkin = {"state": "differs" if diff else "agrees", "differences": diff, "url": url}
    except Exception as e:  # network, HTTP, or a page without the table
        parkin = {"state": "not read", "detail": str(e)[:200], "url": url}
    hand = by_hand(src, today)
    skip = {h[0] for h in hand} | {PARKIN}
    # a page that is gone is cited through its dated copy
    auto = [(sid, s.get("archive") or s["url"]) for sid, s in sorted(src.items()) if sid not in skip]
    sites = {}
    for item in auto:
        sites.setdefault(urllib.parse.urlsplit(item[1]).netloc, []).append(item)
    with concurrent.futures.ThreadPoolExecutor(max(1, len(sites))) as pool:
        res = [r for part in pool.map(ask_site, sites.values()) for r in part]
    # sites known to refuse programs (read: browser) say 403 while the page is still there for people
    refused = [r for r in res if r[2] == 403 and src[r[0]]["read"] == "browser"]
    odd = [r for r in res if r not in refused and not 200 <= r[2] < 400]
    print("Parkin's zone table:", parkin["state"], parkin.get("detail", ""))
    for d in parkin.get("differences", []):
        print("  ", d)
    print("%d other addresses: %d answered, %d refuse programs as before, %d did not answer" % (
        len(res), len(res) - len(odd) - len(refused), len(refused), len(odd)))
    for r in odd:
        print("  ", *r)
    print("%d pages of Salik not read by this program (its terms forbid that); %d due for a person" % (
        len(hand), sum(1 for h in hand if h[3])))
    if "--report" in sys.argv:
        with open(sys.argv[sys.argv.index("--report") + 1], "w", encoding="utf-8") as f:
            f.write(report(parkin, [r for r in res if r not in refused], hand))
    if "--record" in sys.argv:
        out = {"date": today.isoformat(), "parkin_zone_table": parkin["state"],
               "addresses_asked": len(res), "addresses_answered": len(res) - len(odd) - len(refused),
               "addresses_refusing_programs": len(refused),
               "salik_pages": "not read by this check, opened in a browser instead",
               "salik_pages_last_opened": min((h[2] or "never") for h in hand)}
        with open(os.path.join(ROOT, "data", "last_check.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
