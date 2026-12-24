// The page's logic: reads the form, calls the library, writes the answer. Nothing leaves the browser.
import { data, DAYS, gates, salikTrip, salikPeriod, commuteMonth, parkingZone, parkingDay, isRamadan } from "./js/index.js";

const $ = (id) => document.getElementById(id);
const fmt = (x) => x.toLocaleString("en", { minimumFractionDigits: x % 1 ? 2 : 0, maximumFractionDigits: 2 });
const DAY_LABEL = { mon: "Mo", tue: "Tu", wed: "We", thu: "Th", fri: "Fr", sat: "Sa", sun: "Su" };

function chip(group, value, label, small, checked) {
  const l = document.createElement("label");
  l.className = "chip";
  const i = document.createElement("input");
  i.type = "checkbox";
  i.value = value;
  i.checked = checked;
  i.name = group;
  const s = document.createElement("span");
  s.textContent = label;
  if (small) {
    const sm = document.createElement("small");
    sm.textContent = small;
    s.appendChild(sm);
  }
  l.append(i, s);
  return l;
}

function picked(id) {
  return [...$(id).querySelectorAll("input:checked")].map((i) => i.value);
}

function setPicked(id, values) {
  for (const i of $(id).querySelectorAll("input")) i.checked = values.includes(i.value);
}

// ---- build the form from the data
const today = new Date();
const thisMonth = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;
$("month").value = thisMonth;
for (const d of DAYS) $("days").appendChild(chip("days", d, DAY_LABEL[d], "", !["sat", "sun"].includes(d)));
for (const g of data.salik.gates) {
  $("g-out").appendChild(chip("g-out", g.gate, g.gate, g.road, false));
  $("g-back").appendChild(chip("g-back", g.gate, g.gate, g.road, false));
}
for (const z of data.parking.zones) {
  const o = document.createElement("option");
  o.value = z.zone;
  o.textContent = `${z.zone}: ${z.description}`;
  $("p-zone").appendChild(o);
}
$("checked").textContent = data.checked;

// ---- state in the address, so a result can be shared
function readHash() {
  const q = new URLSearchParams(location.hash.slice(1));
  if (q.get("m")) $("month").value = q.get("m");
  if (q.get("d")) setPicked("days", q.get("d").split("."));
  if (q.get("off")) $("off").value = q.get("off");
  if (q.get("to")) $("t-out").value = q.get("to");
  if (q.get("tb")) $("t-back").value = q.get("tb");
  const names = data.salik.gates.map((g) => g.gate);
  const idx = (s) => s.split(".").filter(Boolean).map((i) => names[Number(i)]).filter(Boolean);
  if (q.get("go") !== null) setPicked("g-out", idx(q.get("go")));
  if (q.get("gb") !== null) setPicked("g-back", idx(q.get("gb")));
  if (q.get("p")) $("p-mode").value = q.get("p");
  if (q.get("z")) $("p-zone").value = q.get("z");
  if (q.get("pi")) $("p-in").value = q.get("pi");
  if (q.get("po")) $("p-out").value = q.get("po");
  if (q.get("pm")) $("p-monthly").value = q.get("pm");
}

function writeHash() {
  const names = data.salik.gates.map((g) => g.gate);
  const idx = (id) => picked(id).map((n) => names.indexOf(n)).join(".");
  const q = new URLSearchParams({
    m: $("month").value, d: picked("days").join("."), off: $("off").value, to: $("t-out").value,
    tb: $("t-back").value, go: idx("g-out"), gb: idx("g-back"), p: $("p-mode").value,
  });
  if ($("p-mode").value === "ticket") {
    q.set("z", $("p-zone").value);
    q.set("pi", $("p-in").value);
    q.set("po", $("p-out").value);
  }
  if ($("p-mode").value === "monthly") q.set("pm", $("p-monthly").value);
  history.replaceState(null, "", "#" + q.toString());
}

if (location.hash.length > 1) readHash();
else {
  // a first example so the page is not empty: Sheikh Zayed Road past Al Barsha and both Al Safa gates
  setPicked("g-out", ["Al Barsha", "Al Safa South", "Al Safa North"]);
  setPicked("g-back", ["Al Safa North", "Al Safa South", "Al Barsha"]);
}

// ---- the answer
function gatesOpen(names, day) {
  const open = new Set(gates(day).map((g) => g.gate));
  return names.filter((n) => open.has(n));
}

// A Tuesday inside a tariff period: the last one for a period that has ended, so every gate of that time counts.
function sampleDay(p) {
  const [y, m, d] = (p.to || p.from).split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  const step = p.to ? -1 : 1;
  while (dt.getUTCDay() !== 2) dt.setUTCDate(dt.getUTCDate() + step);
  return dt.toISOString().slice(0, 10);
}

function render() {
  const month = $("month").value || thisMonth;
  const mode = $("p-mode").value;
  $("p-zone-box").hidden = mode !== "ticket";
  $("p-time-box").hidden = mode !== "ticket";
  $("p-monthly-box").hidden = mode !== "monthly";

  const first = month + "-01";
  let period;
  try {
    period = salikPeriod(first > data.salik.periods[0].from ? first : data.salik.periods[0].from);
  } catch (e) {
    period = data.salik.periods[0];
  }
  const out = { time: $("t-out").value || "08:00", gates: gatesOpen(picked("g-out"), month + "-28") };
  const back = { time: $("t-back").value || "18:00", gates: gatesOpen(picked("g-back"), month + "-28") };
  let parking = null;
  if (mode === "ticket") parking = { zone: $("p-zone").value, arrive: $("p-in").value, leave: $("p-out").value };
  if (mode === "monthly") parking = { monthly_aed: Number($("p-monthly").value) || 0 };

  let r;
  try {
    r = commuteMonth(month, out, { back, days: picked("days"), parking, leaveDays: Number($("off").value) || 0 });
  } catch (e) {
    // for example a month before the parking schedule the page knows
    for (const id of ["total", "s-salik", "s-vat", "s-park", "mini-total"]) $(id).textContent = "-";
    $("summary").textContent = mode === "ticket" && month < data.parking.hours.from.slice(0, 7)
      ? "Public parking prices here start in April 2025. Pick a later month, or set parking to free."
      : String(e.message || e);
    return;
  }
  $("total").textContent = fmt(r.total);
  $("mini-total").textContent = fmt(r.total);
  $("s-salik").textContent = fmt(r.salik);
  $("s-vat").textContent = fmt(r.salik_vat);
  $("s-park").textContent = fmt(r.parking);
  const daysOff = Number($("off").value) || 0;
  const crossings = out.gates.length + back.gates.length;
  $("summary").textContent = r.days
    ? `${r.days} working days${daysOff ? "" : ", public holidays not taken off (add them to Days off)"}. ${fmt(r.per_day)} AED a day on average. Over a year at this rate: about ${fmt(Math.round(r.total * 12))} AED.`
    : "No working days in this month with these settings.";
  if (!crossings && mode === "none") $("summary").textContent = "Pick the gates you pass, or a way to park.";

  // parking hint
  let hint = "";
  let warn = false;
  if (mode === "ticket") {
    const z = parkingZone($("p-zone").value);
    const h = data.parking.hours.normal;
    const d = parkingDay(z.zone, $("p-in").value, $("p-out").value, { on: sampleDay({ from: first }), ramadan: false });
    const when = z.always
      ? "charged every hour of every day"
      : `paid ${h.paid.map((x) => x.join(" to ")).join(", ")}, Monday to Saturday; free on Sundays and public holidays`;
    hint = `Zone ${z.zone}: ${when}. One such day: ${fmt(d.total)} AED ${d.vat ? "with VAT" : "(no VAT before June 2026)"} for ${d.paid_hours} paid hour${d.paid_hours === 1 ? "" : "s"}`
      + (d.peak_hours ? `, ${d.peak_hours} at the peak rate` : "") + (d.day_ticket ? ", the day ticket" : "") + ".";
    if (d.over_max) {
      hint += " This is longer than the longest ticket for a street zone, so the sign's maximum stay may forbid it.";
      warn = true;
    }
  }
  if (mode === "monthly") hint = "A subscription or a private car park: type what you pay a month. The fees of public subscriptions are in the repository.";
  $("p-hint").textContent = hint;
  $("p-hint").classList.toggle("warn", warn);

  // day by day
  const tb = $("lines").querySelector("tbody");
  tb.textContent = "";
  for (const l of r.lines) {
    const tr = document.createElement("tr");
    const wd = new Date(l.date + "T00:00:00Z").toLocaleDateString("en", { weekday: "short", timeZone: "UTC" });
    for (const [v, cls] of [[`${l.date} ${wd}`, ""], [fmt(l.salik), "n"], [fmt(l.salik_vat), "n"], [fmt(l.parking), "n"]]) {
      const td = document.createElement("td");
      td.textContent = v;
      td.className = cls;
      tr.appendChild(td);
    }
    tb.appendChild(tr);
  }
  const ram = r.lines.filter((l) => isRamadan(l.date) === true).length;
  const unknown = r.lines.length && isRamadan(r.lines[0].date) === null;
  $("ramadan-note").textContent = ram
    ? `${ram} of these days fall in Ramadan, when toll and parking hours change.`
    : unknown ? "Ramadan dates for this year are not announced yet, so the ordinary hours are used for every day." : "";

  // the same drive under each tariff
  const bars = $("bars");
  bars.textContent = "";
  const rows = data.salik.periods.map((p) => {
    const day = sampleDay(p);
    const legs = [out, back].map((leg) => ({ time: `${day}T${leg.time}`, gates: gatesOpen(picked(leg === out ? "g-out" : "g-back"), day) }));
    const t = salikTrip(legs, { ramadan: false });
    return { p, total: t.total };
  });
  const max = Math.max(1, ...rows.map((x) => x.total));
  for (const { p, total } of rows) {
    const div = document.createElement("div");
    div.className = "bar" + (p.to === null ? " now" : "");
    const name = document.createElement("span");
    name.textContent = p.label;
    const val = document.createElement("b");
    val.textContent = fmt(total) + " AED";
    const bar = document.createElement("i");
    bar.style.width = Math.max(2, Math.round((total / max) * 100)) + "%";
    div.append(name, val, bar);
    bars.appendChild(div);
  }

  // the toll table in force in the chosen month
  const rt = $("rates").querySelector("tbody");
  rt.textContent = "";
  $("rates-date").textContent = `from ${period.from}`;
  if (period.type === "flat") {
    const tr = document.createElement("tr");
    for (const [v, c] of [["All day", ""], [fmt(period.toll), "n"], [fmt(period.toll), "n"]]) {
      const x = document.createElement("td");
      x.textContent = v;
      x.className = c;
      tr.appendChild(x);
    }
    rt.appendChild(tr);
  } else {
    const s = data.salik.schedules[period.schedule].normal;
    s.mon_sat.forEach((b, i) => {
      const tr = document.createElement("tr");
      const td = (v, c) => { const x = document.createElement("td"); x.textContent = v; x.className = c; return x; };
      tr.append(td(`${b[0]} to ${b[1]}`, ""), td(fmt(b[3]), "n"), td(fmt(s.sunday[i][3]), "n"));
      rt.appendChild(tr);
    });
  }
  writeHash();
}

document.addEventListener("input", render);
document.addEventListener("change", render);
$("same").addEventListener("click", () => {
  setPicked("g-back", picked("g-out"));
  render();
});
render();

// the small bar with the month's sum shows while the full answer is off the screen
if ("IntersectionObserver" in window) {
  new IntersectionObserver(([e]) => $("mini").classList.toggle("on", !e.isIntersecting && e.boundingClientRect.top > 0))
    .observe(document.querySelector(".total"));
}
$("mini").addEventListener("click", (e) => {
  e.preventDefault(); // the address holds the settings, so it must not change to #answer
  $("answer").scrollIntoView({ behavior: "smooth", block: "center" });
});
