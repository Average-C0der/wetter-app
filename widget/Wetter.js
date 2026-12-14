// Wetter – Scriptable widget (Home Screen and Lock Screen)
// ---------------------------------------------------------------------------
// Shows the current temperature and the one-sentence summary from weather.json.
//
// Setup: install the free app "Scriptable", create a new script, paste this
// whole file, name it "Wetter". Add a Scriptable widget, choose this script and
// enter the place in the widget's "Parameter" field: wien or salzburg
// (empty = wien).
//
// Honest limits: iOS decides when a widget refreshes (usually every 15-60
// minutes, sometimes less often). The widget therefore always shows how old the
// measurement is. Without a connection it shows the last saved data.
// Code and comments are English, everything shown is German.
// ---------------------------------------------------------------------------

const BASES = [
  "https://average-c0der.github.io/wetter-app", // the website (GitHub Pages)
  "https://raw.githubusercontent.com/Average-C0der/wetter-app/live", // fallback: raw file, cached up to 5 min
];
const PLACE_NAMES = { wien: "Wien", salzburg: "Salzburg" };
const APP_URL = "https://average-c0der.github.io/wetter-app/";
const REFRESH_MINUTES = 15;   // a hint for iOS, which makes its own decision
const OLD_DATA_MINUTES = 180; // beyond this the widget says the data is old
const TZ = "Europe/Vienna";

// ---------------------------------------------------------------- pure helpers
function pickPlace(parameter) {
  const id = String(parameter || "").trim().toLowerCase();
  return PLACE_NAMES[id] ? id : "wien";
}

function round(value) { return value == null ? "–" : String(Math.round(value)).replace("-", "−"); }
function decimal(value) { return value == null ? "–" : value.toFixed(1).replace(".", ",").replace("-", "−"); }

// Age of the measurement NOW, not at the time weather.json was written.
function measurementAgeMinutes(data, nowMs) {
  const generated = Date.parse(data.generated_at);
  const elapsed = Number.isNaN(generated) ? 0 : Math.max(0, (nowMs - generated) / 60000);
  const base = data.now && data.now.available ? data.now.age_minutes : null;
  return base == null ? null : Math.round(base + elapsed);
}

function ageText(minutes) {
  if (minutes == null) return "keine Messung";
  if (minutes < 1) return "gerade eben";
  if (minutes < 60) return `vor ${minutes} Min`;
  const h = Math.floor(minutes / 60);
  return minutes % 60 ? `vor ${h} Std ${minutes % 60} Min` : `vor ${h} Std`;
}

// Short wording for the one-line Lock Screen widget, derived from summary.kind.
const INLINE_BY_KIND = {
  raining: "Regen",
  rain_continues: "Regen",
  rain_ends_soon: "Regen endet bald",
  rain_ends_later: "Regen lässt nach",
  rain_soon: "Regen bald",
  rain_later: "später Regen",
  rain_possible: "Regen möglich",
  dry: "trocken",
  no_data: "keine Daten",
};

function inlineText(data) {
  const t = data.now && data.now.available ? `${round(data.now.temp_c)}°` : "–";
  const kind = data.summary && data.summary.kind;
  return `${t} ${INLINE_BY_KIND[kind] || ""}`.trim();
}

function hourLabel(iso) {
  // de-AT formats a bare hour as "15 Uhr", so read the numeric part explicitly.
  const parts = new Intl.DateTimeFormat("de-AT", { timeZone: TZ, hour: "numeric", hour12: false }).formatToParts(new Date(iso));
  const hour = Number(parts.find((part) => part.type === "hour").value);
  return String(hour % 24);
}

// Next hours for the medium widget: every second hour, with a rain marker when most models agree.
function nextHours(data, count) {
  const fc = data.forecast;
  if (!fc || !fc.t || !fc.consensus) return [];
  const out = [];
  for (let i = 0; i < fc.t.length && out.length < count; i += 2) {
    const total = fc.consensus.models_n[i];
    const votes = fc.consensus.rain_votes[i];
    out.push({
      hour: hourLabel(fc.t[i]),
      temp: fc.consensus.temp_median[i],
      rain: total > 0 && votes * 2 > total,
      maybe: total > 0 && votes > 0 && votes * 2 <= total,
    });
  }
  return out;
}

function describe(data, nowMs) {
  const available = data.now && data.now.available;
  const minutes = measurementAgeMinutes(data, nowMs);
  const dataAgeMin = Math.round((nowMs - Date.parse(data.generated_at)) / 60000);
  return {
    place: (data.place && data.place.name) || "Wetter",
    temp: available ? data.now.temp_c : null,
    sentence: (data.summary && data.summary.text) || "Keine Zusammenfassung verfügbar.",
    agreement: (data.summary && data.summary.agreement && data.summary.agreement.text) || "",
    age: ageText(minutes),
    old: Number.isNaN(dataAgeMin) ? false : dataAgeMin > OLD_DATA_MINUTES || (available && data.now.stale === true),
    station: available ? `${data.now.station.name}, ${decimal(data.now.station.distance_km)} km` : "",
  };
}

// ---------------------------------------------------------------- data
async function loadData(place) {
  const fm = FileManager.local();
  const cachePath = fm.joinPath(fm.documentsDirectory(), `wetter-${place}.json`);
  for (const base of BASES) {
    try {
      const request = new Request(`${base}/${place}/weather.json?t=${Math.floor(Date.now() / 60000)}`);
      request.timeoutInterval = 15;
      const data = await request.loadJSON();
      if (data && data.summary && data.now) {
        fm.writeString(cachePath, JSON.stringify(data));
        return { data, offline: false };
      }
    } catch (error) { /* try the next address */ }
  }
  if (fm.fileExists(cachePath)) {
    try { return { data: JSON.parse(fm.readString(cachePath)), offline: true }; } catch (error) { /* fall through */ }
  }
  return null;
}

// ---------------------------------------------------------------- drawing
const INK = Color.dynamic(new Color("#191919"), new Color("#efefef"));
const INK2 = Color.dynamic(new Color("#666666"), new Color("#9c9c9c"));
const RAIN = Color.dynamic(new Color("#257de0"), new Color("#338ced"));
const WARN = Color.dynamic(new Color("#8a5a00"), new Color("#fbb315"));

function text(parent, value, size, weight, color) {
  const t = parent.addText(String(value));
  t.font = weight === "bold" ? Font.boldSystemFont(size) : weight === "semibold" ? Font.semiboldSystemFont(size) : Font.regularSystemFont(size);
  t.textColor = color || INK;
  return t;
}

function footer(parent, info, offline, size) {
  const note = offline ? `Offline · ${info.age}` : info.old ? `⚠ ${info.age}` : info.age;
  const t = text(parent, note, size, "regular", info.old || offline ? WARN : INK2);
  t.lineLimit = 1;
  t.minimumScaleFactor = 0.7;
}

function drawSmall(widget, info, offline) {
  widget.setPadding(12, 14, 10, 14);
  text(widget, info.place, 12, "semibold", INK2).lineLimit = 1;
  text(widget, info.temp == null ? "–" : `${decimal(info.temp)}°`, 34, "semibold");
  widget.addSpacer(2);
  const s = text(widget, info.sentence, 12, "regular");
  s.lineLimit = 4;
  s.minimumScaleFactor = 0.75;
  widget.addSpacer();
  footer(widget, info, offline, 10);
}

function drawMedium(widget, info, hours, offline) {
  widget.setPadding(12, 14, 10, 14);
  const row = widget.addStack();
  row.layoutHorizontally();

  const left = row.addStack();
  left.layoutVertically();
  text(left, info.place, 12, "semibold", INK2).lineLimit = 1;
  text(left, info.temp == null ? "–" : `${decimal(info.temp)}°`, 38, "semibold");
  left.addSpacer();
  footer(left, info, offline, 10);

  row.addSpacer(14);

  const right = row.addStack();
  right.layoutVertically();
  const s = text(right, info.sentence, 14, "regular");
  s.lineLimit = 3;
  s.minimumScaleFactor = 0.8;
  if (info.agreement) {
    right.addSpacer(2);
    const a = text(right, info.agreement, 11, "regular", INK2);
    a.lineLimit = 2;
    a.minimumScaleFactor = 0.8;
  }
  right.addSpacer();
  const cols = right.addStack();
  cols.layoutHorizontally();
  hours.forEach((hr, index) => {
    if (index) cols.addSpacer();
    const col = cols.addStack();
    col.layoutVertically();
    col.centerAlignContent();
    text(col, hr.hour, 10, "regular", INK2).centerAlignText();
    text(col, hr.temp == null ? "–" : `${round(hr.temp)}°`, 13, "semibold").centerAlignText();
    text(col, hr.rain ? "●" : hr.maybe ? "○" : " ", 9, "regular", RAIN).centerAlignText();
  });
}

function drawRectangular(widget, info) {
  widget.addAccessoryWidgetBackground = true;
  text(widget, `${info.place} ${info.temp == null ? "–" : round(info.temp) + "°"}`, 14, "semibold").lineLimit = 1;
  const s = text(widget, info.sentence, 11, "regular");
  s.lineLimit = 3;
  s.minimumScaleFactor = 0.8;
}

function drawCircular(widget, info, data) {
  widget.addAccessoryWidgetBackground = true;
  const stack = widget.addStack();
  stack.layoutVertically();
  stack.centerAlignContent();
  const t = text(stack, info.temp == null ? "–" : `${round(info.temp)}°`, 20, "semibold");
  t.centerAlignText();
  const raining = data.now && data.now.available && data.now.raining_now === true;
  if (raining) text(stack, "Regen", 9, "regular").centerAlignText();
}

function buildWidget(result, family, nowMs) {
  const { data, offline } = result;
  const info = describe(data, nowMs);
  const widget = new ListWidget();
  widget.url = `${APP_URL}#${data.place && data.place.id ? data.place.id : ""}`;
  widget.refreshAfterDate = new Date(nowMs + REFRESH_MINUTES * 60000);

  if (family === "accessoryInline") {
    const t = widget.addText(inlineText(data));
    t.lineLimit = 1;
    return widget;
  }
  if (family === "accessoryRectangular") { drawRectangular(widget, info); return widget; }
  if (family === "accessoryCircular") { drawCircular(widget, info, data); return widget; }

  widget.backgroundColor = Color.dynamic(new Color("#ffffff"), new Color("#191919"));
  if (family === "medium" || family === "large" || family === "extraLarge") drawMedium(widget, info, nextHours(data, 5), offline);
  else drawSmall(widget, info, offline);
  return widget;
}

function buildMessage(place, family) {
  const widget = new ListWidget();
  widget.url = APP_URL;
  if (family === "accessoryInline") { widget.addText("Wetter: keine Daten"); return widget; }
  if (!String(family).startsWith("accessory")) widget.backgroundColor = Color.dynamic(new Color("#ffffff"), new Color("#191919"));
  text(widget, PLACE_NAMES[place] || "Wetter", 13, "semibold", INK2);
  const t = text(widget, "Keine Daten. Bitte Verbindung prüfen.", 12, "regular");
  t.lineLimit = 4;
  widget.refreshAfterDate = new Date(Date.now() + 5 * 60000);
  return widget;
}

// ---------------------------------------------------------------- run
const place = pickPlace(args.widgetParameter);
const family = config.widgetFamily || "medium"; // null = run from inside the app: preview as medium
const result = await loadData(place);
const widget = result ? buildWidget(result, family, Date.now()) : buildMessage(place, family);

if (config.runsInWidget) {
  Script.setWidget(widget);
} else if (family === "small") {
  await widget.presentSmall();
} else {
  await widget.presentMedium();
}
Script.complete();
