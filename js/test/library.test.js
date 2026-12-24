// The library against the hand-written cases (tests/golden.json) and the generated ones (tests/vectors.json),
// which hold the answers of the Python library: both languages must agree to the fils.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import {
  data, gates, isRamadan, salikToll, salikTrip, parkingZone, parkingFee, parkingDay, commuteMonth,
} from "../src/index.js";

const load = (name) => JSON.parse(readFileSync(fileURLToPath(new URL("../../tests/" + name, import.meta.url)), "utf8"));
const golden = load("golden.json");
const vectors = load("vectors.json");

function run(c) {
  const a = c.args;
  switch (c.call) {
    case "salik_toll":
      return salikToll(a.when, { gate: a.gate ?? null, ramadan: a.ramadan ?? null, holidayOrEvent: a.holiday_or_event ?? false });
    case "salik_trip":
      return salikTrip(a.legs, { ramadan: a.ramadan ?? null, holidayOrEvent: a.holiday_or_event ?? false });
    case "parking_fee":
      return parkingFee(a.zone, a.hours, { peak: a.peak ?? false, on: a.on ?? null });
    case "parking_day":
      return parkingDay(a.zone, a.arrive, a.leave, { on: a.on ?? null, holidays: a.holidays ?? [], ramadan: a.ramadan ?? null });
    case "commute_month":
      return commuteMonth(a.month, a.out, {
        back: a.back ?? null, days: a.days ?? ["mon", "tue", "wed", "thu", "fri"], parking: a.parking ?? null,
        holidays: a.holidays ?? [], leaveDays: a.leave_days ?? 0, ramadan: a.ramadan ?? null,
      });
    case "gates":
      return { names: gates(a.on).map((g) => g.gate) };
    case "is_ramadan":
      return { value: isRamadan(a.on) };
    default:
      throw new Error("unknown call " + c.call);
  }
}

test("hand-written cases", () => {
  for (const c of golden.cases) {
    const got = run(c);
    for (const [k, v] of Object.entries(c.expect)) assert.deepEqual(got[k], v, `${c.id}: ${k}`);
  }
});

test("vectors were made from this data", () => {
  assert.equal(vectors.data_checked, data.checked);
});

test("salik_toll matches Python", () => {
  for (const c of vectors.salik_toll) {
    assert.deepEqual(salikToll(c.when, { gate: c.gate, ramadan: c.ramadan, holidayOrEvent: c.holiday_or_event }), c.answer);
  }
});

test("salik_trip matches Python", () => {
  for (const c of vectors.salik_trip) assert.deepEqual(salikTrip(c.legs, { ramadan: c.ramadan }), c.answer);
});

test("parking_day matches Python", () => {
  for (const c of vectors.parking_day) {
    assert.deepEqual(parkingDay(c.zone, c.arrive, c.leave, { on: c.on, holidays: c.holidays, ramadan: c.ramadan }), c.answer);
  }
});

test("commute_month matches Python", () => {
  for (const c of vectors.commute_month) {
    const got = commuteMonth(c.month, c.out, {
      back: c.back, days: c.days, parking: c.parking, holidays: c.holidays, leaveDays: c.leave_days,
    });
    delete got.lines;
    assert.deepEqual(got, c.answer);
  }
});

test("bad input is refused", () => {
  assert.throws(() => salikToll("2001-01-01T08:00"));
  assert.throws(() => salikToll("2026-12-21T08:00", { gate: "No Such Gate" }));
  assert.throws(() => parkingZone("ZZ"));
  assert.throws(() => parkingFee("A", 7));
  assert.throws(() => parkingDay("A", "10:00", "09:00"));
  assert.throws(() => parkingZone(data.parking.special_zones[0].zone), /https:\/\//);
});
