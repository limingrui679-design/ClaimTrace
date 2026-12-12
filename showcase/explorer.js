const $ = (id) => document.getElementById(id);
const ns = "http://www.w3.org/2000/svg";
const c = (k) => getComputedStyle(document.body).getPropertyValue(k).trim();
function el(tag, attrs, text) {
  const n = document.createElementNS(ns, tag);
  for (const [key, value] of Object.entries(attrs)) n.setAttribute(key, value);
  if (text !== undefined) n.textContent = text;
  return n;
}
function graphic(height) {
  const width = Math.max(245, Math.min(920, $("plot").clientWidth));
  const svg = el("svg", {
    class: "graphic",
    viewBox: `0 0 ${width} ${height}`,
    role: "img",
    "aria-label": $("plot-title").textContent,
  });
  $("plot").replaceChildren(svg);
  return [svg, width];
}
function line(svg, x1, y1, x2, y2, stroke, width = 1, dash = "") {
  svg.append(
    el("line", {
      x1,
      y1,
      x2,
      y2,
      stroke,
      "stroke-width": width,
      "stroke-dasharray": dash,
    }),
  );
}
function label(
  svg,
  x,
  y,
  text,
  anchor = "start",
  color = c("--ink"),
  size = 13,
) {
  svg.append(
    el(
      "text",
      {
        x,
        y,
        "text-anchor": anchor,
        fill: color,
        "font-size": size,
        "font-family": "system-ui,sans-serif",
      },
      text,
    ),
  );
}
function dot(svg, x, y, r, fill) {
  svg.append(el("circle", { cx: x, cy: y, r, fill }));
}
const fixed = (n, d = 2) => Number(n).toFixed(d);
function table(heads, rows) {
  const tbl = document.createElement("table");
  const h = tbl.createTHead().insertRow();
  for (const s of heads) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = s;
    h.append(th);
  }
  const b = tbl.createTBody();
  for (const row of rows) {
    const tr = b.insertRow();
    for (const s of row) tr.insertCell().textContent = s;
  }
  $("numbers").replaceChildren(tbl);
}
function parse(text) {
  const [head, ...rest] = text.trim().split(/\r?\n/);
  const ks = head.split(",");
  return rest.map((row) =>
    Object.fromEntries(row.split(",").map((val, i) => [ks[i], val])),
  );
}
function render(rows) {
  const [s, w] = graphic(245),
    left = 38,
    right = w - 18,
    top = 16,
    bottom = 190;
  const max = +rows[0].initial_width,
    fx = (n) =>
      left + ((right - left) * n) / Number(rows.at(-1).declarations_checked),
    fy = (n) => bottom - ((bottom - top) * n) / max;
  for (const frac of [0, 0.5, 1]) {
    const y = fy(max * frac);
    line(s, left, y, right, y, "#b5c2bb");
    label(s, left - 5, y + 4, fixed(max * frac, 1), "end");
  }
  for (const [k, color] of [
    ["uniform_mean_width", c("--other")],
    ["targeted_width", c("--accent")],
  ]) {
    const pts = rows.map((r) => [fx(+r.declarations_checked), fy(+r[k])]);
    s.append(
      el("polyline", {
        points: pts.map((p) => p.join(",")).join(" "),
        fill: "none",
        stroke: color,
        "stroke-width": 3,
      }),
    );
    for (const [x, y] of pts) dot(s, x, y, 2.8, color);
  }
  for (const n of [0, 100, 200, 300, 426]) label(s, fx(n), 210, n, "middle");
  label(s, (left + right) / 2, 235, "Declarations checked", "middle");
  table(
    [
      "Checked",
      "Priority width",
      "Uniform mean width",
      "Width removed by priority",
    ],
    rows.map((r) => [
      r.declarations_checked,
      fixed(r.targeted_width, 3),
      fixed(r.uniform_mean_width, 3),
      fixed(r.removed_pct, 1) + "%",
    ]),
  );
  const v = rows.find((r) => r.declarations_checked === "50");
  $("take").textContent =
    `With 50 declarations checked, the priority order leaves a width of ${fixed(v.targeted_width)} cases (green), versus ${fixed(v.uniform_mean_width)} cases on average under uniform selection (brown). The comparison uses all ${v.unknown} unresolved declarations.`;
}
let all;
function refresh() {
  if (!all) return;
  render(
    all.filter((row) =>
      [...document.querySelectorAll("select[data-field]")].every(
        (sel) => row[sel.dataset.field] === sel.value,
      ),
    ),
  );
}
async function start() {
  try {
    const response = await fetch("verification-priority.csv");
    if (!response.ok) throw Error(response.status);
    all = parse(await response.text());
    refresh();
    document
      .querySelectorAll("select[data-field]")
      .forEach((s) => s.addEventListener("change", refresh));
    let width = $("plot").clientWidth;
    new ResizeObserver(() => {
      if (width !== $("plot").clientWidth) {
        width = $("plot").clientWidth;
        refresh();
      }
    }).observe($("plot"));
  } catch {
    $("take").textContent =
      "The interactive output could not load. Open the source table below to inspect all scenarios.";
  }
}
start();
