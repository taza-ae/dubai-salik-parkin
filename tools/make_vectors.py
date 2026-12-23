#!/usr/bin/env python3
"""Write tests/vectors.json: inputs and the answers of the Python library, which the JavaScript library must match.

    python3 tools/make_vectors.py           # write the file
    python3 tools/make_vectors.py --check   # fail if the file is out of date

The inputs are drawn with a fixed seed, so the file changes only when the data or the rules change. The cases
written by hand, each with the reason for its answer, are in tests/golden.json and are never generated.
"""
import datetime
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))
import dubai_salik_parkin as dsp  # noqa: E402


def main():
    rnd = random.Random(20261223)
    data = dsp.data
    first = datetime.date(*[int(p) for p in data["salik"]["periods"][0]["from"].split("-")])
    last = datetime.date(*[int(p) for p in data["checked"].split("-")]) + datetime.timedelta(days=400)
    span = (last - first).days
    names = [g["gate"] for g in data["salik"]["gates"]]
    zones = [z["zone"] for z in data["parking"]["zones"]]

    def day():
        return first + datetime.timedelta(days=rnd.randrange(span))

    def clock():
        return "%02d:%02d" % (rnd.randrange(24), rnd.choice((0, 0, 15, 30, 45, 59)))

    def open_gates(d):
        return [g["gate"] for g in data["salik"]["gates"] if g["opened"] <= d.isoformat()]

    tolls, trips, stays, months = [], [], [], []
    while len(tolls) < 400:
        d = day()
        when = "%sT%s" % (d.isoformat(), clock())
        kw = {"ramadan": rnd.choice((None, None, True, False)), "holiday_or_event": rnd.random() < 0.15}
        gate = rnd.choice([None] + open_gates(d))
        tolls.append({"when": when, "gate": gate, "ramadan": kw["ramadan"], "holiday_or_event": kw["holiday_or_event"],
                      "answer": dsp.salik_toll(when, gate, **kw)})
    while len(trips) < 300:
        d = day()
        avail = open_gates(d)
        legs = []
        for _ in range(rnd.choice((1, 2, 2, 3, 8))):
            k = rnd.randint(1, min(4, len(avail)))
            legs.append({"time": "%sT%s" % (d.isoformat(), clock()), "gates": rnd.sample(avail, k)})
        legs.sort(key=lambda leg: leg["time"])
        ram = rnd.choice((None, None, True, False))
        trips.append({"legs": legs, "ramadan": ram, "answer": dsp.salik_trip(legs, ramadan=ram)})
    park_first = datetime.date(*[int(p) for p in data["parking"]["hours"]["from"].split("-")])
    while len(stays) < 400:
        d = park_first + datetime.timedelta(days=rnd.randrange((last - park_first).days))
        a = rnd.randrange(0, 23 * 60, 5)
        b = min(a + rnd.choice((10, 25, 30, 45, 60, 90, 120, 185, 240, 300, 480, 600, 840)), 24 * 60 - 1)
        z = rnd.choice(zones)
        arrive, leave = "%02d:%02d" % divmod(a, 60), "%02d:%02d" % divmod(b, 60)
        hol = [d.isoformat()] if rnd.random() < 0.1 else []
        ram = rnd.choice((None, None, True, False))
        stays.append({"zone": z, "arrive": arrive, "leave": leave, "on": d.isoformat(), "holidays": hol,
                      "ramadan": ram,
                      "answer": dsp.parking_day(z, arrive, leave, on=d, holidays=hol, ramadan=ram)})
    while len(months) < 120:
        d = day()
        month = d.isoformat()[:7]
        avail = open_gates(d.replace(day=1))
        if not avail:
            continue
        out = {"time": "%02d:%02d" % (rnd.randrange(5, 11), rnd.choice((0, 15, 30, 45))),
               "gates": rnd.sample(avail, rnd.randint(0, min(3, len(avail))))}
        back = rnd.choice((None, {"time": "%02d:%02d" % (rnd.randrange(15, 23), rnd.choice((0, 15, 30, 45))),
                                  "gates": rnd.sample(avail, rnd.randint(0, min(3, len(avail))))}))
        days = rnd.choice((["mon", "tue", "wed", "thu", "fri"], ["mon", "tue", "wed", "thu", "fri", "sat"],
                           ["sun", "mon", "tue", "wed", "thu"], ["tue", "thu"], list(dsp.DAYS)))
        parking = rnd.choice((None, {"monthly_aed": rnd.choice((262.5, 525, 300))},
                              {"zone": rnd.choice(zones), "arrive": "08:30", "leave": rnd.choice(("12:30", "18:00"))}))
        if parking and "zone" in parking and month + "-01" < park_first.isoformat():
            parking = None
        hol = ["%s-%02d" % (month, rnd.randint(1, 28))] if rnd.random() < 0.3 else []
        leave_days = rnd.choice((0, 0, 0, 2, 5))
        months.append({"month": month, "out": out, "back": back, "days": days, "parking": parking,
                       "holidays": hol, "leave_days": leave_days,
                       "answer": dsp.commute_month(month, out, back, days=days, parking=parking, holidays=hol,
                                                   leave_days=leave_days)})
    for m in months:
        del m["answer"]["lines"]   # the totals are enough; the lines would make the file ten times larger
    body = json.dumps({"data_checked": data["checked"], "salik_toll": tolls, "salik_trip": trips,
                       "parking_day": stays, "commute_month": months}, ensure_ascii=False, indent=None,
                      separators=(",", ":"), sort_keys=True) + "\n"
    path = os.path.join(ROOT, "tests", "vectors.json")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old == body:
        print("tests/vectors.json is up to date")
        return
    if "--check" in sys.argv:
        sys.exit("tests/vectors.json is out of date: run python3 tools/make_vectors.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    print("wrote tests/vectors.json: %d tolls, %d trips, %d stays, %d months" % (len(tolls), len(trips), len(stays),
                                                                                 len(months)))


if __name__ == "__main__":
    main()
