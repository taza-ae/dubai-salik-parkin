// Dubai road tolls (Salik) and public parking: tariffs, rules and what a commute costs.
// Same answers as the Python library; both are tested on tests/vectors.json.
// Times are Dubai local time (UTC+4, no daylight saving). Money is in UAE dirhams (AED).

import { data } from "./data.js";

export { data };
export const version = "1.1.0";
export const DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];

// ---------------------------------------------------------------- helpers

function parseWhen(value) {
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(String(value));
  if (!m) throw new Error("time must look like 2026-12-21T08:15, got " + value);
  return { day: `${m[1]}-${m[2]}-${m[3]}`, t: Number(m[4]) * 60 + Number(m[5]) };
}

function isoDay(value) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(value));
  if (!m) throw new Error("date must look like 2026-12-21, got " + value);
  return m[0];
}

// 0 = Monday ... 6 = Sunday
function weekday(day) {
  const [y, m, d] = day.split("-").map(Number);
  return (new Date(Date.UTC(y, m - 1, d)).getUTCDay() + 6) % 7;
}

function minutes(hhmm) {
  const [h, m] = String(hhmm).split(":").map(Number);
  return h * 60 + m;
}

const aed = (fils) => Math.round(fils) / 100;
const fils = (x) => Math.round(x * 100);
const within = (day, from, to) => from <= day && (to === null || to === undefined || day <= to);
const vatFils = (f, rate) => Math.round(f * rate + 1e-9);

// ---------------------------------------------------------------- Salik

export function gates(on) {
  const day = on ? isoDay(on) : data.checked;
  return data.salik.gates.filter((g) => g.opened <= day);
}

function findGate(name, day) {
  const key = String(name).trim().toLowerCase();
  for (const g of data.salik.gates) {
    const names = [g.gate.toLowerCase(), ...(g.also || []).map((a) => a.toLowerCase())];
    if (names.includes(key)) {
      if (g.opened > day) throw new Error(`${g.gate} opened on ${g.opened}, after ${day}`);
      return g;
    }
  }
  throw new Error("unknown Salik gate: " + name);
}

export function isRamadan(on) {
  const day = isoDay(on);
  const years = new Set();
  for (const r of data.ramadan) {
    years.add(r.start.slice(0, 4));
    if (r.start <= day && day <= r.end) return true;
  }
  return years.has(day.slice(0, 4)) ? false : null;
}

export function salikPeriod(on) {
  const day = isoDay(on);
  for (const p of data.salik.periods) if (within(day, p.from, p.to)) return p;
  throw new Error(`no Salik toll on ${day}: the first gates opened on ${data.salik.periods[0].from}`);
}

// A gate-specific free window in force at that moment (Al Maktoum Bridge before 2025), or null.
// Each window is a list of weekly spans [fromDay, "HH:MM", toDay, "HH:MM"], the end not included.
function freeWindow(gate, t, day) {
  const now = weekday(day) * 1440 + t;
  for (const w of data.salik.free_windows) {
    if (w.gate !== gate || !within(day, w.from, w.to)) continue;
    for (const [d1, t1, d2, t2] of w.weekly) {
      const start = DAYS.indexOf(d1) * 1440 + minutes(t1);
      const end = DAYS.indexOf(d2) * 1440 + minutes(t2);
      if (start < end ? start <= now && now < end : now >= start || now < end) return w;
    }
  }
  return null;
}

export function salikToll(when, { gate = null, ramadan = null, holidayOrEvent = false } = {}) {
  const { day, t } = parseWhen(when);
  const p = salikPeriod(day);
  if (gate !== null) {
    const g = findGate(gate, day);
    if (freeWindow(g.gate, t, day)) {
      return { aed: 0, vat: 0, total: 0, band: "free_window", period: p.id, ramadan: false };
    }
  }
  let f = null, band = null, ram = false;
  if (p.type === "flat") {
    f = fils(p.toll);
    band = "flat";
  } else {
    ram = ramadan === null ? Boolean(isRamadan(day)) : Boolean(ramadan);
    const sched = data.salik.schedules[p.schedule][ram ? "ramadan" : "normal"];
    const sunday = weekday(day) === 6 && !holidayOrEvent;
    for (const [start, end, name, amount] of sched[sunday ? "sunday" : "mon_sat"]) {
      const a = minutes(start), b = minutes(end);
      if (a < b ? a <= t && t < b : t >= a || t < b) {
        f = fils(amount);
        band = name;
        break;
      }
    }
    if (f === null) throw new Error("no band for " + when);
  }
  const vat = vatFils(f, p.vat);
  return { aed: aed(f), vat: aed(vat), total: aed(f + vat), band, period: p.id, ramadan: ram };
}

export function salikTrip(legs, { ramadan = null, holidayOrEvent = false } = {}) {
  const crossings = [];
  const perDay = {};
  let total = 0, vatTotal = 0;
  for (const leg of legs) {
    const { day } = parseWhen(leg.time);
    const names = leg.gates.map((n) => findGate(n, day).gate);
    const charged = new Set();
    for (const name of names) {
      const rule = data.salik.pairs.find((pr) => pr.gates.includes(name) && within(day, pr.from, pr.to)) || null;
      if (rule && charged.has(rule.id)) {
        crossings.push({ time: leg.time, gate: name, aed: 0, vat: 0, total: 0, band: "pair:" + rule.id });
        continue;
      }
      if (rule && names.filter((n) => rule.gates.includes(n)).length > 1) charged.add(rule.id);
      const t = salikToll(leg.time, { gate: name, ramadan, holidayOrEvent });
      let f = fils(t.aed);
      const vat = fils(t.vat);
      let band = t.band;
      for (const cap of data.salik.daily_caps) {
        if (within(day, cap.from, cap.to)) {
          const room = fils(cap.aed) - (perDay[day] || 0);
          if (f > room) {
            f = Math.max(room, 0);
            band = "daily_cap";
          }
        }
      }
      perDay[day] = (perDay[day] || 0) + f;
      total += f;
      vatTotal += vat;
      crossings.push({ time: leg.time, gate: name, aed: aed(f), vat: aed(vat), total: aed(f + vat), band });
    }
  }
  return { aed: aed(total), vat: aed(vatTotal), total: aed(total + vatTotal), crossings };
}

// ---------------------------------------------------------------- public parking

export function parkingZone(zone) {
  const letters = String(zone).toUpperCase().replace(/[^A-Z]/g, "");
  const z = data.parking.zones.find((x) => x.zone === letters);
  if (z) return z;
  const special = data.parking.special_zones.filter((x) => x.zone === letters);
  if (special.length) {
    throw new Error(`zone ${letters} (${special.map((x) => x.area).join("; ")}) has its own fares and hours, listed only on the operator's page: ${special[0].url}`);
  }
  throw new Error("unknown parking zone: " + zone);
}

// The zone's fare steps in fils: { hours: [offPeak, peak] } for tickets under a day, and the day ticket or null.
function stepsOf(zone) {
  const steps = {};
  let day = null;
  for (const r of data.parking.tariffs) {
    if (r.zone !== zone) continue;
    const pair = [fils(r.off_peak_aed), fils(r.peak_aed)];
    if (r.hours >= 24) day = pair;
    else steps[r.hours] = pair;
  }
  return [steps, day];
}

// The fee with the VAT of that day: none before 1 June 2026, 5% from then on.
function money(f, day) {
  const rule = data.parking.vat;
  const vat = day >= rule.from ? vatFils(f, rule.rate) : 0;
  return { aed: aed(f), vat: aed(vat), total: aed(f + vat) };
}

function scheduleDay(on) {
  const day = on ? isoDay(on) : data.checked;
  const first = data.parking.hours.from;
  if (day < first) throw new Error(`the fees and hours here apply from ${first}; earlier fees are in the tariff history table`);
  return day;
}

function hoursTable(day, ramadan) {
  const ram = ramadan === null ? Boolean(isRamadan(day)) : Boolean(ramadan);
  return [data.parking.hours[ram ? "ramadan" : "normal"], ram];
}

const isPeak = (table, t) => table.peak.some(([a, b]) => minutes(a) <= t && t < minutes(b));

export function parkingFee(zone, hours, { peak = false, on = null } = {}) {
  const z = parkingZone(zone);
  const day = scheduleDay(on);
  const row = data.parking.tariffs.find((r) => r.zone === z.zone && Math.abs(r.hours - Number(hours)) < 1e-9);
  if (!row) throw new Error(`no ${Number(hours)}-hour ticket is listed for zone ${z.zone}`);
  return money(fils(peak ? row.peak_aed : row.off_peak_aed), day);
}

export function parkingDay(zone, arrive, leave, { on = null, holidays = [], ramadan = null } = {}) {
  const z = parkingZone(zone);
  const day = scheduleDay(on);
  const hol = new Set(holidays.map(isoDay));
  const [table, ram] = hoursTable(day, ramadan);
  const a = minutes(arrive), b = minutes(leave);
  if (b <= a) throw new Error("leave must be after arrive, on the same day");
  const out = { aed: 0, vat: 0, total: 0, paid_hours: 0, peak_hours: 0, day_ticket: false, over_max: false, ramadan: ram };
  const [steps, dayTicket] = stepsOf(z.zone);
  if (z.always) {
    const hours = Math.ceil((b - a) / 60);
    let f = hours * steps[1][0];
    if (dayTicket && f >= dayTicket[0]) {
      f = dayTicket[0];
      out.day_ticket = true;
    }
    return Object.assign(out, money(f, day), { paid_hours: hours });
  }
  if (data.parking.hours.free_days.includes(DAYS[weekday(day)]) || hol.has(day)) return out;
  const longest = Math.max(...Object.keys(steps).map(Number).filter((h) => Number.isInteger(h)));
  let f = 0, paid = 0, peaks = 0;
  for (const [start, end] of table.paid) {
    const s = Math.max(a, minutes(start)), e = Math.min(b, minutes(end));
    if (e <= s) continue;
    if (e - s <= 30 && steps[0.5]) {
      const pk = isPeak(table, s);
      f += steps[0.5][pk ? 1 : 0];
      paid += 0.5;
      peaks += pk ? 0.5 : 0;
      continue;
    }
    const n = Math.ceil((e - s) / 60);
    for (let i = 0; i < n; i++) {
      const pk = isPeak(table, s + i * 60);
      const k = (i % longest) + 1;
      if (i >= longest && !dayTicket) out.over_max = true;
      const col = pk ? 1 : 0;
      f += steps[k][col] - (k > 1 ? steps[k - 1][col] : 0);
      paid += 1;
      peaks += pk ? 1 : 0;
    }
  }
  if (dayTicket && f > dayTicket[peaks ? 1 : 0]) {
    f = dayTicket[peaks ? 1 : 0];
    out.day_ticket = true;
  }
  return Object.assign(out, money(f, day), { paid_hours: paid, peak_hours: peaks });
}

// ---------------------------------------------------------------- a month of commuting

function workdays(month, days, holidays, leaveDays) {
  const [y, m] = month.split("-").map(Number);
  const hol = new Set(holidays.map(isoDay));
  const last = new Date(Date.UTC(y, m, 0)).getUTCDate();
  const out = [];
  for (let d = 1; d <= last; d++) {
    const day = `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    if (days.includes(DAYS[weekday(day)]) && !hol.has(day)) out.push(day);
  }
  return leaveDays ? out.slice(0, Math.max(out.length - leaveDays, 0)) : out;
}

export function commuteMonth(month, out, {
  back = null, days = ["mon", "tue", "wed", "thu", "fri"], parking = null, holidays = [], leaveDays = 0,
  ramadan = null,
} = {}) {
  const work = workdays(month, days, holidays, leaveDays);
  let salik = 0, vat = 0, park = 0;
  const lines = [];
  for (const day of work) {
    const legs = [out, back].filter(Boolean).map((leg) => ({ time: `${day}T${leg.time}`, gates: leg.gates }));
    const trip = salikTrip(legs, { ramadan });
    let fee = 0;
    if (parking && parking.zone) {
      fee = parkingDay(parking.zone, parking.arrive, parking.leave, { on: day, holidays, ramadan }).total;
    }
    salik += fils(trip.aed);
    vat += fils(trip.vat);
    park += fils(fee);
    lines.push({ date: day, salik: trip.aed, salik_vat: trip.vat, parking: fee });
  }
  if (parking && parking.monthly_aed !== undefined) park = fils(Number(parking.monthly_aed));
  const total = salik + vat + park;
  const n = work.length;
  return {
    month, days: n, salik: aed(salik), salik_vat: aed(vat), parking: aed(park), total: aed(total),
    per_day: n ? aed(total / n) : 0, lines,
  };
}
