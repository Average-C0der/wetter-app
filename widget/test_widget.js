// Runs widget/Wetter.js in Node against a mock of the Scriptable API.
// It checks logic and texts, NOT how the widget looks on an iPhone.
// Usage: node widget/test_widget.js <weather.json>
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const script = fs.readFileSync(path.join(__dirname, "Wetter.js"), "utf8");
const real = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

function makeEnv({ family, parameter, responses, cache }) {
  const files = new Map(Object.entries(cache || {}));
  const requested = [];
  const written = [];
  class Node_ {
    constructor() { this.children = []; this.props = {}; }
    addText(value) { const t = { kind: "text", value, centerAlignText() {} }; this.children.push(t); return t; }
    addStack() { const s = new Node_(); s.kind = "stack"; this.children.push(s); return s; }
    addSpacer() {}
    layoutVertically() {} layoutHorizontally() {} centerAlignContent() {}
    setPadding() {}
  }
  class ListWidget extends Node_ {
    async presentSmall() {} async presentMedium() {}
  }
  const env = {
    ListWidget,
    Color: Object.assign(class { constructor(hex) { this.hex = hex; } }, { dynamic: (l, d) => ({ light: l.hex, dark: d.hex }) }),
    Font: { boldSystemFont: (s) => ({ s }), semiboldSystemFont: (s) => ({ s }), regularSystemFont: (s) => ({ s }) },
    FileManager: { local: () => ({
      documentsDirectory: () => "/docs", joinPath: (a, b) => `${a}/${b}`,
      writeString: (p, v) => { files.set(p, v); written.push(p); }, readString: (p) => files.get(p), fileExists: (p) => files.has(p),
    }) },
    Request: class { constructor(url) { this.url = url; requested.push(url); } async loadJSON() {
      const hit = responses.find(([prefix]) => this.url.startsWith(prefix));
      if (!hit || hit[1] === null) throw new Error("network down");
      return JSON.parse(JSON.stringify(hit[1]));
    } },
    Script: { setWidget(w) { env.captured = w; }, complete() {} },
    config: { widgetFamily: family, runsInWidget: true },
    args: { widgetParameter: parameter },
    Intl, Date, JSON, Math, Number, String, Object, Array, Map, console,
  };
  env.requested = requested; env.written = written;
  return env;
}

const texts = (node) => node.children.flatMap((c) => (c.kind === "text" ? [c.value] : c.kind === "stack" ? texts(c) : []));

async function run(options) {
  const env = makeEnv(options);
  await vm.runInNewContext(`(async () => { ${script}\n })()`, env);
  return env;
}

const fresh = (patch) => {
  const d = JSON.parse(JSON.stringify(real));
  d.generated_at = new Date().toISOString();
  d.now.age_minutes = 7;
  return Object.assign(d, patch || {});
};
const PAGES = "https://average-c0der.github.io/wetter-app/";
const RAW = "https://raw.githubusercontent.com/Average-C0der/wetter-app/live/";

let failed = 0;
const check = (name, ok, extra = "") => { if (!ok) failed++; console.log(`${ok ? "PASS" : "FAIL"}  ${name}${extra ? "  " + extra : ""}`); };

(async () => {
  const data = fresh();
  let env = await run({ family: "small", responses: [[PAGES, data]] });
  let t = texts(env.captured);
  console.log("   small  :", JSON.stringify(t));
  check("small: place, temperature, sentence, age", t[0] === "Wien" && /^\d+,\d°$|^−?\d+,\d°$/.test(t[1]) && t[2] === data.summary.text && /^vor \d+ Min$/.test(t[3]), t.join(" | ").slice(0, 80));
  check("small: tap opens the website", env.captured.url === `${PAGES}#wien`);
  check("small: refresh hint is set (~15 min)", env.captured.refreshAfterDate instanceof Date && env.captured.refreshAfterDate - Date.now() > 14 * 60000);
  check("small: last good data is saved on the device", env.written.length === 1);

  env = await run({ family: "medium", responses: [[PAGES, data]] });
  t = texts(env.captured);
  console.log("   medium :", JSON.stringify(t));
  check("medium: sentence + model agreement + 5 hour columns", t.includes(data.summary.text) && t.includes(data.summary.agreement.text) && t.filter((x) => /^\d+°$|^−\d+°$/.test(x)).length === 5);
  const hourTexts = t.slice(t.indexOf(data.summary.agreement.text) + 1).filter((_, i) => i % 3 === 0);
  const expectedFirst = new Intl.DateTimeFormat("de-AT", { timeZone: "Europe/Vienna", hour: "numeric", hour12: false }).formatToParts(new Date(data.forecast.t[0])).find((p) => p.type === "hour").value;
  check("medium: hour labels are real hours, two hours apart, starting at the first forecast hour",
    hourTexts.length === 5 && hourTexts.every((x) => /^\d{1,2}$/.test(x) && Number(x) < 24) && hourTexts.every((x, i) => i === 0 || (Number(x) - Number(hourTexts[i - 1]) + 24) % 24 === 2) && Number(hourTexts[0]) === Number(expectedFirst) % 24,
    JSON.stringify(hourTexts));
  check("medium: no NaN or undefined anywhere in any text", !t.some((x) => /NaN|undefined|null/.test(String(x))));

  env = await run({ family: "accessoryRectangular", responses: [[PAGES, data]] });
  t = texts(env.captured);
  console.log("   rect   :", JSON.stringify(t));
  check("lock screen rectangular uses the adaptive background", env.captured.addAccessoryWidgetBackground === true && /^Wien -?\d+°$|^Wien −\d+°$/.test(t[0]) && t[1] === data.summary.text);

  env = await run({ family: "accessoryInline", responses: [[PAGES, data]] });
  t = texts(env.captured);
  console.log("   inline :", JSON.stringify(t));
  check("lock screen inline is one short line", t.length === 1 && t[0].length <= 24, JSON.stringify(t[0]));

  env = await run({ family: "accessoryCircular", responses: [[PAGES, data]] });
  t = texts(env.captured);
  console.log("   circle :", JSON.stringify(t));
  check("lock screen circular shows temperature (and rain when it rains)", /°$/.test(t[0]) && (data.now.raining_now ? t[1] === "Regen" : t.length === 1));

  // place selection
  env = await run({ family: "small", parameter: "Salzburg", responses: [[PAGES, fresh()]] });
  check("parameter 'Salzburg' loads salzburg/weather.json", env.requested[0].includes("/salzburg/weather.json"));
  env = await run({ family: "small", parameter: "unsinn", responses: [[PAGES, fresh()]] });
  check("unknown parameter falls back to wien", env.requested[0].includes("/wien/weather.json"));

  // fallbacks
  env = await run({ family: "small", responses: [[PAGES, null], [RAW, fresh()]] });
  check("website down: raw address is used", env.requested.length === 2 && env.requested[1].startsWith(RAW) && texts(env.captured)[0] === "Wien");

  const cached = JSON.stringify(fresh());
  env = await run({ family: "small", responses: [[PAGES, null], [RAW, null]], cache: { "/docs/wetter-wien.json": cached } });
  t = texts(env.captured);
  check("no connection: last saved data with 'Offline'", t[t.length - 1].startsWith("Offline"), JSON.stringify(t[t.length - 1]));

  env = await run({ family: "small", responses: [[PAGES, null], [RAW, null]] });
  t = texts(env.captured);
  check("no connection and nothing saved: clear message", t.some((x) => x.includes("Keine Daten")), JSON.stringify(t));
  env = await run({ family: "accessoryInline", responses: [[PAGES, null], [RAW, null]] });
  check("same for the inline widget", texts(env.captured)[0] === "Wetter: keine Daten");

  // old data and odd values
  const old = fresh({ generated_at: new Date(Date.now() - 5 * 3600e3).toISOString() });
  env = await run({ family: "small", responses: [[PAGES, old]] });
  t = texts(env.captured);
  check("data 5 h old: warning sign and real age", t[t.length - 1].startsWith("⚠") && /Std/.test(t[t.length - 1]), JSON.stringify(t[t.length - 1]));

  const noMeasure = fresh(); noMeasure.now = { available: false, reason: "no measurements" };
  env = await run({ family: "small", responses: [[PAGES, noMeasure]] });
  t = texts(env.captured);
  check("no measurement: dash instead of a temperature", t[1] === "–" && t[t.length - 1].includes("keine Messung"), JSON.stringify(t));

  const cold = fresh(); cold.now.temp_c = -3.4;
  env = await run({ family: "small", responses: [[PAGES, cold]] });
  check("negative temperature uses a real minus sign", texts(env.captured)[1] === "−3,4°", JSON.stringify(texts(env.captured)[1]));

  const widgetAge = fresh(); widgetAge.generated_at = new Date(Date.now() - 20 * 60000).toISOString(); widgetAge.now.age_minutes = 7;
  env = await run({ family: "small", responses: [[PAGES, widgetAge]] });
  t = texts(env.captured);
  check("age adds the time since the file was written (7 + 20 = 27 Min)", t[t.length - 1] === "vor 27 Min", JSON.stringify(t[t.length - 1]));

  console.log(failed ? `\n${failed} FAILED` : "\nall widget checks passed");
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error("SCRIPT ERROR", e); process.exit(2); });
