(() => {
  const el = (id) => document.getElementById(id);
  const labels = {
    random: "Random sample",
    prior: "Previously high",
    edits: "Edited fields",
    combined: "Combined",
  };
  const number = (n) => n.toLocaleString("en-US");
  const count = (n, s) => number(n) + " " + s + (n === 1 ? "" : "s");
  const pct = (p) =>
    p === null
      ? "No changes"
      : p === 1
        ? "100%"
        : p === 0
          ? "0%"
          : p > 0 && p < 0.0001
            ? "<0.01%"
            : p > 0.9999 && p < 1
              ? ">99.99%"
              : (100 * p).toFixed(2) + "%";
  const value = (n) => (n > 0 && n < 0.005 ? "<0.01" : n.toFixed(2));
  function node(tag, text) {
    const x = document.createElement(tag);
    if (text !== undefined) x.textContent = text;
    return x;
  }
  function line(o, total) {
    const row = node("div"),
      track = node("div");
    row.className = "line";
    track.className = "track";
    track.setAttribute("aria-hidden", "true");
    [o.new_high, o.retired_high].forEach((n) => {
      const i = node("i");
      i.style.width = (total ? (100 * n) / total : 0) + "%";
      track.append(i);
    });
    row.append(
      node("b", labels[o.rule]),
      track,
      node("strong", value(o.expected)),
    );
    const split = node(
      "span",
      value(o.new_high) + " new · " + value(o.retired_high) + " removed",
    );
    row.append(split);
    return row;
  }
  function interval(o) {
    const tr = node("tr"),
      h = node("th", labels[o.rule]);
    h.scope = "row";
    tr.append(
      h,
      node("td", o.low === o.high ? String(o.low) : o.low + "–" + o.high),
      node("td", pct(o.p_all)),
    );
    return tr;
  }
  function explain(data, menu) {
    if (!data.changed)
      return "No linked case changed high-impact status in this comparison. All four strategies return zero. Select Homeland Security to see changes in both directions.";
    if (menu[0].reviews === data.linked)
      return "Checking every matched record recovers all changes. A smaller review share shows what each rule can miss.";
    const best = Math.max(...menu.map((o) => o.expected));
    const winners = menu
      .filter((o) => o.expected === best)
      .map((o) => labels[o.rule]);
    const [, , edits, combined] = menu;
    if (
      data.gain === 1 &&
      edits.new_high > combined.new_high &&
      winners.includes("Combined")
    ) {
      return (
        "Combined finds the most changes on average. To catch the sole new high-impact case, prioritising edits gives a " +
        pct(edits.new_high) +
        " chance, compared with " +
        pct(combined.new_high) +
        " for the combined rule."
      );
    }
    const names =
      winners.length === 4 ? "All four strategies" : winners.join(" and ");
    return (
      names +
      (winners.length === 1 ? " finds " : " find ") +
      value(best) +
      " of " +
      data.changed +
      " changes on average. " +
      (data.gain === 0
        ? "All changes here removed a high-impact designation."
        : "The two bar segments separate new designations from removals.")
    );
  }
  function render() {
    const r = window.revisionReplay.find(
      (x) =>
        x.agency === el("agency").value && x.horizon === el("horizon").value,
    );
    const choices = r.choices.filter(
      (c) => c.percent === parseInt(el("budget").value, 10),
    );
    el("scope").textContent =
      count(choices[0].reviews, "review") +
      " across " +
      number(r.linked) +
      " matched records. The files show " +
      number(r.changed) +
      " changes (" +
      number(r.gain) +
      " new, " +
      number(r.loss) +
      " removed).";
    el("bars").replaceChildren(...choices.map((o) => line(o, r.changed)));
    el("finding").textContent = explain(r, choices);
    el("bounds").replaceChildren(...choices.map(interval));
    el("identity").textContent =
      "Matching on case ID, title and office links " +
      number(r.linked) +
      " of " +
      number(r.new) +
      " incoming records. Of these, " +
      number(r.moved) +
      " had a different case at the same row in the older file." +
      (r.unpaired_position
        ? " Another " +
          number(r.unpaired_position) +
          " fell beyond its last row."
        : "");
    el("alerts").textContent =
      "Comparing the " +
      number(r.position_comparable) +
      " shared positions would raise " +
      count(r.position_alerts, "alert") +
      ", including " +
      number(r.false_alerts) +
      " false alarms, and miss " +
      count(r.missed_alerts, "change") +
      ".";
    el("silence").textContent = r.changed
      ? number(r.silent) +
        " of " +
        number(r.changed) +
        " changes occurred with no edit to any of the three descriptive fields."
      : "";
    el("period").textContent =
      (r.horizon === "endpoint"
        ? "Each agency contributes its first and last archived files."
        : "Each adjacent pair counts separately. The same case can appear in several pairs.") +
      " This view covers " +
      count(r.pairs, "file pair") +
      ". Review counts round up within each pair.";
  }
  if (!Array.isArray(window.revisionReplay)) {
    el("scope").textContent =
      "The local data file is unavailable. Download the comparisons below to view results.";
    document.querySelectorAll("select").forEach((s) => (s.disabled = true));
    return;
  }
  document
    .querySelectorAll("select")
    .forEach((s) => s.addEventListener("change", render));
  render();
})();
