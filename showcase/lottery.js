"use strict";

const get = (id) => document.getElementById(id);
const put = (id, text) => { get(id).textContent = text; };
const percent = (p) => {
  if (p <= 0) return "0%";
  if (p >= 1) return "100%";
  if (p < 0.0001) return "<0.01%";
  if (p > 0.9999) return ">99.99%";
  return (100 * p).toFixed(2) + "%";
};
const signed = (n) => (n > 0 ? "+" : "") + n;
const cases = (n) => n === 1 ? "1 case" : n + " cases";

function show(data) {
  const sample = get("sample").value;
  const study = data.plans[get("plan").value];
  const order = get("order").value;
  const row = study.blocks[sample] || study[sample];
  const d = row[order];
  const [a, b] = row.fixed;
  const subject = sample === "total" ? "Across four shifts" : "In one shift";
  put("headline", a === b ? "The fixed order gives a tie." :
    "The fixed order favors " + (a > b ? "Score" : "Influence") + " by " + cases(Math.abs(a - b)) + ".");
  const unit = a === 1 ? " declaration" : " declarations";
  put("mix", subject + ", Score finds " + a + " high-impact" + unit + " in " + row.checked[0] +
    " checks. Influence finds " + b + " in " + row.checked[1] + " checks. The bar shows who leads when we shuffle ties.");
  for (const k of ["win", "tie", "loss"]) {
    get(k).style.width = (100 * d[k]) + "%";
    put("p" + k, percent(d[k]));
  }
  const main = sample === "0" ? "Influence leads more often here, even though Score leads across the four groups combined. " : "";
  put("takeaway", main + "The average gap is " + signed(d.mean.toFixed(2)) +
    " cases. The two ordering rules give the same average, but the chance of a lead can change.");
  const body = document.querySelector("tbody");
  body.replaceChildren();
  d.mass.forEach((p, i) => {
    const tr = body.insertRow();
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = signed(d.low + i);
    tr.append(th);
    tr.insertCell().textContent = p > 0.99999 ? percent(p) : (100 * p).toPrecision(6) + "%";
  });
  const input = get("gap");
  // Keep a usable reference point even for a group where the largest lead is one.
  input.max = Math.max(5, d.low + d.mass.length - 1);
  const threshold = () => {
    const k = Number(input.value);
    const p = d.mass.reduce((sum, v, i) => sum + (d.low + i >= k ? v : 0), 0);
    put("distance", cases(k));
    input.setAttribute("aria-valuetext", cases(k));
    const chance = k <= d.low ? 1 : Math.min(p, 1 - Number.EPSILON);
    put("tail", "Score leads by at least " + cases(k) + " in " + percent(chance) + " of random orders.");
  };
  input.oninput = threshold;
  threshold();
  const latest = study.later;
  const range = latest[order].mean;
  put("panel", "Across all 512 ways to fill the nine missing outcomes, Score leads by " +
    latest.fixed_gap.join(" to ") + " cases under the fixed order. With random ties, its average lead ranges from " +
    range[0].toFixed(2) + " to " + range[1].toFixed(2) + " cases.");
  get("view").hidden = sample === "earlier";
}

async function start() {
  try {
    const response = await fetch("lottery.json");
    if (!response.ok) throw new Error("Data unavailable");
    const data = await response.json();
    const form = document.querySelector("form");
    form.onchange = (event) => {
      if (event.target !== get("gap")) show(data);
    };
    get("view").onclick = () => {
      get("sample").value = "earlier";
      show(data);
      get("sample").focus();
    };
    show(data);
  } catch {
    put("headline", "The comparison could not load.");
    put("mix", "Refresh this page or open Methods and checks for the full report.");
    document.querySelectorAll("form, .notes, .stripes, .outcomes").forEach((node) => node.remove());
  }
}
start();
