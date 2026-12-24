"""Dubai road tolls (Salik) and public parking (Parkin): tariffs, rules and what a commute costs.

Every figure comes from data/ in the repository, where each record names its official source and the day it was
checked. Times are Dubai local time (UTC+4, no daylight saving). Money is in UAE dirhams (AED).

    >>> from dubai_salik_parkin import salik_toll, commute_month
    >>> salik_toll("2026-12-21T08:15")["total"]
    6.3
"""
import calendar
import datetime as _dt
import json
import os

__version__ = "1.1.0"
__all__ = [
    "data", "salik_toll", "salik_trip", "salik_period", "is_ramadan", "gates", "parking_zone", "parking_fee",
    "parking_day", "commute_month", "DAYS",
]

with open(os.path.join(os.path.dirname(__file__), "data.json"), encoding="utf-8") as _f:
    data = json.load(_f)

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


# ---------------------------------------------------------------- helpers

def _when(value):
    """A datetime from a datetime or an ISO string such as '2026-12-21T08:15' or '2026-12-21 08:15'."""
    if isinstance(value, _dt.datetime):
        return value.replace(tzinfo=None)
    return _dt.datetime.strptime(str(value).replace("T", " ")[:16], "%Y-%m-%d %H:%M")


def _date(value):
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    return _dt.date(*[int(p) for p in str(value)[:10].split("-")])


def _minutes(hhmm):
    h, m = str(hhmm).split(":")
    return int(h) * 60 + int(m)


def _aed(fils):
    return round(fils / 100.0, 2)


def _in(day, start, end):
    """True if the ISO date `day` is inside start..end (end may be None for 'still in force')."""
    return start <= day and (end is None or day <= end)


def _vat_fils(fils, rate):
    return int(round(fils * rate + 1e-9))


# ---------------------------------------------------------------- Salik

def gates(on=None):
    """Toll gates open on a day (default: the day the data was checked), in order of opening."""
    day = _date(on).isoformat() if on else data["checked"]
    return [g for g in data["salik"]["gates"] if g["opened"] <= day]


def _gate(name, day):
    key = str(name).strip().lower()
    for g in data["salik"]["gates"]:
        names = [g["gate"].lower()] + [a.lower() for a in g.get("also", [])]
        if key in names:
            if g["opened"] > day:
                raise ValueError("%s opened on %s, after %s" % (g["gate"], g["opened"], day))
            return g
    raise ValueError("unknown Salik gate: %r" % (name,))


def is_ramadan(on):
    """True, False, or None when the month's dates for that year are not in data/ramadan.csv."""
    day = _date(on).isoformat()
    years = set()
    for r in data["ramadan"]:
        years.add(r["start"][:4])
        if r["start"] <= day <= r["end"]:
            return True
    return False if day[:4] in years else None


def salik_period(on):
    """The tariff period in force on a day."""
    day = _date(on).isoformat()
    for p in data["salik"]["periods"]:
        if _in(day, p["from"], p["to"]):
            return p
    raise ValueError("no Salik toll on %s: the first gates opened on %s" % (day, data["salik"]["periods"][0]["from"]))


def _free_window(gate, t, day):
    """A gate-specific free window in force at that moment (Al Maktoum Bridge before 2025), or None.

    Each window is a list of weekly spans [from_day, 'HH:MM', to_day, 'HH:MM'], the end not included.
    """
    now = day.weekday() * 1440 + t
    for w in data["salik"]["free_windows"]:
        if w["gate"] != gate or not _in(day.isoformat(), w["from"], w["to"]):
            continue
        for d1, t1, d2, t2 in w["weekly"]:
            start = DAYS.index(d1) * 1440 + _minutes(t1)
            end = DAYS.index(d2) * 1440 + _minutes(t2)
            if (start <= now < end) if start < end else (now >= start or now < end):
                return w
    return None


def salik_toll(when, gate=None, ramadan=None, holiday_or_event=False):
    """Toll for one crossing of one gate at a moment in time.

    when: datetime or 'YYYY-MM-DDTHH:MM', Dubai time.
    gate: optional gate name; needed only for gate-specific rules of the past (Al Maktoum Bridge free hours).
    ramadan: True/False, or None to look the date up in data/ramadan.csv.
    holiday_or_event: True if the day is a public holiday or a public event day; Salik's Sunday rate
        does not apply then.
    Returns a dict: aed (before VAT), vat, total, band, period, ramadan.
    """
    w = _when(when)
    day = w.date()
    p = salik_period(day)
    t = w.hour * 60 + w.minute
    if gate is not None:
        g = _gate(gate, day.isoformat())
        if _free_window(g["gate"], t, day):
            return {"aed": 0.0, "vat": 0.0, "total": 0.0, "band": "free_window", "period": p["id"], "ramadan": False}
    if p["type"] == "flat":
        fils, band, ram = int(round(p["toll"] * 100)), "flat", False
    else:
        ram = is_ramadan(day) if ramadan is None else bool(ramadan)
        sched = data["salik"]["schedules"][p["schedule"]]["ramadan" if ram else "normal"]
        sunday = day.weekday() == 6 and not holiday_or_event
        fils, band = None, None
        for start, end, name, aed in sched["sunday" if sunday else "mon_sat"]:
            a, b = _minutes(start), _minutes(end)
            if (a <= t < b) if a < b else (t >= a or t < b):
                fils, band = int(round(aed * 100)), name
                break
        if fils is None:
            raise ValueError("no band for %s" % w)
    vat = _vat_fils(fils, p["vat"])
    return {"aed": _aed(fils), "vat": _aed(vat), "total": _aed(fils + vat), "band": band, "period": p["id"],
            "ramadan": bool(ram)}


def salik_trip(legs, ramadan=None, holiday_or_event=False):
    """Tolls for one vehicle's day: a list of legs, each {'time': 'YYYY-MM-DDTHH:MM', 'gates': [...]}.

    All gates of a leg are taken as crossed at the leg's time, in one direction. The rules applied are those in
    force that day: gate pairs charged once within an hour in one direction (Al Mamzar North and South; Al Safa
    North and South; Al Barsha and Al Safa from 2008 to 2017), gate-specific free hours, and the daily cap that
    ended in 2013. Returns {'aed', 'vat', 'total', 'crossings': [...]}.
    """
    crossings, total_fils, vat_fils, per_day = [], 0, 0, {}
    for leg in legs:
        w = _when(leg["time"])
        day = w.date().isoformat()
        names = [_gate(n, day)["gate"] for n in leg["gates"]]
        charged_pairs = set()
        for name in names:
            rule = None
            for pr in data["salik"]["pairs"]:
                if name in pr["gates"] and _in(day, pr["from"], pr["to"]):
                    rule = pr
                    break
            if rule and rule["id"] in charged_pairs:
                crossings.append({"time": leg["time"], "gate": name, "aed": 0.0, "vat": 0.0, "total": 0.0,
                                  "band": "pair:" + rule["id"]})
                continue
            if rule and sum(1 for n in names if n in rule["gates"]) > 1:
                charged_pairs.add(rule["id"])
            t = salik_toll(w, name, ramadan, holiday_or_event)
            fils, vat = int(round(t["aed"] * 100)), int(round(t["vat"] * 100))
            for cap in data["salik"]["daily_caps"]:
                if _in(day, cap["from"], cap["to"]):
                    room = int(round(cap["aed"] * 100)) - per_day.get(day, 0)
                    if fils > room:
                        fils, t = max(room, 0), dict(t, band="daily_cap")
            per_day[day] = per_day.get(day, 0) + fils
            total_fils += fils
            vat_fils += vat
            crossings.append({"time": leg["time"], "gate": name, "aed": _aed(fils), "vat": _aed(vat),
                              "total": _aed(fils + vat), "band": t["band"]})
    return {"aed": _aed(total_fils), "vat": _aed(vat_fils), "total": _aed(total_fils + vat_fils),
            "crossings": crossings}


# ---------------------------------------------------------------- public parking

def parking_zone(zone):
    """The record of a tariff zone by its letters ('A', 'CP', 'MS', ...). A full code such as '365C' is accepted."""
    letters = "".join(ch for ch in str(zone).upper() if ch.isalpha())
    for z in data["parking"]["zones"]:
        if z["zone"] == letters:
            return z
    special = [z for z in data["parking"]["special_zones"] if z["zone"] == letters]
    if special:
        raise ValueError("zone %s (%s) has its own fares and hours, listed only on the operator's page: %s"
                         % (letters, "; ".join(z["area"] for z in special), special[0]["url"]))
    raise ValueError("unknown parking zone: %r" % (zone,))


def _steps(zone):
    """The zone's fare steps in fils: ({hours: (off_peak, peak)} for tickets under a day, the day ticket or None)."""
    steps, day = {}, None
    for r in data["parking"]["tariffs"]:
        if r["zone"] != zone:
            continue
        pair = (int(round(r["off_peak_aed"] * 100)), int(round(r["peak_aed"] * 100)))
        if r["hours"] >= 24:
            day = pair
        else:
            steps[r["hours"]] = pair
    return steps, day


def _money(fils, day):
    """The fee with the VAT of that day: none before 1 June 2026, 5% from then on."""
    rule = data["parking"]["vat"]
    vat = _vat_fils(fils, rule["rate"]) if day.isoformat() >= rule["from"] else 0
    return {"aed": _aed(fils), "vat": _aed(vat), "total": _aed(fils + vat)}


def _schedule_day(on):
    day = _date(on) if on else _date(data["checked"])
    first = data["parking"]["hours"]["from"]
    if day.isoformat() < first:
        raise ValueError("the fees and hours here apply from %s; earlier fees are in the tariff history table" % first)
    return day


def _hours_table(day, ramadan):
    ram = is_ramadan(day) if ramadan is None else bool(ramadan)
    return data["parking"]["hours"]["ramadan" if ram else "normal"], bool(ram)


def _is_peak(table, t):
    for a, b in table["peak"]:
        if _minutes(a) <= t < _minutes(b):
            return True
    return False


def parking_fee(zone, hours, peak=False, on=None):
    """Fare of one ticket of a listed length: {'aed' (as the fee schedule states it), 'vat', 'total'}.

    Only the lengths in data/parkin_tariffs.csv are answered; others raise ValueError (see parking_day for a
    stay given by its arrival and leaving times). `on` is the day of the ticket (default: the day the data was
    checked); VAT is added from 1 June 2026. Days before the present fee schedule (4 April 2025) raise ValueError.
    """
    z = parking_zone(zone)
    day = _schedule_day(on)
    for r in data["parking"]["tariffs"]:
        if r["zone"] == z["zone"] and abs(r["hours"] - float(hours)) < 1e-9:
            return _money(int(round((r["peak_aed"] if peak else r["off_peak_aed"]) * 100)), day)
    raise ValueError("no %g-hour ticket is listed for zone %s" % (float(hours), z["zone"]))


def parking_day(zone, arrive, leave, on=None, holidays=(), ramadan=None):
    """What one stay costs in a zone: arrive and leave are 'HH:MM' on the same day.

    Only the time inside paid hours counts: none on Sundays and public holidays (pass them in `holidays`), and
    other hours in Ramadan. Multi-storey car parks charge every hour of every day. The stay is rounded up to whole
    hours (a half-hour ticket exists on some streets) and priced by the steps of the fee schedule; an hour that
    starts inside peak hours takes the peak step. A stay longer than the longest ticket is priced as a new ticket:
    on a street it is flagged `over_max` (the maximum stay is four hours in a row), in a plot the day ticket is
    used as soon as it is cheaper. VAT is added from 1 June 2026. Days before the present fee schedule (4 April 2025) raise ValueError.
    Returns {'aed', 'vat', 'total', 'paid_hours', 'peak_hours', 'day_ticket', 'over_max', 'ramadan'}.
    """
    z = parking_zone(zone)
    day = _schedule_day(on)
    hol = set(_date(h).isoformat() for h in holidays)
    table, ram = _hours_table(day, ramadan)
    a, b = _minutes(arrive), _minutes(leave)
    if b <= a:
        raise ValueError("leave must be after arrive, on the same day")
    out = {"aed": 0.0, "vat": 0.0, "total": 0.0, "paid_hours": 0, "peak_hours": 0, "day_ticket": False,
           "over_max": False, "ramadan": ram}
    steps, day_ticket = _steps(z["zone"])
    if z["always"]:
        hours = -(-(b - a) // 60)
        fils = hours * steps[1][0]
        if day_ticket and fils >= day_ticket[0]:
            fils, out["day_ticket"] = day_ticket[0], True
        out.update(_money(fils, day), paid_hours=hours)
        return out
    if DAYS[day.weekday()] in data["parking"]["hours"]["free_days"] or day.isoformat() in hol:
        return out
    longest = max(h for h in steps if h == int(h))
    fils = paid = peaks = 0
    for start, end in table["paid"]:
        s, e = max(a, _minutes(start)), min(b, _minutes(end))
        if e <= s:
            continue
        if e - s <= 30 and 0.5 in steps:
            peak = _is_peak(table, s)
            fils += steps[0.5][1 if peak else 0]
            paid += 0.5
            peaks += 0.5 if peak else 0
            continue
        for i in range(-(-(e - s) // 60)):
            peak = _is_peak(table, s + i * 60)
            k = i % longest + 1
            if i >= longest and not day_ticket:
                out["over_max"] = True
            col = 1 if peak else 0
            fils += steps[k][col] - (steps[k - 1][col] if k > 1 else 0)
            paid += 1
            peaks += 1 if peak else 0
    if day_ticket and fils > day_ticket[1 if peaks else 0]:
        fils, out["day_ticket"] = day_ticket[1 if peaks else 0], True
    out.update(_money(fils, day), paid_hours=paid, peak_hours=peaks)
    return out


# ---------------------------------------------------------------- a month of commuting

def _workdays(month, days, holidays, leave_days):
    y, m = [int(p) for p in month.split("-")]
    hol = set(_date(h).isoformat() for h in holidays)
    out = []
    for d in range(1, calendar.monthrange(y, m)[1] + 1):
        day = _dt.date(y, m, d)
        if DAYS[day.weekday()] in days and day.isoformat() not in hol:
            out.append(day)
    return out[:max(len(out) - int(leave_days), 0)] if leave_days else out


def commute_month(month, out, back=None, days=("mon", "tue", "wed", "thu", "fri"), parking=None, holidays=(),
                  leave_days=0, ramadan=None):
    """What a commute costs in one calendar month: tolls, VAT and parking.

    month: 'YYYY-MM'.
    out, back: legs {'time': 'HH:MM', 'gates': ['Al Barsha', ...]}; `back` may be None.
    days: the weekdays worked. holidays: dates not worked (public holidays). leave_days: days off, taken from
        the end of the month.
    parking: None, or {'zone': 'C', 'arrive': 'HH:MM', 'leave': 'HH:MM'} to pay by the hour each day, or
        {'monthly_aed': 525} for a subscription or a private car park.
    Returns a dict with days, salik (before VAT), salik_vat, parking (with its VAT), total, per_day and the
    working, day by day.
    """
    work = _workdays(month, days, holidays, leave_days)
    hol = [_date(h).isoformat() for h in holidays]
    salik_fils = vat_fils = park_fils = 0
    lines = []
    for day in work:
        legs = [{"time": "%sT%s" % (day.isoformat(), leg["time"]), "gates": leg["gates"]}
                for leg in (out, back) if leg]
        trip = salik_trip(legs, ramadan=ramadan)
        fee = 0.0
        if parking and "zone" in parking:
            fee = parking_day(parking["zone"], parking["arrive"], parking["leave"], on=day, holidays=hol,
                              ramadan=ramadan)["total"]
        salik_fils += int(round(trip["aed"] * 100))
        vat_fils += int(round(trip["vat"] * 100))
        park_fils += int(round(fee * 100))
        lines.append({"date": day.isoformat(), "salik": trip["aed"], "salik_vat": trip["vat"], "parking": fee})
    if parking and "monthly_aed" in parking:
        park_fils = int(round(float(parking["monthly_aed"]) * 100))
    total = salik_fils + vat_fils + park_fils
    n = len(work)
    return {"month": month, "days": n, "salik": _aed(salik_fils), "salik_vat": _aed(vat_fils),
            "parking": _aed(park_fils), "total": _aed(total), "per_day": _aed(int(total / n + 0.5)) if n else 0.0,
            "lines": lines}
