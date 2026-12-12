// The main experiment stays mounted while a specific published comparison is open.
const by = (selector, root = document) => root.querySelector(selector);
const escape = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const fmt = (v, dp = 2) =>
  Number(v)
    .toLocaleString("en-US", { maximumFractionDigits: dp, minimumFractionDigits: dp })
    .replace("-", "−");
const paths = new URL("./", import.meta.url);
const dataUrl = new URL("evidence.json", paths);
const flag = "study";
let report, opened, loading, focusOrigin, priorOverflow;
const url = () => new URL(location.href);
const setLocation = (id, cut) => {
  const u = url();
  u.searchParams.delete(flag);
  u.searchParams.delete("target");
  if (id) {
    u.searchParams.set(flag, id);
    if (cut != null) u.searchParams.set("target", cut);
  }
  history.replaceState(history.state, "", u);
};
const saveFile = (name, type, data) => {
  const a = document.createElement("a");
  a.download = name;
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
};
function asCsv(sheet, cut) {
  const quote = (x) => '"' + String(x ?? "").replaceAll('"', '""') + '"';
  return (
    [
      [
        "Comparison",
        sheet.axis,
        "Lower",
        "Upper",
        "Context",
        "Reference",
        sheet.direction === "le" ? "Maximum" : "Minimum",
        "Source",
      ],
      ...sheet.rows.map(([a, b, l, h, n]) => [
        a,
        b,
        l,
        h,
        n,
        cut,
        meets(sheet, b, cut) ? "met" : "missed",
        report.source,
      ]),
    ]
      .map((row) => row.map(quote).join(","))
      .join("\r\n") + "\r\n"
  );
}
const meets = (sheet, v, cut) => (sheet.direction === "le" ? v <= cut : v >= cut);
function domain(view) {
  if (view.unit === "percent recall") return [97.5, 100];
  const vals = [0, view.goal, ...view.rows.flatMap((r) => r.slice(1, 4)).filter(Number.isFinite)];
  const min = Math.min(...vals),
    max = Math.max(...vals);
  const step = view.step,
    length = max - min || step;
  // A range uses its minimum as the step base. Keep decimal ticks exact
  // in the control, the share link and both downloaded reports.
  const places = String(step).split(".")[1]?.length ?? 0;
  const tick = (i) => Number((i * step).toFixed(places));
  return [
    tick(Math.floor((min < 0 ? min - 0.06 * length : 0) / step)),
    tick(Math.ceil((max > 0 ? max + 0.06 * length : 0) / step)),
  ];
}
function scale(view, x, left, width) {
  const [lo, hi] = domain(view);
  return left + width * ((x - lo) / (hi - lo));
}
function chart(view, cut) {
  const ns = "http://www.w3.org/2000/svg";
  const label = escape(view.axis);
  const tab = by(".trial-paper", opened);
  const s = Math.max(238, Math.floor(tab.clientWidth));
  const narrow = s < 570,
    gap = narrow ? 84 : 62;
  const offset = narrow ? 10 : Math.min(221, Math.round(s * 0.32));
  const numberWidth = narrow ? 10 : view.rows.some((r) => r[2] != null) ? 184 : 98;
  const y0 = 41,
    width = s - offset - numberWidth;
  const span = gap * view.rows.length;
  const h = span + y0 + 13;
  const [lo, hi] = domain(view);
  const tr = (x) => scale(view, x, offset, width);
  const zero = tr(Math.max(lo, 0));
  const color = report.ink;
  const dp = view.precision;
  const pos = tr(cut);
  const lines = view.rows
    .map(([name, point, low, high], i) => {
      const y = y0 + gap * i + gap * 0.5;
      const interval = Number.isFinite(low);
      const val =
        fmt(point, dp) + (interval ? "  [" + fmt(low, dp) + ", " + fmt(high, dp) + "]" : "");
      const xx = tr(point);
      const ok = meets(view, point, cut),
        fill = ok ? color : "#875026";
      const mark = ok
        ? `<circle cx="${xx}" cy="${y}" r="5.7" fill="${fill}" stroke="#fff" stroke-width="1.6"/>`
        : `<path d="M ${xx} ${y - 7} l7 7 -7 7 -7 -7 z" fill="#fff" stroke="${fill}" stroke-width="2.1"/>`;
      const bars =
        lo > 0
          ? ""
          : interval
            ? `<path d="M ${tr(low)} ${y}H${tr(high)} M${tr(low)} ${y - 7}v14 M${tr(high)} ${y - 7}v14" stroke="${fill}" stroke-width="2.5"/>`
            : `<rect x="${Math.min(zero, xx)}" y="${y - 5}" width="${Math.abs(xx - zero)}" height="10" rx="2" fill="${fill}" fill-opacity=".32"/>`;
      return `<g><title>${escape(name)} · ${val}</title>
  <line x1="0" x2="${s}" y1="${y + gap / 2}" y2="${y + gap / 2}" stroke="#dce3e6"/>
  <text x="1" y="${narrow ? y - 22 : y + 5}" font-weight="640">${escape(name)}</text>
  <text x="${s - 1}" text-anchor="end" y="${narrow ? y + 28 : y + 5}" font-size="14">${val}</text>
  <path d="M${offset} ${y}H${s - numberWidth}" stroke="#c8d3d8"/>
  ${bars}${mark}</g>`;
    })
    .join("");
  const labels = [lo, ...(lo < 0 && hi > 0 && Math.min(-lo, hi) / (hi - lo) > 0.27 ? [0] : []), hi];
  const dps = Math.min(dp, Math.max(0, -Math.floor(Math.log10(view.step))));
  const top = labels
    .map(
      (v, i) =>
        `<text x="${tr(v)}" y="20" text-anchor="${i === 0 ? "start" : i === labels.length - 1 ? "end" : "middle"}" font-size="13">${fmt(v, dps)}</text>`,
    )
    .join("");
  const markers = narrow
    ? view.rows
        .map(
          (_, i) =>
            `<path d="M${pos} ${y0 + gap * (i + 0.5) - 14}v28" stroke="#465a67" stroke-width="1.5" stroke-dasharray="4 3"/>`,
        )
        .join("")
    : `<path d="M${pos} 31V${h - 12}" stroke="#465a67" stroke-width="1.5" stroke-dasharray="5 4"/>`;
  tab.innerHTML = `<svg xmlns="${ns}" width="${s}" height="${h}" viewBox="0 0 ${s} ${h}" style="max-width:100%;display:block;height:auto;font:15px -apple-system,BlinkMacSystemFont,Arial,sans-serif;font-variant-numeric:tabular-nums" fill="#172f37" role="img" aria-label="${label}. ${escape(view.read)} Values in the table below."><title>${label}</title>${top}${markers}${lines}</svg>`;
}
function init(sheet, raw) {
  const $ = (selector) => by(selector, opened);
  const [lo, hi] = domain(sheet);
  const cut =
    raw != null && Number.isFinite(+raw) && raw.trim() && +raw >= lo && +raw <= hi
      ? +raw
      : sheet.goal;
  const iv = sheet.rows.some((r) => r[2] != null);
  const test = sheet.direction === "le" ? "Maximum" : "Minimum";
  const decimals = Math.min(6, Math.max(0, String(sheet.step).split(".")[1]?.length || 0));
  const slide = `min="${lo}" max="${hi}" step="${sheet.step}" value="${cut}"`;
  const current = sheet.rows
    .map(
      ([l, x, a, b, n]) =>
        `<tr><th scope="row">${escape(l)}</th><td>${fmt(x, sheet.precision)}</td>${iv ? `<td>${a == null ? "—" : fmt(a, sheet.precision) + " to " + fmt(b, sheet.precision)}</td>` : ""}<td>${escape(n)}</td></tr>`,
    )
    .join("");
  $(".trial-main").innerHTML =
    `<div class="trial-plot"><h3>${escape(sheet.axis)}</h3><p class="trial-caption">${escape(sheet.note)}</p>
 <div class="trial-paper"></div><div class="trial-legend"><span><i></i>Meets target</span><span><i></i>Outside target</span><span><i></i>Target</span></div>
 </div><div class="trial-test">
 <h3>${escape(sheet.question)}</h3><p>${escape(sheet.read)}</p>
 <div class="trial-slider"><label for="trial-cut">${test} · ${escape(sheet.unit)}</label>
 <div><input type="range" id="trial-cut" ${slide}><input type="number" aria-label="Set target directly" ${slide}></div>
 <div class="trial-scale"><span>${fmt(lo, decimals)} to ${fmt(hi, decimals)}</span><button data-set="reset">Reset target</button></div>
 <div class="trial-assess" role="status"></div></div></div>`;
  $(".trial-table").innerHTML =
    `<div tabindex="0" role="region" aria-label="Values and sample sizes"><table><caption>${escape(sheet.axis)}</caption><thead><tr><th scope="col">Comparison</th><th scope="col">Value</th>${iv ? '<th scope="col">Interval</th>' : ""}<th scope="col">Context</th></tr></thead><tbody>${current}</tbody></table></div>`;
  const slider = $("#trial-cut"),
    box = $("input[type=number]");
  function update(v) {
    slider.value = v;
    const t = +slider.value;
    if (document.activeElement !== box) box.value = t;
    const n = sheet.rows.filter((r) => meets(sheet, r[1], t)).length;
    const good = iv
      ? sheet.rows.filter((r) => meets(sheet, sheet.direction === "le" ? r[3] : r[2], t)).length
      : 0;
    $(".trial-assess").textContent =
      `${n} of ${sheet.rows.length} estimates meet the target.${iv ? " " + good + " intervals fall entirely on the required side, including the boundary." : ""}`;
    chart(sheet, t);
    slider.setAttribute("aria-valuetext", fmt(t, decimals) + " " + sheet.unit);
    if (opened.open) setLocation(sheet.id, t);
  }
  slider.oninput = () => update(slider.value);
  box.oninput = () => {
    if (box.value !== "" && box.validity.valid) update(box.value);
  };
  box.onchange = box.onblur = () => {
    box.value = slider.value;
  };
  $("[data-set=reset]").onclick = () => update(sheet.goal);
  $("[data-set=csv]").onclick = () =>
    saveFile(
      report.key + "-" + sheet.id + ".csv",
      "text/csv;charset=utf-8",
      asCsv(sheet, +slider.value),
    );
  $("[data-set=figure]").onclick = () => {
    const svg = $(".trial-paper svg"),
      w = Math.max(892, svg.width.baseVal.value + 60),
      h = svg.height.baseVal.value;
    const title = escape(report.name + "   /   " + sheet.label);
    const target = escape(
      test + " " + slider.value + " " + sheet.unit + "   ·   Filled circles meet the target",
    );
    const desc = escape(report.source);
    const foot = escape(sheet.note);
    const image = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h + 218}" viewBox="0 0 ${w} ${h + 218}"><title>${title}</title><rect width="100%" height="100%" fill="white"/><g fill="#142e39" font-family="Arial,sans-serif"><text x="28" y="36" font-size="17">${title}</text><text x="28" y="72" font-weight="bold" font-size="23">${escape(sheet.axis)}</text><text x="28" y="103" font-size="15">${target}</text><g transform="translate(28,118)">${svg.outerHTML}</g><text x="28" y="${h + 158}" font-size="14">${foot}</text><text x="28" y="${h + 189}" font-size="14">${desc}</text></g></svg>`;
    saveFile(report.key + "-" + sheet.id + ".svg", "image/svg+xml", image);
  };
  update(cut);
}
function selectView(id, cut) {
  const sheet = report.views.find((v) => v.id === id) || report.views[0];
  for (const btn of opened.querySelectorAll("[data-sheet]"))
    btn.setAttribute("aria-pressed", String(btn.dataset.sheet === sheet.id));
  init(sheet, cut);
  by(".trial-more", opened).open = false;
  by(".trial-message", opened).textContent = "";
}
async function show(origin) {
  if (opened || loading) return;
  loading = true;
  // A native popover records activation even while the module is in flight.
  // Dismissing it cancels the pending open, including during the data request.
  const pending = by("#study-pending");
  const waiting = !report && typeof pending?.showPopover === "function";
  if (waiting && !pending.matches(":popover-open")) pending.showPopover();
  try {
    if (!report) {
      const resp = await fetch(dataUrl);
      if (!resp.ok) throw Error("Study unavailable");
      report = await resp.json();
      if (waiting && !pending.matches(":popover-open")) return;
    }
  } catch {
    if (origin) {
      origin.textContent = "Retry study";
      origin.setAttribute("aria-label", "Study unavailable, retry");
    }
    return;
  } finally {
    if (waiting && pending.matches(":popover-open")) pending.hidePopover();
    loading = false;
  }
  focusOrigin = origin || by("[data-study-open]");
  const d = document.createElement("dialog");
  d.id = "validation-study";
  d.setAttribute("aria-labelledby", "study-title");
  d.style.setProperty("--trial", report.ink);
  d.style.setProperty("--trial-bg", report.pale);
  d.innerHTML = `<div class="trial-bar"><strong>${escape(report.name)}</strong><button data-set="close" autofocus>Close<span aria-hidden="true"> ×</span></button></div>
 <div class="trial-body"><span class="trial-kicker">${escape(report.tag)}</span>
 <h2 id="study-title">${escape(report.title)}</h2>
 <p class="trial-lead">${escape(report.lead)}</p>
 <div class="trial-choices" role="group" aria-label="Comparison to display">${report.views.map((v) => `<button data-sheet="${v.id}">${escape(v.label)}</button>`).join("")}</div>
 <div class="trial-main"></div>
 <details class="trial-more"><summary>Table and sample details</summary><div class="trial-table"></div></details>
 <div class="trial-notes"><section><h3>How it was tested</h3><p>${escape(report.method)}</p></section><section><h3>What changes the decision</h3><p>${escape(report.scope)}</p></section></div>
 <p class="trial-source">${escape(report.source)} · <a href="${escape(report.repo)}" target="_blank" rel="noopener noreferrer">Reproduce on GitHub</a></p>
 <div class="trial-actions"><button data-set="copy">Copy view link</button><button data-set="csv">Download CSV</button><button data-set="figure">Save chart</button><a href="${dataUrl.href}" download>Study data</a></div>
 <p class="trial-message" role="status"></p></div>`;
  document.body.append(d);
  opened = d;
  priorOverflow = document.body.style.overflow;
  document.body.style.overflow = "hidden";
  d.showModal();
  by("[data-set=close]", d).onclick = () => d.close();
  d.onclose = () => {
    resize.disconnect();
    d.remove();
    opened = null;
    setLocation("", null);
    document.body.style.overflow = priorOverflow;
    if (focusOrigin?.isConnected) focusOrigin.focus({ preventScroll: true });
  };
  by("[data-set=copy]", d).onclick = async () => {
    const msg = by(".trial-message", d);
    const link = new URL(location.pathname, location.origin);
    for (const key of ["study", "target"]) link.searchParams.set(key, url().searchParams.get(key));
    try {
      await navigator.clipboard.writeText(link.href);
      msg.textContent = "View link copied.";
    } catch {
      msg.textContent = "Copy this view link · " + link.href;
    }
  };
  for (const b of d.querySelectorAll("[data-sheet]")) b.onclick = () => selectView(b.dataset.sheet);
  selectView(url().searchParams.get(flag), url().searchParams.get("target"));
  let prev = 0;
  const resize = new ResizeObserver(() => {
    if (!opened) return;
    const width = by(".trial-paper", d).clientWidth;
    if (width === prev) return;
    prev = width;
    const v = report.views.find(
      (x) => x.id === by("[data-sheet][aria-pressed=true]", d).dataset.sheet,
    );
    if (v) chart(v, +by("#trial-cut", d).value);
  });
  resize.observe(by(".trial-main", d));
}
document.addEventListener("click", (ev) => {
  const trigger = ev.target.closest("[data-study-open]");
  if (trigger) {
    ev.preventDefault();
    show(trigger);
  }
});
const early = by("#study-pending");
if (typeof early?.showPopover === "function" && early.matches(":popover-open")) {
  show(document.activeElement?.closest("[data-study-open]") || by("[data-study-open]"));
} else if (url().searchParams.has(flag)) {
  if (document.readyState === "complete") show();
  else window.addEventListener("load", () => show(), { once: true });
}

import "./replication.js";
