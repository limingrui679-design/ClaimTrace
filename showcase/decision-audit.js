/* The audit CSV is a generated table; fields have no embedded commas or line breaks. */
(() => {
  const panel = document.querySelector("#decision-audit");
  const settings = JSON.parse(panel.querySelector("script[type='application/json']").textContent);
  const controls = Array.from(panel.querySelectorAll("[data-audit-filter]"));
  const format = value => {
    if (value.trim() === "" || !Number.isFinite(Number(value))) return value;
    return Number(value).toLocaleString("en-US", { maximumFractionDigits: 5 });
  };
  function element(tag, text) {
    const item = document.createElement(tag);
    item.textContent = text;
    return item;
  }
  function interpretation(row) {
    return `The agency limit permits ${row.completed_slots} checks across ${row.agencies} agencies. It leaves ${row.unfilled} slots unused and a remaining width of ${format(row.capped_width)} expected cases.`;
  }
  function render(row) {
    panel.querySelector("[data-audit-interpretation]").textContent = interpretation(row);
    const chart = panel.querySelector("[data-audit-chart]");
    chart.replaceChildren();
    const values = settings.bars.map(spec => Number(row[spec.split("|")[0]]));
    const low = Math.min(0, ...values);
    const high = Math.max(0, ...values);
    const extent = high - low || 1;
    settings.bars.forEach((spec, index) => {
      const [key, label] = spec.split("|");
      const value = values[index];
      const bar = element("div", "");
      bar.className = "audit-bar";
      const readout = element("div", "");
      readout.append(element("span", label), element("strong", format(row[key])));
      const track = element("div", "");
      track.className = "audit-track";
      const fill = element("i", "");
      fill.style.left = (100 * (Math.min(value, 0) - low) / extent) + "%";
      fill.style.width = (100 * Math.abs(value) / extent) + "%";
      const zero = element("i", "");
      zero.className = "audit-zero";
      zero.style.left = (-100 * low / extent) + "%";
      track.append(fill, zero);
      bar.append(readout, track);
      chart.append(bar);
    });
    const facts = panel.querySelector("dl");
    facts.replaceChildren();
    for (const spec of settings.record) {
      const [key, label] = spec.split("|");
      const pair = element("div", "");
      pair.append(element("dt", label), element("dd", format(row[key])));
      facts.append(pair);
    }
    panel.querySelector("[data-audit-live]").textContent = row.scenario;
  }
  async function start() {
    const response = await fetch("decision-audit.csv");
    if (!response.ok) throw new Error(response.statusText);
    const [header, ...lines] = (await response.text()).trimEnd().split(/\r?\n/);
    const keys = header.split(",");
    const rows = lines.map(line => {
      const values = line.split(",");
      if (values.length !== keys.length || line.includes('"')) throw new Error("Unsupported row");
      return Object.fromEntries(keys.map((key, i) => [key, values[i]]));
    });
    const requested = settings.default.split(" / ");
    function select(level) {
      let subset = rows;
      controls.forEach((control, i) => {
        const previous = control.value || requested[i];
        if (i >= level) {
          const values = [...new Set(subset.map(row => row.scenario.split(" / ")[i]))];
          control.replaceChildren(...values.map(text => new Option(text, text)));
          if (values.includes(previous)) control.value = previous;
        }
        subset = subset.filter(row => row.scenario.split(" / ")[i] === control.value);
      });
      if (subset.length !== 1) throw new Error("Ambiguous scenario");
      render(subset[0]);
    }
    controls.forEach((control, i) => control.addEventListener("change", () => select(i + 1)));
    select(0);
  }
  start().catch(() => {
    panel.querySelector("[data-audit-live]").textContent = "Open the result table below to inspect this comparison.";
  });
})();
