import { chromium } from "playwright";
import { readFileSync } from "node:fs";
const load = (name) => JSON.parse(readFileSync(new URL("./" + name, import.meta.url), "utf8"));
const r = load("evidence.json"),
  raw = load("results.json");
const { key: k, accent: a, cap, bg } = r;
const num = (v, p = 0) =>
  v
    .toLocaleString("en-US", { maximumFractionDigits: p, minimumFractionDigits: p })
    .replace("-", "−");
let data, explain;
const set = (t, d) => {
  explain = t;
  data = d;
};
const view = (n, names, d = 0, suffix = "") =>
  r.views[n].rows.map(([n, v], i) => [names?.[i] || n, v, num(v, d) + suffix]);
if (k === "flight")
  set("Revised ranking less baseline", [
    ["Airport quotas", raw.Q4.quota.delta, "+" + raw.Q4.quota.delta],
    ["One pool", raw.Q4.pooled.delta, num(raw.Q4.pooled.delta)],
  ]);
if (k === "retail")
  set(
    "Estimated stockouts · UK simulation",
    r.views.slice(0, 2).map((v, i) => {
      let n = v.rows[1][1] - v.rows[0][1];
      return [i ? "Equal purchases" : "Equal ceiling", n, (n > 0 ? "+" : "") + num(n)];
    }),
  );
if (k === "wear")
  set(
    "Learned selector less simple margin",
    view(2, ["Walk", "Upstairs", "Downstairs", "Sit", "Stand", "Lie down"]),
  );
if (k === "pickup")
  set("Simulated flags × recorded outcomes", [
    ["No alert that day", raw.total.late_on_zero_budget_days],
    [
      "Missed on active days",
      raw.total.late - raw.total.guard - raw.total.late_on_zero_budget_days,
    ],
    ["Detected", raw.total.guard],
  ]);
if (k === "battery") set("$1 change fee · $5/MWh wear", view(0, null, 3).slice(0, 2));
if (k === "quorum")
  set("Read-back is a simulated test", [
    ["Read flipped", 100, "All"],
    ["Write missing", (raw.totals.omissions_rejected * 100) / raw.totals.writes, "9 / 43,641"],
    ["With read-back", 100, "All"],
  ]);
if (k === "search")
  set("Selective continuation · recall at ten", [
    ["Calibration", raw.graph.targets[2].calibration.recall_pct, "98.83%"],
    ["Test", raw.graph.targets[2].test.recall_pct, "98.53%"],
  ]);
if (k === "education") set("2014 reweighted to the 2013 mix", view(0, null, 2, "%"));
if (k === "treasury")
  set(
    "2.5 bp markup · simulated purchases",
    view(0, null, 2).map(([n, v, s]) => [n + " lots", v, "$" + s]),
  );
if (k === "fin") set("Clear wins after rounding uncertainty", view(0));
if (k === "claim") set("High-impact declarations · 200 trials", view(1, null, 2));
if (k === "civic") set("Two sites · modelled capacity limits", view(0, null, 2, "%"));
const white = "#f9fcfe",
  tan = "#ffbb86",
  mono = "ui-monospace, Menlo, monospace";
function txt(
  x,
  y,
  t,
  size,
  color = white,
  anchor = "start",
  weight = 580,
  font = "-apple-system,Arial,sans-serif",
) {
  return `<text x="${x}" y="${y}" fill="${color}" font-family="${font}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}">${String(t).replaceAll("&", "&amp;")}</text>`;
}
const line = (x, y, X, Y, c = white, op = 1, w = 1) =>
  `<path d="M${x} ${y}L${X} ${Y}" stroke="${c}" stroke-opacity="${op}" stroke-width="${w}"/>`;
const rect = (x, y, w, h, c, rx = 0) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${c}"/>`;
function figure() {
  let s = "",
    rowH = Math.min(108, 340 / data.length),
    cy = 184 + (328 - (data.length - 1) * rowH) / 2;
  if (k === "pickup") {
    let t = 0;
    data.forEach(([n, v], i) => {
      s += txt(612, 205 + i * 119, n, 23, white) + txt(1122, 205 + i * 119, v, 32, a, "end");
      for (let p = 0; p < v; p++, t++)
        s += rect(
          613 + p * 21,
          226 + 119 * i,
          15,
          29,
          i === 2 ? a : i === 1 ? tan : "url(#stripe)",
          3,
        );
    });
    if (t !== 46) throw Error("pickup counts");
  } else if (k === "fin") {
    // Rounding uncertainty is counted, not assigned to an arbitrary year.
    s = "";
    data.forEach(([n, v], i) => {
      s += txt(616, 224 + i * 163, n, 26) + txt(1125, 224 + i * 163, v + " / 5", 30, a, "end");
      for (let p = 0; p < 5; p++)
        s += rect(618 + p * 104, 246 + i * 163, 90, 61, p < v ? a : "url(#stripe)", 4);
    });
    s += txt(618, 520, "Hatched blocks are inconclusive", 21);
  } else if (k === "search") {
    const tr = (z) => 630 + (465 * (z - 98.4)) / 0.6;
    s +=
      line(tr(98.75), 180, tr(98.75), 472, tan, 1, 3) +
      txt(tr(98.75), 509, "98.75% target", 23, tan, "middle");
    data.forEach(([n, v, t], i) => {
      let y = 282 + 145 * i;
      s +=
        txt(613, y - 34, n, 26) +
        txt(1122, y - 34, t, 32, a, "end") +
        line(630, y, 1095, y, white, 0.44, 2) +
        `<circle cx="${tr(v)}" cy="${y}" r="12" fill="${a}"/>`;
    });
    s += txt(630, 472, "98.4", 18) + txt(1095, 472, "99.0", 18, white, "end");
  } else {
    const m = Math.min(0, ...data.map((x) => x[1])),
      M = Math.max(0, ...data.map((x) => x[1]));
    const w = k === "wear" ? 267 : 480,
      L = k === "wear" ? 759 : 624;
    const tr = (x) => L + (w * (x - m)) / (M - m),
      zero = tr(0);
    if (m < 0) s += line(zero, cy - 22, zero, cy + (data.length - 1) * rowH + 27, white, 0.4, 1.5);
    data.forEach(([n, v, t], i) => {
      const y = cy + i * rowH,
        ybar = k === "wear" ? y : y + 7;
      s += txt(614, k === "wear" ? y + 7 : y - 17, n, k === "wear" ? 21 : 24);
      s += txt(
        1123,
        k === "wear" ? y + 7 : y - 17,
        t || num(v),
        k === "wear" ? 24 : 29,
        v < 0 ? tan : a,
        "end",
        670,
      );
      s += line(L, ybar, L + w, ybar, white, 0.34, 1.5);
      if (v !== 0)
        s += rect(Math.min(tr(v), zero), ybar - 6, Math.abs(tr(v) - zero), 12, v < 0 ? tan : a, 3);
      s += `<circle cx="${tr(v)}" cy="${ybar}" r="7.7" fill="${v < 0 ? tan : a}"/>`;
    });
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630"><defs><pattern id="stripe" patternUnits="userSpaceOnUse" width="8" height="8"><rect width="8" height="8" fill="#416276"/><path d="M0 8L8 0" stroke="white" stroke-width="2"/></pattern></defs>${s}</svg>`;
}
(async () => {
  const b = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || "chrome" });
  try {
    const p = await b.newPage({ viewport: { width: 1200, height: 630 } });
    await p.setContent(`<style>*{box-sizing:border-box}html,body{margin:0;background:${bg};color:${white};font-family:-apple-system,Arial,sans-serif;font-variant-numeric:tabular-nums}h1{position:absolute;top:143px;left:62px;width:465px;letter-spacing:-.042em;font-size:66px;line-height:1.035;text-wrap:balance;margin:0}h2{position:absolute;left:615px;top:64px;font-weight:570;font-size:29px;line-height:1.17;width:510px;margin:0;letter-spacing:-.016em;text-wrap:balance}strong,p{position:absolute;left:64px;top:60px;color:${a};font-size:30px;letter-spacing:-.032em}p{margin:0;top:auto;bottom:64px;width:445px;font:500 21px/1.4 ${mono};letter-spacing:0}aside{position:absolute;bottom:62px;left:615px;font-size:22px;color:${a}}</style>
 <strong>${r.name}</strong><h1>${r.headline}</h1><p>${r.context}</p><h2>${cap}</h2><aside>${explain}</aside>
 ${figure().replace("</svg>", line(560, 64, 560, 568, white, 0.23) + line(66, 496, 504, 496, a, 0.55, 2) + "</svg>")}`);
    const fit = await p.evaluate(() => {
      const el = document.querySelector("h1");
      while (el.getBoundingClientRect().bottom > 472 || el.scrollWidth > el.clientWidth) {
        const w = parseFloat(getComputedStyle(el).fontSize);
        if (w < 45) return false;
        el.style.fontSize = w - 1 + "px";
      }
      return [...document.querySelectorAll("text,p,aside,h2,strong")].every(
        (e) => e.getBoundingClientRect().right < 1158 && e.getBoundingClientRect().bottom < 585,
      );
    });
    if (!fit) throw Error("Check figure dimensions");
    await p.screenshot({ path: process.argv[2] || "study.png" });
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(k, e.message);
  process.exitCode = 1;
});
