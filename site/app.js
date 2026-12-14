/* Private weather app. Plain JavaScript, no framework, no tracking.
 * Reads <place>/weather.json and evaluation.json from the same folder.
 * All visible text is German; code and comments are English. */
(() => {
"use strict";

// ---------------------------------------------------------------- constants
const TZ = "Europe/Vienna";
const NOWCAST_RAIN_MM = 0.1;          // same threshold as the summary logic (config.json)
const STALE_DATA_MINUTES = 90;        // weather.json older than this gets a warning
const REFRESH_MS = 5 * 60 * 1000;
const MIN_RELIABLE_HOURS = 100;

const PLACES = [["wien", "Wien"], ["salzburg", "Salzburg"]];
// Fixed colour slots per model: the colour follows the model, never its rank.
const MODELS = {
  geosphere_claef_austria: { slot: "m1", name: "C-LAEF", long: "GeoSphere C-LAEF, 1 km" },
  icon_d2: { slot: "m2", name: "ICON-D2", long: "DWD ICON-D2, 2 km" },
  icon_eu: { slot: "m3", name: "ICON-EU", long: "DWD ICON-EU, 6,5 km" },
  ecmwf_ifs: { slot: "m4", name: "ECMWF", long: "ECMWF IFS, 9 km" },
};
const MODEL_ORDER = Object.keys(MODELS);

// ---------------------------------------------------------------- helpers
const $ = (id) => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";

function h(tag, props, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else node.setAttribute(k, v);
  }
  for (const c of children) if (c != null) node.append(c);
  return node;
}
function s(tag, props, parent) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === "text") node.textContent = v;
    else node.setAttribute(k, v);
  }
  if (parent) parent.append(node);
  return node;
}
const num = (v, digits = 1) =>
  v == null || Number.isNaN(v) ? "–" : v.toLocaleString("de-AT", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const pct = (v) => (v == null ? "–" : `${Math.round(v * 100)} %`);
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

const timeFmt = new Intl.DateTimeFormat("de-AT", { timeZone: TZ, weekday: "short", hour: "numeric", minute: "2-digit", hour12: false });
const dayFmt = new Intl.DateTimeFormat("de-AT", { timeZone: TZ, day: "numeric", month: "numeric" });
function parts(date) {
  const p = Object.fromEntries(timeFmt.formatToParts(date).map((x) => [x.type, x.value]));
  return { weekday: p.weekday.replace(".", ""), hour: Number(p.hour) % 24, minute: Number(p.minute) };
}
const hourLabel = (date) => {
  const p = parts(date);
  return p.minute === 0 ? `${p.hour} Uhr` : `${p.hour}:${String(p.minute).padStart(2, "0")} Uhr`;
};
const clock = (date) => {
  const p = parts(date);
  return `${p.hour}:${String(p.minute).padStart(2, "0")}`;
};
const ageMinutes = (iso) => Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
function ageText(minutes) {
  if (minutes < 1) return "gerade eben";
  if (minutes < 60) return `vor ${minutes} Min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest ? `vor ${hours} Std ${rest} Min` : `vor ${hours} Std`;
}
function modelName(id) { return MODELS[id] ? MODELS[id].name : id; }
function modelSlot(id) { return MODELS[id] ? MODELS[id].slot : "m1"; }

// ---------------------------------------------------------------- state
const state = {
  place: (location.hash.slice(1) || localStorage.getItem("wetter:place") || "wien"),
  data: null,
  evaluation: null,
  lead: 24,
  cursor: 0,
  loadId: 0,
};
if (!PLACES.some(([id]) => id === state.place)) state.place = "wien";

// ---------------------------------------------------------------- loading
async function fetchJson(path) {
  const response = await fetch(`${path}?t=${Math.floor(Date.now() / 60000)}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response.json();
}

async function load() {
  const id = ++state.loadId;
  const place = state.place;
  const key = `wetter:data:${place}`;
  document.body.classList.add("loading");

  let cached = null;
  try { cached = JSON.parse(localStorage.getItem(key) || "null"); } catch (_) { /* ignore */ }
  if (cached && !state.data) { state.data = cached; render(); }

  let offline = false;
  try {
    const fresh = await fetchJson(`${place}/weather.json`);
    if (id !== state.loadId) return;
    state.data = fresh;
    try { localStorage.setItem(key, JSON.stringify(fresh)); } catch (_) { /* storage full or private mode */ }
  } catch (_) {
    offline = true;
    if (!state.data) state.data = cached;
  }
  state.offline = offline || navigator.onLine === false;
  try {
    const evaluation = await fetchJson("evaluation.json");
    if (id === state.loadId) {
      state.evaluation = evaluation;
      try { localStorage.setItem("wetter:evaluation", JSON.stringify(evaluation)); } catch (_) { /* ignore */ }
    }
  } catch (_) {
    if (!state.evaluation) {
      try { state.evaluation = JSON.parse(localStorage.getItem("wetter:evaluation") || "null"); } catch (_) { /* ignore */ }
    }
  }
  if (id !== state.loadId) return;
  document.body.classList.remove("loading");
  render();
}

// ---------------------------------------------------------------- rendering
function render() {
  renderTabs();
  const d = state.data;
  if (!d) {
    $("sentence").textContent = state.offline ? "Keine Verbindung und noch keine gespeicherten Daten." : "Lade …";
    return;
  }
  renderNow(d);
  renderForecast(d);
  renderEvaluation();
}

function renderTabs() {
  const box = $("place-tabs");
  box.replaceChildren(
    ...PLACES.map(([id, name]) => {
      const b = h("button", { class: "tab", role: "tab", "aria-selected": String(id === state.place), text: name });
      b.addEventListener("click", () => {
        if (id === state.place) return;
        state.place = id;
        state.data = null;
        state.cursor = 0;
        localStorage.setItem("wetter:place", id);
        history.replaceState(null, "", `#${id}`);
        load();
      });
      return b;
    })
  );
}

function renderNow(d) {
  const now = d.now || {};
  const banner = $("banner");
  const notes = [];
  if (state.offline) notes.push("Keine Verbindung: Das ist der zuletzt gespeicherte Stand.");
  if (ageMinutes(d.generated_at) > STALE_DATA_MINUTES) notes.push(`Die Daten sind alt (Stand ${ageText(ageMinutes(d.generated_at))}).`);
  if (now.available && now.stale) notes.push(`Die letzte Messung ist veraltet (${ageText(now.age_minutes)}).`);
  if ((d.problems || []).length) notes.push(`Hinweis: ${d.problems[0]}`);
  banner.hidden = notes.length === 0;
  banner.textContent = notes.length ? `⚠ ${notes.join(" ")}` : "";

  $("updated").textContent = `Stand ${ageText(ageMinutes(d.generated_at))}`;
  $("hero-temp").textContent = now.available ? num(now.temp_c, 1) : "–";
  $("sentence").textContent = d.summary ? d.summary.text : "";
  $("agree").textContent = d.summary && d.summary.agreement ? d.summary.agreement.text : "";

  if (now.available) {
    const st = now.station;
    $("station").textContent = `Gemessen ${ageText(now.age_minutes)} · ${st.name} (${num(st.distance_km, 1)} km von der Stadtmitte, ${Math.round(st.altitude_m)} m)`;
  } else {
    $("station").textContent = "Keine aktuelle Messung verfügbar.";
  }

  const raining = now.available ? (now.raining_now === true ? "Ja" : now.raining_now === false ? "Nein" : "–") : "–";
  const stats = [
    ["Luftfeuchte", now.available && now.humidity_pct != null ? `${Math.round(now.humidity_pct)} %` : "–"],
    ["Wind", now.available && now.wind_kmh != null ? `${num(now.wind_kmh, 0)} km/h` : "–"],
    ["Böen", now.available && now.gust_kmh != null ? `${num(now.gust_kmh, 0)} km/h` : "–"],
    ["Luftdruck", now.available && now.pressure_hpa != null ? `${num(now.pressure_hpa, 0)} hPa` : "–"],
    ["Regen, letzte Std.", now.available && now.precip_last_hour_mm != null ? `${num(now.precip_last_hour_mm, 1)} mm` : "–"],
    ["Regnet gerade", raining],
  ];
  $("stats").replaceChildren(...stats.map(([label, value]) => h("div", {}, h("dt", { text: label }), h("dd", { text: value }))));

  renderNowcast(d.nowcast);
}

function renderNowcast(nowcast) {
  const box = $("nowcast");
  if (!nowcast || !nowcast.steps || !nowcast.steps.length) { box.hidden = true; return; }
  box.hidden = false;
  const steps = nowcast.steps.slice(0, 12);
  $("nowcast-strip").style.gridTemplateColumns = `repeat(${steps.length}, 1fr)`;
  $("nowcast-strip").replaceChildren(
    ...steps.map((step) => {
      const wet = step.rr_mm != null && step.rr_mm >= NOWCAST_RAIN_MM;
      const cell = h("i", { class: step.rr_mm == null ? "unk" : wet ? "wet" : "" });
      cell.title = `${clock(new Date(step.t))}: ${step.rr_mm == null ? "keine Angabe" : wet ? "Regen" : "trocken"}`;
      return cell;
    })
  );
  $("nowcast-from").textContent = clock(new Date(steps[0].t));
  $("nowcast-to").textContent = clock(new Date(steps[steps.length - 1].t));
}

// ---------------------------------------------------------------- forecast chart
const VB_W = 360, L = 34, R = 6;
const PANELS = {
  temp: { top: 16, h: 100, title: 10 },
  rain: { top: 144, h: 60, title: 134 },
  vote: { top: 214, h: 10, title: 0 },
  wind: { top: 264, h: 50, title: 254 },
};
const VB_H = 338;

function niceTicks(min, max, count) {
  const span = Math.max(max - min, 1e-6);
  const raw = span / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
  const ticks = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) ticks.push(Math.round(v * 1e6) / 1e6);
  return ticks;
}

function pathSegments(values, xOf, yOf) {
  let d = "";
  let open = false;
  values.forEach((v, i) => {
    if (v == null) { open = false; return; }
    d += `${open ? "L" : "M"}${xOf(i).toFixed(1)},${yOf(v).toFixed(1)}`;
    open = true;
  });
  return d;
}

function bandPath(lows, highs, xOf, yOf) {
  let d = "";
  let run = [];
  const flush = () => {
    if (run.length > 1) {
      d += "M" + run.map((i) => `${xOf(i).toFixed(1)},${yOf(highs[i]).toFixed(1)}`).join("L");
      d += "L" + run.slice().reverse().map((i) => `${xOf(i).toFixed(1)},${yOf(lows[i]).toFixed(1)}`).join("L") + "Z";
    }
    run = [];
  };
  lows.forEach((lo, i) => (lo == null || highs[i] == null ? flush() : run.push(i)));
  flush();
  return d;
}

function renderForecast(d) {
  const fc = d.forecast;
  const svg = $("chart");
  const legend = $("legend");
  svg.replaceChildren();
  legend.replaceChildren();
  $("readout").replaceChildren();
  if (!fc || !fc.t || !fc.t.length || !fc.models.length) {
    $("readout").textContent = "Keine Prognosedaten verfügbar.";
    return;
  }

  const models = MODEL_ORDER.filter((m) => fc.models.includes(m)).concat(fc.models.filter((m) => !MODELS[m]));
  const n = fc.t.length;
  const times = fc.t.map((t) => new Date(t));
  const plotW = VB_W - L - R;
  const step = plotW / n;
  const xOf = (i) => L + (i + 0.5) * step;

  svg.setAttribute("viewBox", `0 0 ${VB_W} ${VB_H}`);

  // legend (identity never relies on colour alone: names are written out)
  for (const m of models) {
    const li = h("li", {}, h("span", { class: `key ${modelSlot(m)}` }), h("span", { text: modelName(m) }));
    li.title = MODELS[m] ? MODELS[m].long : m;
    legend.append(li);
  }
  legend.append(h("li", {}, h("span", { class: "key band" }), h("span", { text: "Spanne der Modelle" })));

  const series = (variable) => models.map((m) => (fc[variable] && fc[variable][m]) || new Array(n).fill(null));
  const stat = (variable, pick) => {
    const rows = series(variable);
    return Array.from({ length: n }, (_, i) => {
      const vals = rows.map((r) => r[i]).filter((v) => v != null);
      return vals.length >= 2 ? pick(vals) : null;
    });
  };

  // ---- x grid and axis labels (Vienna time)
  const gridTop = PANELS.temp.top, gridBottom = PANELS.wind.top + PANELS.wind.h;
  times.forEach((t, i) => {
    const p = parts(t);
    if (p.hour % 6 !== 0) return;
    const x = xOf(i) - step / 2 + step / 2;
    s("line", { class: "grid", x1: x, x2: x, y1: gridTop, y2: gridBottom }, svg);
    s("text", { x, y: VB_H - 6, "text-anchor": "middle", text: p.hour === 0 ? p.weekday : String(p.hour) }, svg);
  });
  s("text", { x: L - 4, y: VB_H - 6, "text-anchor": "end", text: "Uhr" }, svg);

  const panelAxes = (panel, domainMin, domainMax, ticks, formatTick) => {
    const yOf = (v) => panel.top + panel.h - ((v - domainMin) / (domainMax - domainMin)) * panel.h;
    ticks.forEach((tick) => {
      const y = yOf(tick);
      s("line", { class: tick === domainMin ? "axis" : "grid", x1: L, x2: VB_W - R, y1: y, y2: y }, svg);
      s("text", { x: L - 4, y: y + 3, "text-anchor": "end", text: formatTick(tick) }, svg);
    });
    return yOf;
  };

  // ---- temperature
  const temps = series("temp_c").flat().filter((v) => v != null);
  const tMin = Math.floor(Math.min(...temps)) - 1, tMax = Math.ceil(Math.max(...temps)) + 1;
  const tTicks = niceTicks(tMin, tMax, 4);
  s("text", { class: "ptitle", x: L, y: PANELS.temp.title, text: "Temperatur °C" }, svg);
  const yTemp = panelAxes(PANELS.temp, tMin, tMax, tTicks, (v) => String(v));
  s("path", { class: "band", d: bandPath(stat("temp_c", (v) => Math.min(...v)), stat("temp_c", (v) => Math.max(...v)), xOf, yTemp) }, svg);
  if (tMin < 0 && tMax > 0) s("line", { class: "axis", x1: L, x2: VB_W - R, y1: yTemp(0), y2: yTemp(0) }, svg);
  models.forEach((m, k) => {
    s("path", { class: `line ${modelSlot(m)}`, d: pathSegments(series("temp_c")[k], xOf, yTemp) }, svg);
  });

  // ---- rain: bars = median of the models, strip below = how many models see rain
  const rainMed = fc.consensus.precip_median;
  const rMaxRaw = Math.max(0, ...rainMed.filter((v) => v != null));
  const rMax = [1, 2, 5, 10, 20, 50].find((v) => v >= rMaxRaw * 1.1) || 50;
  s("text", { class: "ptitle", x: L, y: PANELS.rain.title, text: "Regen mm pro Stunde (Median der Modelle)" }, svg);
  const yRain = panelAxes(PANELS.rain, 0, rMax, [0, rMax / 2, rMax], (v) => String(v));
  const barW = clamp(step - 2, 2, 24);
  rainMed.forEach((v, i) => {
    if (v == null || v <= 0) return;
    const hgt = Math.max(1.5, PANELS.rain.top + PANELS.rain.h - yRain(v));
    const x = xOf(i) - barW / 2, y = PANELS.rain.top + PANELS.rain.h - hgt, r = Math.min(4, barW / 2, hgt);
    s("path", { class: "bar", d: `M${x},${y + hgt}L${x},${y + r}Q${x},${y} ${x + r},${y}L${x + barW - r},${y}Q${x + barW},${y} ${x + barW},${y + r}L${x + barW},${y + hgt}Z` }, svg);
  });
  s("text", { class: "ptitle", x: L, y: PANELS.vote.top - 3, text: "" }, svg);
  fc.consensus.rain_votes.forEach((votes, i) => {
    const total = fc.consensus.models_n[i];
    const x = xOf(i) - barW / 2;
    if (!total) {
      return; // no model data for this hour: leave the cell blank
    } else if (votes === 0) {
      s("rect", { class: "cell", x, y: PANELS.vote.top, width: barW, height: PANELS.vote.h, rx: 2, fill: "var(--grid)" }, svg);
    } else {
      s("rect", { class: "cell", x, y: PANELS.vote.top, width: barW, height: PANELS.vote.h, rx: 2, fill: "var(--rain)", "fill-opacity": (0.25 + 0.75 * (votes / total)).toFixed(2) }, svg);
    }
  });
  s("text", { x: L, y: PANELS.vote.top + PANELS.vote.h + 11, text: "Streifen: kräftiger = mehr Modelle sagen Regen, grau = keines" }, svg);

  // ---- wind
  const winds = series("wind_kmh").flat().filter((v) => v != null);
  const wMax = Math.max(20, Math.ceil(Math.max(...winds) / 10) * 10);
  s("text", { class: "ptitle", x: L, y: PANELS.wind.title, text: "Wind km/h" }, svg);
  const yWind = panelAxes(PANELS.wind, 0, wMax, [0, wMax / 2, wMax], (v) => String(v));
  s("path", { class: "band", d: bandPath(stat("wind_kmh", (v) => Math.min(...v)), stat("wind_kmh", (v) => Math.max(...v)), xOf, yWind) }, svg);
  s("path", { class: "line median", d: pathSegments(fc.consensus.wind_median, xOf, yWind) }, svg);

  // ---- cursor layer
  const cursor = s("line", { class: "cursor", y1: gridTop, y2: gridBottom, x1: 0, x2: 0 }, svg);
  const dots = models.map((m) => s("circle", { class: `dot ${modelSlot(m)}`, r: 4, cx: 0, cy: 0 }, svg));
  const windDot = s("circle", { class: "dot", r: 4, cx: 0, cy: 0, fill: "var(--ink)" }, svg);

  const readout = (i) => {
    const box = $("readout");
    const t = times[i];
    const p = parts(t);
    const head = h("div", { class: "rh" }, h("span", { text: `${p.weekday} ${hourLabel(t)}` }), h("span", { text: `Regen = Summe der Stunde bis ${hourLabel(t)}` }));
    const table = h("table", {}, h("thead", {}, h("tr", {}, h("th", { text: "Modell" }), h("th", { text: "°C" }), h("th", { text: "mm" }), h("th", { text: "km/h" }))));
    const body = h("tbody");
    models.forEach((m) => {
      const t0 = fc.temp_c[m] ? fc.temp_c[m][i] : null;
      const r0 = fc.precip_mm[m] ? fc.precip_mm[m][i] : null;
      const w0 = fc.wind_kmh[m] ? fc.wind_kmh[m][i] : null;
      body.append(
        h("tr", {}, h("td", {}, h("span", { class: `key ${modelSlot(m)}` }), " ", modelName(m)),
          h("td", {}, h("strong", { text: num(t0, 1) })), h("td", {}, h("strong", { text: num(r0, 1) })), h("td", {}, h("strong", { text: num(w0, 0) })))
      );
    });
    body.append(h("tr", {}, h("td", { text: "Median" }), h("td", { text: num(fc.consensus.temp_median[i], 1) }), h("td", { text: num(fc.consensus.precip_median[i], 1) }), h("td", { text: num(fc.consensus.wind_median[i], 0) })));
    table.append(body);
    const votes = fc.consensus.rain_votes[i], total = fc.consensus.models_n[i];
    const voteText = !total ? "Keine Modelldaten für diese Stunde." : votes === 0 ? `Kein Modell sagt Regen (0 von ${total}).` : `${votes} von ${total} Modellen sagen Regen.`;
    box.replaceChildren(head, table, h("div", { class: "votes", text: voteText }));
  };

  const setCursor = (i) => {
    i = clamp(i, 0, n - 1);
    state.cursor = i;
    const x = xOf(i);
    cursor.setAttribute("x1", x); cursor.setAttribute("x2", x);
    models.forEach((m, k) => {
      const v = fc.temp_c[m] ? fc.temp_c[m][i] : null;
      dots[k].style.display = v == null ? "none" : "";
      if (v != null) { dots[k].setAttribute("cx", x); dots[k].setAttribute("cy", yTemp(v)); }
    });
    const w = fc.consensus.wind_median[i];
    windDot.style.display = w == null ? "none" : "";
    if (w != null) { windDot.setAttribute("cx", x); windDot.setAttribute("cy", yWind(w)); }
    readout(i);
  };

  const overlay = s("rect", { x: L, y: 0, width: plotW, height: VB_H, fill: "transparent" }, svg);
  const indexFrom = (event) => {
    const box = svg.getBoundingClientRect();
    const x = ((event.clientX - box.left) / box.width) * VB_W;
    return clamp(Math.round((x - L) / step - 0.5), 0, n - 1);
  };
  overlay.addEventListener("pointerdown", (e) => { overlay.setPointerCapture(e.pointerId); setCursor(indexFrom(e)); });
  overlay.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse" || e.buttons) setCursor(indexFrom(e)); });
  svg.onkeydown = (e) => {
    const move = { ArrowLeft: -1, ArrowRight: 1, ArrowDown: -1, ArrowUp: 1, PageDown: -6, PageUp: 6 }[e.key];
    if (move) { e.preventDefault(); setCursor(state.cursor + move); }
    else if (e.key === "Home") { e.preventDefault(); setCursor(0); }
    else if (e.key === "End") { e.preventDefault(); setCursor(n - 1); }
  };

  setCursor(Math.min(state.cursor, n - 1));
  renderTable(fc, models, times);
}

function renderTable(fc, models, times) {
  const details = $("table-view");
  const build = () => {
    const head = h("tr", {}, h("th", { text: "Zeit" }), ...models.map((m) => h("th", { text: `${modelName(m)} °C` })),
      h("th", { text: "Regen mm (Median)" }), h("th", { text: "Modelle mit Regen" }), h("th", { text: "Wind km/h (Median)" }));
    const rows = times.map((t, i) =>
      h("tr", {}, h("td", { text: `${parts(t).weekday} ${hourLabel(t)}` }),
        ...models.map((m) => h("td", { text: num(fc.temp_c[m] ? fc.temp_c[m][i] : null, 1) })),
        h("td", { text: num(fc.consensus.precip_median[i], 1) }),
        h("td", { text: fc.consensus.models_n[i] ? `${fc.consensus.rain_votes[i]} von ${fc.consensus.models_n[i]}` : "–" }),
        h("td", { text: num(fc.consensus.wind_median[i], 0) }))
    );
    $("table-body").replaceChildren(h("table", {}, h("thead", {}, head), h("tbody", {}, ...rows)));
  };
  details.ontoggle = () => { if (details.open) build(); };
  if (details.open) build(); else $("table-body").replaceChildren();
}

// ---------------------------------------------------------------- evaluation
function renderEvaluation() {
  const ev = state.evaluation;
  const body = $("eval-body");
  const chips = $("lead-chips");
  if (!ev || !ev.results || !ev.results.length) {
    chips.replaceChildren();
    $("eval-intro").textContent = "";
    body.replaceChildren(h("p", { class: "note", text: "Noch keine auswertbaren Daten. Die App vergleicht laufend die Prognosen mit den Messwerten; nach dem ersten Tag erscheinen hier die ersten Zahlen." }));
    return;
  }
  const leads = ev.settings.lead_buckets_hours;
  const hoursFor = (lead) => Math.max(0, ...ev.results.filter((r) => r.place === state.place && r.lead_hours === lead).map((r) => r.rain.n || r.temp.n || 0));
  // Start with a lead time that has numbers (preferring 24 h); keep the reader's own choice afterwards.
  if (!leads.includes(state.lead) || (!state.leadChosen && hoursFor(state.lead) === 0)) {
    const withData = leads.filter((lead) => hoursFor(lead) > 0);
    state.lead = withData.includes(24) ? 24 : withData.length ? withData.reduce((a, b) => (hoursFor(b) > hoursFor(a) ? b : a)) : leads[0];
  }
  chips.replaceChildren(
    ...leads.map((lead) => {
      const b = h("button", { class: "chip", "aria-pressed": String(lead === state.lead), text: `${lead} Std. vorher` });
      if (hoursFor(lead) === 0) b.classList.add("empty");
      b.addEventListener("click", () => { state.lead = lead; state.leadChosen = true; renderEvaluation(); });
      return b;
    })
  );
  const period = ev.period || {};
  const from = period.first_valid ? dayFmt.format(new Date(period.first_valid)) : "";
  const to = period.last_valid ? dayFmt.format(new Date(period.last_valid)) : "";
  const span = from && from === to ? `am ${from}` : `vom ${from} bis ${to}`;
  $("eval-intro").textContent = `Vorhersage minus Messung für ${(PLACES.find(([id]) => id === state.place) || [, state.place])[1]}, ausgewertet ${span} Kleiner ist besser.`;

  const rows = ev.results.filter((r) => r.place === state.place && r.lead_hours === state.lead);
  if (!rows.length) {
    body.replaceChildren(h("p", { class: "note", text: "Für diese Vorlaufzeit gibt es noch keine Auswertung." }));
    return;
  }
  const order = (a, b) => (a.temp.mae_c ?? Infinity) - (b.temp.mae_c ?? Infinity);
  const sorted = rows.slice().sort(order);
  const maxMae = Math.max(1, ...sorted.map((r) => r.temp.mae_c || 0));

  const rank = h("ul", { class: "rank", "aria-label": "Mittlerer Temperaturfehler pro Modell" });
  sorted.forEach((r) => {
    const width = r.temp.mae_c == null ? 0 : (r.temp.mae_c / maxMae) * 100;
    const bar = h("div", { class: `bar ${modelSlot(r.model)}` });
    bar.style.width = `${width}%`;
    rank.append(h("li", {}, h("span", { text: modelName(r.model) }), h("div", { class: "bar-track" }, bar),
      h("span", { class: "val", text: r.temp.mae_c == null ? "–" : `${num(r.temp.mae_c, 2)} °C` })));
  });

  // Mean temperature error is already the bar length above, so the table keeps the rest (compact for phones).
  const table = h("table", { class: "eval-table" },
    h("thead", {},
      h("tr", {}, h("th", { text: "" }), h("th", { text: "Temp." }), h("th", { colspan: "3", class: "group", text: "Regen" }), h("th", { text: "" })),
      h("tr", {}, h("th", { text: "Modell" }), h("th", { text: "Abw." }), h("th", { text: "Treffer" }), h("th", { text: "erkannt" }), h("th", { text: "Fehlalarm" }), h("th", { text: "Std." }))),
    h("tbody", {}, ...sorted.map((r) => h("tr", {}, h("td", { text: modelName(r.model) }),
      h("td", { text: r.temp.bias_c == null ? "–" : `${r.temp.bias_c > 0 ? "+" : ""}${num(r.temp.bias_c, 1)} °C` }),
      h("td", { text: pct(r.rain.accuracy) }), h("td", { text: pct(r.rain.rain_detected) }), h("td", { text: pct(r.rain.false_alarm_ratio) }),
      h("td", { text: String(r.rain.n || r.temp.n) }))))
  );
  const hours = Math.max(...sorted.map((r) => r.rain.n || r.temp.n || 0));
  const share = sorted[0].rain.observed_rain_share;
  const notes = [];
  if (hours < MIN_RELIABLE_HOURS) notes.push(h("p", { class: "note warn", text: `⚠ Erst ${hours} Stunden ausgewertet. Die Zahlen sind noch nicht aussagekräftig (erst ab ca. ${MIN_RELIABLE_HOURS} Stunden, besser nach Wochen).` }));
  if (share != null) notes.push(h("p", { class: "note", text: `Regen gab es in ${pct(share)} der Stunden. Ein Modell, das nie Regen vorhersagt, hätte also schon ${pct(1 - share)} Treffer. Vergleiche die Treffer mit diesem Wert.` }));
  notes.push(h("p", { class: "note", text: "Abw. = Abweichung der Temperatur: Vorhersage minus Messung im Schnitt (plus: zu warm). Treffer = Anteil der Stunden mit richtigem Ja/Nein beim Regen, erkannt = Anteil der Regenstunden, die vorhergesagt wurden, Fehlalarm = Anteil der vorhergesagten Regenstunden, in denen es trocken blieb." }));
  notes.push(h("p", { class: "note", text: "Regen bedeutet mindestens 0,1 mm in der Stunde. Die Vorlaufzeit zählt vom Abruf der Prognose, nicht vom Start des Modelllaufs. Die Messstation liegt nicht in der Stadtmitte." }));
  body.replaceChildren(rank, h("div", { class: "tablewrap" }, table), ...notes);
}

// ---------------------------------------------------------------- widget install helper
function setupWidgetCopy() {
  const button = $("copy-widget");
  const message = $("copy-msg");
  button.addEventListener("click", async () => {
    try {
      const response = await fetch("Wetter.js", { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      await navigator.clipboard.writeText(await response.text());
      message.textContent = "Kopiert. Jetzt in Scriptable einfügen.";
    } catch (_) {
      message.replaceChildren("Kopieren hat nicht geklappt. Öffne ", h("a", { href: "Wetter.js", text: "diese Datei" }),
        ", halte den Text gedrückt, wähle „Alles auswählen“ und dann „Kopieren“.");
    }
  });
}

// ---------------------------------------------------------------- start
setupWidgetCopy();
render();
load();
setInterval(() => { if (!document.hidden) load(); }, REFRESH_MS);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && state.data && ageMinutes(state.data.generated_at) > 2) load();
});
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => { /* offline support is optional */ });
})();
