import nextTest from "./extension.js";
// Read-only study. A link encodes only a slice and a reference row.
// Public study data is independent of any notes or live workspace inputs.
const spec = {
  title: "Does the best review queue change with the budget?",
  answer:
    "With 25 checks, the protected queue found 3.70 high-impact declarations on average versus 3.01 by score. With 50, score led 6.57 to 6.01. Randomizing score ties preserved the reversal.",
  metric: "Mean high-impact declarations found",
  unit: "",
  digits: 2,
  method:
    "Each of 7,070 tests hides eight whole agencies with 425 known declarations, matching the size of the missing agency block. Outside rates use 2,733 records from other agencies. The protected queue first checks large changes in selection probability, then follows those rates. Width measures remaining uncertainty in the expected difference between two policies.",
  boundary:
    "The sets overlap. These trials cannot establish what the eight missing agencies would declare. Agency classifications alone cannot establish harm.",
  source: "OMB federal AI use case inventories, 2024 and 2025",
  sourceUrl: "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory",
  tag: "7,070 tests",
  teaser: "A review rule that beat score ranking at 25 checks fell behind at 50.",
  action: "Adjust checks",
  filter: "Checks and agency mix",
  accent: "#075866",
  tint: "#e0f3f2",
  reading:
    "Higher means more known high-impact declarations recovered in held-out agencies. The remaining width measures uncertainty about the policy comparison.",
  key: "claim",
  code: "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/replication",
  views: [
    {
      name: "50 checks · all sets",
      rows: [
        ["Influence", 2.166337, "Remaining width 5.23 cases · 50 checks"],
        ["Review score", 6.568034, "Remaining width 5.32 cases · 50 checks"],
        ["Outside rate", 6.063083, "Remaining width 8.30 cases · 50 checks"],
        ["Protected rate", 6.010467, "Remaining width 5.29 cases · 50 checks"],
        ["Random ties", 6.837059, "Remaining width 5.32 cases · 50 checks"],
        ["Uniform draw", 6.260904, "Remaining width 9.88 cases · 50 checks"],
      ],
      note: "Higher means more known high-impact declarations recovered in held-out agencies. The remaining width measures uncertainty about the policy comparison.",
    },
    {
      name: "25 checks · all sets",
      rows: [
        ["Influence", 1.086987, "Remaining width 5.60 cases · 25 checks"],
        ["Review score", 3.013154, "Remaining width 6.03 cases · 25 checks"],
        ["Outside rate", 4.131259, "Remaining width 9.10 cases · 25 checks"],
        ["Protected rate", 3.702263, "Remaining width 5.64 cases · 25 checks"],
        ["Random ties", 2.903572, "Remaining width 6.12 cases · 25 checks"],
        ["Uniform draw", 3.130452, "Remaining width 10.54 cases · 25 checks"],
      ],
      note: "Higher means more known high-impact declarations recovered in held-out agencies. The remaining width measures uncertainty about the policy comparison.",
    },
    {
      name: "100 checks · all sets",
      rows: [
        ["Influence", 4.815417, "Remaining width 4.49 cases · 100 checks"],
        ["Review score", 14.812871, "Remaining width 4.61 cases · 100 checks"],
        ["Outside rate", 13.120085, "Remaining width 7.57 cases · 100 checks"],
        ["Protected rate", 12.971853, "Remaining width 4.59 cases · 100 checks"],
        ["Random ties", 15.295796, "Remaining width 4.61 cases · 100 checks"],
        ["Uniform draw", 12.521807, "Remaining width 8.57 cases · 100 checks"],
      ],
      note: "Higher means more known high-impact declarations recovered in held-out agencies. The remaining width measures uncertainty about the policy comparison.",
    },
    {
      name: "50 checks · similar sizes",
      rows: [
        ["Influence", 1.096573, "Remaining width 5.35 cases · 50 checks"],
        ["Review score", 5.077882, "Remaining width 5.44 cases · 50 checks"],
        ["Outside rate", 3.235202, "Remaining width 8.72 cases · 50 checks"],
        ["Protected rate", 3.5, "Remaining width 5.41 cases · 50 checks"],
        ["Random ties", 5.263895, "Remaining width 5.44 cases · 50 checks"],
        ["Uniform draw", 3.605314, "Remaining width 10.69 cases · 50 checks"],
      ],
      note: "Higher means more known high-impact declarations recovered in held-out agencies. The remaining width measures uncertainty about the policy comparison. This subset keeps 3,210 size profiles close to the missing block.",
    },
    {
      name: "25 checks · similar sizes",
      rows: [
        ["Influence", 0.906231, "Remaining width 5.74 cases · 25 checks"],
        ["Review score", 2.06324, "Remaining width 5.80 cases · 25 checks"],
        ["Outside rate", 2.741121, "Remaining width 9.42 cases · 25 checks"],
        ["Protected rate", 2.47352, "Remaining width 5.77 cases · 25 checks"],
        ["Random ties", 2.11101, "Remaining width 6.00 cases · 25 checks"],
        ["Uniform draw", 1.802657, "Remaining width 11.41 cases · 25 checks"],
      ],
      note: "Higher means more known high-impact declarations recovered in held-out agencies. The remaining width measures uncertainty about the policy comparison. This subset keeps 3,210 size profiles close to the missing block.",
    },
    {
      name: "100 checks · similar sizes",
      rows: [
        ["Influence", 1.411215, "Remaining width 4.59 cases · 100 checks"],
        ["Review score", 11.142368, "Remaining width 4.73 cases · 100 checks"],
        ["Outside rate", 7.281308, "Remaining width 7.97 cases · 100 checks"],
        ["Protected rate", 7.260125, "Remaining width 4.71 cases · 100 checks"],
        ["Random ties", 11.076234, "Remaining width 4.72 cases · 100 checks"],
        ["Uniform draw", 7.210629, "Remaining width 9.27 cases · 100 checks"],
      ],
      note: "Higher means more known high-impact declarations recovered in held-out agencies. The remaining width measures uncertainty about the policy comparison. This subset keeps 3,210 size profiles close to the missing block.",
    },
  ],
};
const guide = {
  label: "Where does the ranking flip?",
  actions: [
    [1, 1, "25 checks"],
    [0, 1, "50 checks"],
    [2, 1, "100 checks"],
    [4, 1, "Similar · 25"],
    [3, 1, "Similar · 50"],
  ],
  data: null,
  groups: [],
};

function explorer(spec, guide, route) {
  let context = spec;
  let digits = spec.digits;
  const enc = (s) =>
    String(s).replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
  const num = (v, d = digits) =>
    v
      .toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d })
      .replace(/^-/, "−");
  const signed = (x) => (x > 0 ? "+" : "") + num(x) + (unit === "%" ? " pp" : unit);
  let unit = spec.unit,
    metric = spec.metric;
  const value = (v) => num(v) + unit;
  const dom = (root, q) => root.querySelector(q);
  const viewUrl = (a, b) => {
    const u = new URL(location.pathname, location.origin);
    u.searchParams.set(route, a + "." + b);
    return u;
  };
  function chart(rows, reference, width, standalone = false, slice = "", rangeName = "95% intervals", endpoints) {
    const narrow = width < 600,
      left = narrow ? 9 : Math.max(182, Math.min(245, width * 0.26));
    const right = narrow ? width - 10 : width - 108;
    const W = right - left;
    const spans = rows.some((r) => r[3]);
    const values = endpoints ? endpoints.flat() : rows.flatMap((r) => [r[1], ...(r[3] || [])]);
    const display = (i) => endpoints ? endpoints[i].map(signed).join(" to ") : value(rows[i][1]);
    const lo = Math.min(0, ...values),
      hi = Math.max(0, ...values);
    const x = (v) => left + (W * (v - lo)) / (hi - lo || 1);
    const zero = x(0);
    const stack =
      narrow && rows.some(([label], i) => (label.length + display(i).length) * 7.7 + 25 > width);
    const step = stack ? 95 : narrow ? 78 : 59,
      header = standalone ? 115 : 0;
    const H = header + step * rows.length + 29 + (standalone ? 70 : 0);
    const ink = "#122635",
      accent = spec.accent;
    const text = (x, y, s, sz, weight = 500, anchor = "start", color = ink) =>
      `<text x="${x}" y="${y}" font-size="${sz}" font-weight="${weight}" text-anchor="${anchor}" fill="${color}">${enc(s)}</text>`;
    const line = (a, b, c, d, color, stroke = 1, dash = "") =>
      `<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="${color}" stroke-width="${stroke}" stroke-dasharray="${dash}"/>`;
    const pieces = [
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${H}" width="${width}" height="${H}" role="img" aria-label="${enc(metric + ". " + slice + ". " + rows.map((r, i) => r[0] + " " + display(i) + (r[3] ? " interval " + r[3].map((v) => num(v)).join(" to ") : "")).join(". "))}" font-family="Arial, sans-serif"><rect width="100%" height="100%" fill="white"/>`,
    ];
    if (standalone)
      pieces.push(
        text(12, 32, context.title, 23, 700),
        text(12, 63, metric + "   /   " + slice, 17, 600),
        text(
          12,
          90,
          endpoints ? "Each line spans the possible lead. The diamond marks the reference row. Negative values favor influence." :
          (spans ? "Whiskers show " + rangeName + ". " : "") +
            "Diamond marks the reference. Bars start at zero.",
          15,
        ),
      );
    rows.forEach((row, i) => {
      const [name, v, , ci] = row;
      const top = header + i * step,
        y = top + (stack ? 64 : narrow ? 47 : 29),
        at = endpoints ? x(endpoints[i][0]) : x(v);
      const col = i === reference ? ink : accent;
      if (i === reference)
        pieces.push(
          `<rect x="0" y="${top + 2}" width="100%" height="${step - 4}" rx="6" fill="#edf3f6"/>`,
        );
      const ty = narrow ? top + 23 : y + 5;
      pieces.push(
        text(9, ty, name, narrow ? 13 : 14, i === reference ? 700 : 500),
        text(width - 9, stack ? ty + 18 : ty, display(i), narrow ? 13 : 15, 700, "end", col),
        line(left, y, right, y, "#ced9dd", 2),
        line(zero, y - 15, zero, y + 15, "#5d6c76", 1.1),
        line(endpoints ? x(endpoints[i][1]) : zero, y, at, y, col, ci ? 7 : 11),
      );
      if (endpoints) {
        const end = x(endpoints[i][1]);
        pieces.push(
          line(zero, y - 6, zero, y + 6, "white", 2),
          line(end, y - 8, end, y + 8, col, 2),
        );
      }
      if (ci)
        pieces.push(
          line(x(ci[0]), y, x(ci[1]), y, ink, 1.7),
          ...ci.map((v) => line(x(v), y - 7, x(v), y + 7, ink, 1.8)),
        );
      pieces.push(
        i === reference
          ? `<path d="M${at} ${y - 8} l8 8 -8 8 -8 -8Z" stroke="white" stroke-width="1.5" fill="${col}"/>`
          : `<circle cx="${at}" cy="${y}" r="5.8" stroke="white" stroke-width="1.6" fill="${col}"/>`,
      );
    });
    const lowEnd = H - (standalone ? 70 : 0);
    const ticks = [
      [lo, left, "start"],
      [hi, right, "end"],
    ];
    if (lo < 0 && hi > 0 && Math.min(zero - left, right - zero) > 80)
      ticks.push([0, zero, "middle"]);
    for (const [v, at, a] of ticks)
      pieces.push(text(at, lowEnd - 8, num(v, v === 0 ? 0 : digits), 12, 600, a, "#485866"));
    if (standalone)
      pieces.push(text(12, lowEnd + 24, context.source, 15), text(12, lowEnd + 49, context.code, 14));
    return pieces.join("") + "</svg>";
  }
  function download(name, type, data) {
    const u = URL.createObjectURL(new Blob([data], { type })),
      a = document.createElement("a");
    a.href = u;
    a.download = spec.key + (route === "test" ? "-test-" : "-") + name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 2000);
  }
  function mount(origin, idx = 0, ref = 0) {
    if (document.querySelector("dialog[open]")) return;
    const d = document.createElement("dialog");
    d.id = "replica";
    d.dataset.studyRoute = route;
    d.setAttribute("aria-labelledby", "replica-title");
    d.style.setProperty("--rp", spec.accent);
    document.body.append(d);
    const options = (labels) =>
      labels.map((v, i) => `<option value="${i}">${enc(v)}</option>`).join("");
    const viewOptions = guide.groups.length
      ? guide.groups
          .map(
            ([label, from, to]) =>
              `<optgroup label="${enc(label)}">${spec.views
                .slice(from, to)
                .map((v, n) => `<option value="${n + from}">${enc(v.name)}</option>`)
                .join("")}</optgroup>`,
          )
          .join("")
      : options(spec.views.map((v) => v.name));
    d.innerHTML = `<div class="rp-head"><span>${enc(spec.tag)}</span><button type="button" data-rp="close" autofocus>Close <span aria-hidden="true">×</span></button></div>
 <div class="rp-body">
 <h2 id="replica-title">${enc(spec.title)}</h2><p class="rp-find">${enc(spec.answer)}</p>
 <div class="rp-jumps" role="group" aria-label="${enc(guide.label)}">
 <strong>${enc(guide.label)}</strong>
 ${guide.actions.map(([, , name], i) => `<button type="button" data-jump="${i}">${enc(name)}</button>`).join("")}</div>
 <div class="rp-tools">
 <label ${spec.views.length < 2 ? "hidden" : ""}>${enc(spec.filter)}<select data-rp="slice">${viewOptions}</select></label>
 <label>Compare against<select data-rp="ref"></select></label>
 <button data-rp="reset" type="button">Reset comparison</button>
 </div>
 <div class="rp-cue" role="status" aria-atomic="true"><strong></strong><span></span></div>
 <div class="rp-results">
 <section aria-labelledby="rp-caption"><h3 id="rp-caption">${enc(spec.metric)}</h3>
 <p class="rp-key"></p>
 <div data-rp="plot"></div><p class="rp-reading"></p><div class="rp-filings rp-links"></div></section>
 <section aria-labelledby="rp-caption2"><h3 id="rp-caption2"><span data-rp="difference">Difference from</span> <span data-rp="base"></span></h3>
 <div data-rp="list"></div></section></div>
 <div class="rp-controls">
 <button type="button" data-rp="share">Copy comparison link</button>
 <button type="button" data-rp="image">Save chart (SVG)</button>
 <button type="button" data-rp="csv">Download CSV</button></div>
 <p role="status" class="rp-msg"></p>
 <div class="rp-context"><div><h3>How we tested it</h3><p>${enc(spec.method)}</p></div>
 <div><h3>Reading the result</h3><p>${enc(spec.boundary)}</p></div></div>
 <div class="rp-links"><a target="_blank" rel="noopener noreferrer" href="${enc(spec.sourceUrl)}">${enc(spec.source)} ↗</a>
 <a target="_blank" rel="noopener noreferrer" href="${enc(spec.code)}">Reproduce on GitHub ↗</a>
 <a href="${enc(new URL(route === "test" ? "extension.json" : "replication.json", import.meta.url).href)}" download="${spec.key}-results.json">Full results (JSON)</a></div></div>`;
    if (!guide.actions.length) dom(d, ".rp-jumps").hidden = true;
    if (route === "test") {
      dom(d, ".rp-cue").hidden = true;
      dom(d, ".rp-find").setAttribute("role", "status");
    }
    const el = (n) => dom(d, '[data-rp="' + n + '"]');
    const select = el("slice"),
      pick = el("ref"),
      plot = el("plot"),
      note = dom(d, ".rp-msg");
    let cur, rows;
    const draw = () => {
      if (plot.clientWidth > 0)
        plot.innerHTML = chart(rows, ref, plot.clientWidth, false, cur.name, cur.rangeName, cur.endpoints);
    };
    const fmt = (x, n) => (x > 0 ? "+" : "") + num(x, n);
    function describePair() {
      if (route === "test") return [cur.name, cur.note];

      const pair = idx < 3 ? 0 : 3;
      const gap = (j) => {
        const r = spec.views[j + pair].rows;
        return fmt(r[3][1] - r[1][1], 2);
      };
      return [
        pair
          ? "Similar-sized agencies · protected minus score"
          : "All sets · protected minus score",
        "Extra high-impact declarations found on average at 25 checks " +
          gap(1) +
          ", at 50 checks " +
          gap(0) +
          ", at 100 checks " +
          gap(2) +
          ". These compare two rules. See all six below to check the overall ranking.",
      ];
    }
    const jumps = [...d.querySelectorAll("[data-jump]")];
    jumps.forEach(
      (b, i) =>
        (b.onclick = () => {
          const [slice, base] = guide.actions[i];
          update(slice, base);
        }),
    );
    function update(index, choice) {
      idx = index;
      cur = spec.views[idx];
      context = cur.context ?? spec;
      if (route === "test") {
        dom(d, ".rp-head span").textContent = context.tag;
        dom(d, "#replica-title").textContent = context.title;
        dom(d, ".rp-find").textContent = context.answer;
        const [method, boundary] = d.querySelectorAll(".rp-context p");
        method.textContent = context.method;
        boundary.textContent = context.boundary;
        const [source, code] = d.querySelectorAll(".rp-context + .rp-links a");
        source.textContent = context.source + " ↗";
        source.href = context.sourceUrl;
        code.href = context.code;
      }
      digits = cur.digits ?? spec.digits;
      rows = cur.rows;
      metric = cur.metric || spec.metric;
      unit = cur.unit ?? spec.unit;
      dom(d, "#rp-caption").textContent = metric;
      dom(d, ".rp-filings").innerHTML = (cur.filings || [])
        .map(
          ([name, url]) =>
            `<a href="${enc(url)}" target="_blank" rel="noopener noreferrer">${enc(name)} ↗</a>`,
        )
        .join(" ");

      ref = choice >= 0 && choice < rows.length ? choice : 0;
      select.value = String(idx);
      pick.innerHTML = options(rows.map((r) => r[0]));
      pick.value = String(ref);
      const [label, base] = rows[ref];
      const [headline, reading] = describePair();
      dom(d, ".rp-cue strong").textContent = headline;
      dom(d, ".rp-cue span").textContent = reading;
      jumps.forEach((b, i) => {
        const [slice, base] = guide.actions[i];
        b.setAttribute("aria-pressed", String(idx === slice && ref === base));
      });
      el("difference").textContent = cur.endpoints ? "Width change from" : "Difference from";
      el("base").textContent = label;
      el("list").innerHTML = rows
        .map(
          ([name, v, hint], i) =>
            `<div class="rp-pair"><div><strong>${enc(name)}</strong><b>${i === ref ? "Reference" : enc(signed(v - base))}</b></div><span>${enc(hint)}</span></div>`,
        )
        .join("");
      dom(d, ".rp-key").textContent =
        cur.name +
        " · ◆ Reference" + (cur.endpoints ? " · Line spans the possible range" : "") +
        (rows.some((r) => r[3]) ? " · Whiskers show " + (cur.rangeName || "95% intervals") : "");
      dom(d, ".rp-reading").textContent = cur.note || spec.reading;
      note.textContent = "";
      draw();
      const u = new URL(location.href);
      u.searchParams.set(route, idx + "." + ref);
      history.replaceState(history.state, "", u);
      if (idx || ref) note.textContent = "Showing " + cur.name + " compared with " + label + ".";
    }
    function exportRows() {
      const csv = [
        [
          "Slice",
          "Measure",
          "Group",
          cur.endpoints ? "Range width" : "Value",
          cur.rangeName ? "Minimum over " + cur.rangeName : rows.some((r) => r[3]) ? "Low 95%" : "Lower bound",
          cur.rangeName ? "Maximum over " + cur.rangeName : rows.some((r) => r[3]) ? "High 95%" : "Upper bound",
          "Reference",
          cur.endpoints ? "Width difference" : "Difference",
          "Difference unit",
          "Details",
          "Source",
        ],
        ...rows.map(([name, v, detail, ci], i) => [
          cur.name,
          metric,
          name,
          v,
          (cur.endpoints?.[i] ?? ci)?.[0],
          (cur.endpoints?.[i] ?? ci)?.[1],
          rows[ref][0],
          +(v - rows[ref][1]).toFixed(9),
          cur.endpoints ? "cases" : unit === "%" ? "pp" : unit.trim(),
          detail,
          context.sourceUrl,
        ]),
      ];
      return (
        csv
          .map((row) => row.map((v) => '"' + String(v ?? "").replaceAll('"', '""') + '"').join(","))
          .join("\r\n") + "\r\n"
      );
    }
    const prior = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    d.showModal();
    update(idx, ref);
    const observer = new ResizeObserver(draw);
    observer.observe(plot);
    select.onchange = () => {
      const next = Number(select.value);
      const changed = cur.context?.sourceUrl !== spec.views[next].context?.sourceUrl;
      update(next, changed ? 0 : ref);
    };
    pick.onchange = () => update(idx, Number(pick.value));
    el("reset").onclick = () => {
      update(0, 0);
      note.textContent = "Original comparison restored.";
    };
    el("close").onclick = () => d.close();
    d.onclose = () => {
      observer.disconnect();
      d.remove();
      document.body.style.overflow = prior;
      const u = new URL(location.href);
      u.searchParams.delete(route);
      history.replaceState(history.state, "", u);
      if (origin?.isConnected) origin.focus({ preventScroll: true });
    };
    el("share").onclick = async () => {
      const link = viewUrl(idx, ref).href;
      try {
        await navigator.clipboard.writeText(link);
        note.textContent = "Comparison link copied. Includes only this slice and reference.";
      } catch {
        note.textContent = "Copy this link · " + link;
      }
    };
    el("csv").onclick = () => {
      download("comparison.csv", "text/csv;charset=utf-8", exportRows());
      note.textContent = "Saved the comparison and its source.";
    };
    el("image").onclick = () => {
      download(
        "comparison.svg",
        "image/svg+xml;charset=utf-8",
        chart(rows, ref, 1160, true, cur.name, cur.rangeName, cur.endpoints),
      );
      note.textContent = "Saved the chart with labels and source.";
    };
  }

  return mount;
}
const studyGuide = {
  label: "Compare evidence",
  groups: [
    ["Original declarations", 0, 6],
    ["Recorded review times", 6, 9],
    ["Unresolved declarations", 9, 11],
    ["Later agency releases", 11, 14],
    ["Education matches", 14, 18],
  ],
  actions: [
    [0, 0, "Original result"], [6, 0, "Timed reviews"], [9, 0, "Missing labels"],
    [11, 0, "Agency revisions"], [12, 0, "Fixed queues"], [13, 0, "Vary ties"],
    [14, 0, "Repeated titles"], [15, 0, "Match rules"],
  ],
};
function start() {
  const host = document.querySelector("#follow-up");
  if (!host || host.childElementCount) return;
  const latest = { ...nextTest, accent: spec.accent };
  host.style.setProperty("--rp", spec.accent);
  host.style.setProperty("--rp-bg", spec.tint);
  const group = document.createElement("div");
  group.className = "checks";
  group.setAttribute("role", "region");
  group.setAttribute("aria-label", "Explore the evidence");
  const tagline = document.createElement("span");
  tagline.className = "rp-tag";
  tagline.textContent = latest.tag;
  const claim = document.createElement("span");
  claim.className = "rp-topic";
  claim.textContent = latest.teaser;
  group.append(tagline, claim);
  const actions = document.createElement("div");
  actions.className = "check-actions";
  group.append(actions);
  host.append(group);
  function link(key, route, description, config) {
    const open = explorer(description, config, route);
    const button = document.createElement("button");
    button.type = "button";
    button.dataset[key] = "open";
    button.setAttribute("aria-haspopup", "dialog");
    button.textContent = description.action;
    button.title = description.title;
    button.onclick = () => open(button);
    actions.append(button);
    return () => {
      const m = new URL(location.href).searchParams.get(route)?.match(/^(\d{1,3})\.(\d{1,3})$/);
      if (!m || !description.views[Number(m[1])]?.rows[Number(m[2])]) return false;
      open(button, Number(m[1]), Number(m[2]));
      return true;
    };
  }
  const current = link("new", "test", latest, studyGuide);
  const earlier = link("rp", "replica", spec, guide);
  function enter() {
    if (new URL(location.href).searchParams.has("study")) return;
    if (!current()) earlier();
  }
  if (document.readyState === "complete") enter();
  else window.addEventListener("load", enter, { once: true });
}
start();
