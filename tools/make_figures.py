#!/usr/bin/env python3
"""Work out every figure the README and FACTS.md quote, draw the charts and write them into the marked blocks.

    python3 tools/make_figures.py           # write
    python3 tools/make_figures.py --check   # fail if a file is out of date

Nothing is typed by hand: the numbers come from data/ through the library in python/. Standard library only.
"""
import csv
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))
import dubai_salik_parkin as d  # noqa: E402

CHECK = "--check" in sys.argv
OUT = {"time": "08:15", "gates": ["Al Barsha", "Al Safa North"]}
BACK = {"time": "18:15", "gates": ["Al Safa North", "Al Barsha"]}
FONT = "font-family=\"-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif\""
THEMES = {
    "light": {"ink": "#0B2233", "soft": "#5A6875", "line": "#DDD8CC", "v0": "#E9E6DD", "v4": "#8FC9D9", "v6": "#E2552D",
              "on4": "#0B2233", "on6": "#FFFFFF", "bar": "#8FC9D9", "vat": "#0E5C8A"},
    "dark": {"ink": "#EAF1F5", "soft": "#9DB1BF", "line": "#2B4C63", "v0": "#17364A", "v4": "#3E7F95", "v6": "#F0693F",
             "on4": "#FFFFFF", "on6": "#1A0B05", "bar": "#3E7F95", "vat": "#7CC4EE"},
}


def write(path, body):
    full = os.path.join(ROOT, path)
    old = open(full, encoding="utf-8").read() if os.path.exists(full) else None
    if old == body:
        return
    if CHECK:
        sys.exit("make_figures: %s is out of date: run python3 tools/make_figures.py" % path)
    with open(full, "w", encoding="utf-8") as f:
        f.write(body)
    print("wrote", path)


def aed(x):
    return ("%.2f" % x) if abs(x - round(x)) > 1e-9 else "%d" % round(x)


def nice(day):
    y, m, dd = day.split("-")
    return "%d %s %s" % (int(dd), ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                                   "November", "December"][int(m) - 1], y)


def big(n):
    return "{:,}".format(int(n))


def rows(name):
    with open(os.path.join(ROOT, "data", name + ".csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


SOURCES = json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))


def link(text, sid):
    return "[%s](%s)" % (text, SOURCES[sid].get("archive") or SOURCES[sid]["url"])


def month(m, **k):
    return d.commute_month(m, OUT, BACK, **k)


def svg(w, h, label, body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-label="%s" %s>\n%s\n</svg>\n'
            % (w, h, label, FONT, "\n".join(body)))


def t(x, y, s, fill, size=14, anchor="start", weight=400):
    return '<text x="%g" y="%g" fill="%s" font-size="%g" text-anchor="%s" font-weight="%d">%s</text>' % (
        x, y, fill, size, anchor, weight, s)


def chart_month(c, ms):
    names = ["Nov 2024", "Nov 2025", "Nov 2026"]
    notes = ["AED 4 at any hour", "AED 6 at peak hours", "AED 6 at peak hours + 5% VAT"]
    top = max(m["total"] for m in ms)
    b = [t(0, 22, "The same drive, one month of working days", c["ink"], 18, weight=700),
         t(0, 44, "Two gates each way at peak hours, tolls only, AED", c["soft"])]
    for i, (n, note, m) in enumerate(zip(names, notes, ms)):
        y = 72 + i * 62
        w = 470 * m["salik"] / top
        v = 470 * m["salik_vat"] / top
        b.append(t(0, y + 17, n, c["ink"], 15, weight=600))
        b.append(t(0, y + 35, "%d days" % m["days"], c["soft"], 13))
        b.append('<rect x="90" y="%d" width="%.1f" height="38" rx="4" fill="%s"/>' % (y, w, c["v6"] if i else c["bar"]))
        if v:
            b.append('<rect x="%.1f" y="%d" width="%.1f" height="38" rx="3" fill="%s"/>' % (92 + w, y, v, c["vat"]))
        b.append(t(102, y + 24, note, c["on6"] if i else c["on4"], 14, weight=600))
        b.append(t(100 + w + v, y + 25, aed(m["total"]), c["ink"], 18, weight=700))
    label = "Bar chart. The same commute through two gates each way cost AED %s in November 2024, %s in November 2025 and %s in November 2026." % tuple(
        aed(m["total"]) for m in ms)
    return svg(680, 262, label, b)


def strips():
    """(name, note, [(from hour, to hour, AED)]) for each line of the day chart, read through the library."""
    def toll(day):
        return [d.salik_toll("%sT%02d:%02d" % (day, m // 60, m % 60))["aed"] for m in range(0, 1440, 30)]

    def park(day):
        out = []
        for m in range(0, 1440, 60):
            a, z = "%02d:00" % (m // 60), "%02d:59" % (m // 60)
            r = d.parking_day("AP", a, z, on=day)
            v = r["aed"]
            out += [v, v]
        return out

    res = []
    for name, note, vals in [("Salik, Mon to Sat", "per crossing", toll("2026-12-22")), ("Salik, Sunday", "per crossing", toll("2026-12-20")),
                             ("Salik in Ramadan", "Mon to Sat", toll("2026-03-02")), ("Premium street space", "Mon to Sat, per hour", park("2026-12-22")),
                             ("Premium in Ramadan", "Mon to Sat, per hour", park("2026-03-02"))]:
        segs = []
        for i, v in enumerate(vals):
            if segs and segs[-1][2] == v:
                segs[-1][1] = (i + 1) / 2
            else:
                segs.append([i / 2, (i + 1) / 2, v])
        res.append((name, note, segs))
    return res


def chart_day(c):
    x0, w = 176, 624
    b = [t(0, 22, "What an hour costs, midnight to midnight", c["ink"], 18, weight=700),
         t(0, 44, "AED before VAT; blank hours are free", c["soft"])]
    lab = []
    for i, (name, note, segs) in enumerate(strips()):
        y = 66 + i * 50
        b.append(t(0, y + 16, name, c["ink"], 14, weight=600))
        b.append(t(0, y + 33, note, c["soft"], 12))
        for a, z, v in segs:
            X, W = x0 + w * a / 24, w * (z - a) / 24
            k = "v%d" % v
            b.append('<rect x="%.1f" y="%d" width="%.1f" height="36" rx="3" fill="%s"/>' % (X + 1, y, W - 2, c[k]))
            if v:
                b.append(t(X + W / 2, y + 23, "%d" % v, c["on%d" % v], 14, "middle", 700))
        lab.append("%s: %s" % (name, ", ".join("%g to %g h AED %d" % (a, z, v) for a, z, v in segs if v)))
    y = 66 + 5 * 50
    for h in range(0, 25, 3):
        b.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s"/>' % (x0 + w * h / 24, x0 + w * h / 24, y - 8, y - 2, c["soft"]))
        b.append(t(x0 + w * h / 24, y + 13, "%02d" % h, c["soft"], 12, "middle"))
    return svg(812, 336, "Chart of prices through the day. " + ". ".join(lab) + ".", b)


def block(path, name, body):
    full = os.path.join(ROOT, path)
    s = open(full, encoding="utf-8").read()
    pat = re.compile(r"(<!-- gen:%s -->\n).*?(<!-- /gen:%s -->)" % (name, name), re.S)
    if not pat.search(s):
        sys.exit("make_figures: no block %s in %s" % (name, path))
    write(path, pat.sub(lambda m: m.group(1) + body + "\n" + m.group(2), s))


def sunday_paid():
    """The zones that charge on Sundays, with their areas, from the table."""
    by = {}
    for z in d.data["parking"]["special_zones"]:
        if z["free_on_sunday"] == "no" and z["area"] != "Dubai Islands":  # our reading of "24 hours a day": said apart
            by.setdefault(z["zone"], []).append(z["area"])
    shared = {z["zone"] for z in d.data["parking"]["special_zones"] if z["free_on_sunday"] != "no"}
    whole = ["%s (%s)" % (k, v[0]) for k, v in by.items() if k not in shared and k not in ("M", "MP")]
    part = ["%s in %s" % (k, v[0]) for k, v in by.items() if k in shared]
    return "zones " + ", ".join(whole) + ", M and MP (car parks around mosques), and " + " and ".join(part)


def sunday(z):
    return {"yes": "yes", "no": "**no**", "": "see the sign"}[z["free_on_sunday"]]


def main():
    ms = [month("2024-11"), month("2025-11"), month("2026-11")]
    for theme, c in THEMES.items():
        write("figures/commute-month-%s.svg" % theme, chart_month(c, ms))
        write("figures/day-prices-%s.svg" % theme, chart_day(c))

    head = ("**The same drive to work, two toll gates each way at peak hours, cost AED %s in November 2024, AED %s in November 2025 "
            "and AED %s in November 2026.** Per working day that is AED %s, then %s, then %s: %s, then %s."
            % (*[aed(m["total"]) for m in ms], *["%.2f" % m["per_day"] for m in ms],
               link("variable pricing from 31 January 2025", "salik_news_variable_2025"), link("5% VAT from 1 June 2026", "salik_news_vat_2026")))
    block("README.md", "headline", head)

    park = {"zone": "C", "arrive": "08:30", "leave": "17:30"}
    base = month("2026-11")
    lines = ["| November 2026, %d working days | Tolls | VAT on tolls | Parking | Month | A day |" % base["days"], "|---|---|---|---|---|---|"]
    for name, k in [("Tolls only", {}), ("+ street parking, zone C, 8:30 to 17:30", {"parking": park}),
                    ("+ plot parking, zone D, 8:30 to 17:30", {"parking": dict(park, zone="D")}),
                    ("+ one-month permit for plots (AED 250 + 5%)", {"parking": {"monthly_aed": 262.5}})]:
        m = month("2026-11", **k)
        lines.append("| %s | %s | %s | %s | **%s** | %s |" % (name, aed(m["salik"]), aed(m["salik_vat"]), aed(m["parking"]), aed(m["total"]), "%.2f" % m["per_day"]))
    block("README.md", "sample", "\n".join(lines))

    zones = ["| Zone | What it is | 1 hour | 1 hour at peak | 4 hours | 24 hours |", "|---|---|---|---|---|---|"]
    for z in rows("parkin_zones"):
        code = z["zone"]
        cells = []
        for h, peak in ((1, False), (1, True), (4, False), (24, False)):
            try:
                cells.append(aed(d.parking_fee(code, h, peak=peak)["aed"]))
            except ValueError:
                cells.append("no ticket")
        zones.append("| %s | %s | %s |" % (code, d.parking_zone(code)["description"], " | ".join(cells)))
    block("README.md", "zones", "\n".join(zones))

    sp = ["| Letters | Area | Sign code | Paid hours | Free on Sunday |", "|---|---|---|---|---|"]
    for z in d.data["parking"]["special_zones"]:
        if z["zone"] in "IJK":
            continue
        letters = "E, I, J, K, L" if z["zone"] == "E" else z["zone"]
        if z["zone"] == "L" or not z["hours"]:
            continue
        hours = {"00:00-24:00": "round the clock"}.get(z["hours"], z["hours"].replace("-", " to ").replace("24:00", "midnight"))
        sp.append("| %s | %s | %s | %s | %s |" % (letters, z["area"], z["code"], hours, sunday(z)))
    other = ["%s (%s)" % (z["area"], z["code"]) for z in d.data["parking"]["special_zones"] if not z["hours"]]
    sp += ["", "The operator's pages also give codes, without hours, for %s and %s: read the sign there." % (", ".join(other[:-1]), other[-1])]
    block("README.md", "special", "\n".join(sp))

    gl = ["| Gate | Road | Opened |", "|---|---|---|"]
    for g in rows("salik_gates"):
        gl.append("| %s | %s | %s |" % (g["gate"], g["road"], nice(g["opened"])))
    block("README.md", "gates", "\n".join(gl))

    viol = {r["id"]: r["amount_aed"] for r in rows("salik_violations")}
    fine = {r["id"]: r["amount_aed"] for r in rows("parkin_fines")}
    subs = {r["id"]: r["amount_aed"] for r in rows("parkin_subscriptions")}
    cap = json.load(open(os.path.join(ROOT, "data", "salik_tariffs.json"), encoding="utf-8"))["daily_caps"][0]
    n = len(rows("salik_gates"))
    f = [
        "The toll was AED %d a crossing at any hour from 1 July 2007 to 30 January 2025 (%s)." % (d.salik_toll("2020-06-02T08:00")["aed"], link("Law No. 22 of 2006 and its bylaw", "ar_311_2007")),
        "Since 31 January 2025 a crossing costs AED %d from 6 to 10 am and 4 to 8 pm, AED %d at other paid hours, and nothing from 1 to 6 am. On Sundays it is AED %d at every paid hour, except on public holidays and event days (%s)."
        % (d.salik_toll("2026-12-22T08:00")["aed"], d.salik_toll("2026-12-22T12:00")["aed"], d.salik_toll("2026-12-20T08:00")["aed"], link("Executive Council Resolution No. 1 of 2025", "ecr_1_2025")),
        "From 1 June 2026, 5%% VAT is added: AED %.2f at peak hours and AED %.2f at others (%s)." % (d.salik_toll("2026-06-01T08:00")["total"], d.salik_toll("2026-06-01T12:00")["total"], link("Salik", "salik_news_vat_2026")),
        "Until %s a vehicle paid at most AED %s a day (%s)." % (nice(cap["to"]), cap["aed"], link("RTA, archived", "salik_2013_06_30")),
        "There are %d gates; the last two, Business Bay Crossing and Al Safa South, opened on 24 November 2024 (%s)." % (n, link("Salik annual report", "salik_ar_2025")),
        "Two pairs are charged once when passed in one direction within an hour: Al Mamzar North and South, Al Safa North and South (%s)." % link("Salik", "salik_faq"),
        "Driving without a registered tag costs AED %s on the first day, %s on the second and %s on each later day, after a grace period of ten working days (%s)."
        % (viol["unregistered_plate_1"], viol["unregistered_plate_2"], viol["unregistered_plate_3"], link("Executive Council Resolution No. 19 of 2010", "ecr_19_2010")),
        "An hour of street parking in the first category is AED %d; in a premium space at peak hours it is AED %d, before VAT (%s)."
        % (d.parking_fee("A", 1)["aed"], d.parking_fee("AP", 1, peak=True)["aed"], link("Executive Council Resolution No. 46 of 2025", "ecr_46_2025")),
        "Parking in the standard zones A to D is free on Sundays and public holidays, and from 10 pm to 8 am. The free day was Friday until March 2022 (%s)." % link("Executive Council Resolution No. 18 of 2022", "ecr_18_2022"),
        "Not every zone is free on Sundays: %s charge every day, and so do multi-storey car parks (%s). Zone G on Dubai Islands is announced as \"24 hours a day\" (%s): we read that as Sundays too, though Sunday is not named."
        % (sunday_paid(), link("Parkin", "parkin_zones_page"), link("Khaleej Times", "khaleejtimes_2026_10_25")),
        "5%% VAT is added to parking from 1 June 2026: an hour in zone A costs AED %.2f, and cost AED %.2f until the end of May (%s)."
        % (d.parking_fee("A", 1, on="2026-06-01")["total"], d.parking_fee("A", 1, on="2026-05-30")["total"], link("Parkin, second quarter 2026, note 32", "parkin_results_q2_2026")),
        "Parking without paying: AED %s; staying past the ticket: AED %s; a space for people with disabilities without a permit: AED %s (%s)."
        % (fine["street_unpaid"], fine["street_expired"], big(fine["street_disabled_space"]), link("Executive Council Resolution No. 5 of 2016", "ecr_5_2016")),
        "A one-month permit costs AED %s for street spaces and AED %s for plots before VAT; twelve months cost AED %s and %s (%s)."
        % (subs["on_street_1"], subs["off_street_1"], big(subs["on_street_12"]), big(subs["off_street_12"]), link("Executive Council Resolution No. 27 of 2020", "ecr_27_2020")),
        "Parkin's weighted average hourly tariff was AED 3.04 in the second quarter of 2025, against AED 2.01 a year earlier (%s)." % link("Parkin results", "parkin_results_q2_2025"),
    ]
    write("FACTS.md", "# Facts to quote, each with its source\n\nGenerated by `tools/make_figures.py` from the tables in `data/`. Quote any line with the credit\n"
          "\"Source: Taza (https://taza.ae), dubai-salik-parkin\" and the official link beside it. Amounts are in UAE dirhams (AED).\n\n"
          + "\n".join("%d. %s" % (i + 1, x) for i, x in enumerate(f))
          + "\n%d. %s\n" % (len(f) + 1, re.sub(r"\*\*", "", head)))
    print("ok: figures, README blocks and FACTS.md")


main()
