import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { setTimeout as delay } from "node:timers/promises";
const study = JSON.parse(readFileSync(new URL("./results.json", import.meta.url), "utf8"));

export default async function verifyExtension(page) {
  const open = page.locator('[data-new="open"]'),
    d = page.locator("#replica");
  // Chrome throttles bursts of more than ten downloads per second. Leave room for
  // the downloads from the two checks that run just before this one on the page.
  let lastClick = Date.now();
  async function save(action) {
    await delay(Math.max(0, lastClick + 185 - Date.now()));
    const [file] = await Promise.all([
      page.waitForEvent("download"),
      d.locator('[data-rp="' + action + '"]').click(),
    ]);
    lastClick = Date.now();
    return file;
  }
  await open.focus();
  await page.keyboard.press("Enter");
  await d.waitFor({ state: "visible" });
  assert.equal(await d.locator("h2").innerText(), study.title);
  const labels = d.locator(".rp-pair strong"),
    plot = d.locator("svg");
  assert.deepEqual(
    await labels.allTextContents(),
    study.rows.map((r) => r[0]),
  );
  const text = await plot.getAttribute("aria-label");
  for (const row of study.rows) {
    const display =
      row[1]
        .toLocaleString("en-US", {
          minimumFractionDigits: study.digits,
          maximumFractionDigits: study.digits,
        })
        .replace(/^-/, "−") + study.unit;
    assert(text.includes(row[0] + " " + display), row[0]);
  }
  const pick = d.locator('[data-rp="ref"]');
  await pick.selectOption("1");
  assert.equal(await d.locator('[data-rp="base"]').textContent(), study.rows[1][0]);
  const menu = d.locator('[data-rp="slice"]');
  if (await menu.isVisible()) {
    await menu.selectOption("1");
    assert.equal(new URL(page.url()).searchParams.get("test"), "1.1");
  }
  assert(await d.evaluate((el) => el.scrollWidth <= el.clientWidth + 1));
  await d.locator('[data-rp="reset"]').click();
  assert.equal(await pick.inputValue(), "0");
  assert.equal(await menu.inputValue(), "0");

  const choices = await menu.locator("option").allTextContents();
  assert.equal(await menu.locator("optgroup").count(), 5);
  for (const [index, view] of [0, 6, 9, 11, 12, 13, 14, 15].entries()) {
    const link = d.locator("[data-jump]").nth(index);
    await link.focus();
    await page.keyboard.press("Enter");
    assert.equal(await link.getAttribute("aria-pressed"), "true");
    assert.equal(await menu.inputValue(), String(view));
    assert.equal(new URL(page.url()).searchParams.get("test"), view + ".0");
  }
  assert.deepEqual(choices.slice(3), ["Tied queues", "Search outcomes", "Unresolved cases", "Timed flags", "Policy weight", "Single visits", "Archive bounds", "Label errors", "Agency revisions", "Fixed queues", "All optimal queues", "Repeated titles", "Match rules · Flat", "Match rules · Compare", "Match rules · Search"]);
  for (const [i, title] of choices.entries()) {
    await menu.selectOption(String(i));
    assert((await d.locator(".rp-key").innerText()).includes(title));
    assert((await d.locator(".rp-reading").innerText()).length > 15);
    assert.equal(await pick.locator("option").count(), await labels.count());
    if (title === "Tied queues") {
      assert.match(await d.locator(".rp-key").innerText(), /all tied optima/);
      for (const action of ["csv", "image"]) {
        const file = await save(action);
        const contents = readFileSync(await file.path(), "utf8");
        assert(contents.includes("all tied optima") && !contents.includes("95%"));
        assert(contents.includes(action === "image" ? "9.09" : "18"));
        await file.delete();
      }
    }
    if (i >= 14) {
      const support = JSON.parse(readFileSync(new URL("./source_audit/support/support.json", import.meta.url), "utf8"));
      const rules = ["none", "unique_title_only", "without_repeat_office", "all_matched"];
      const clock = ["Flat", "Compare", "Search"][i - 15];
      const cells = i === 14 ? [] : rules.map(k => support.bounds[k][clock]);
      const expected = i === 14
        ? Object.values(support.strata).flatMap(v => [+(100*v.education / 55).toFixed(1), +(100*v.controls / 497).toFixed(1)])
        : cells.map(([lo, hi]) => hi - lo);
      const footer = d.locator(".rp-context + .rp-links a");
      assert.match(await footer.nth(1).getAttribute("href"), /source_audit\/support$/);
      const source = i === 14 ? "ombegov" : "madialder";
      assert((await footer.first().getAttribute("href")).includes(source));
      assert.equal(await labels.count(), expected.length);
      const graph = await plot.getAttribute("aria-label");
      if (i === 14) {
        assert.match(graph, /ED · same office 14.5%.*Panel · same office 0.0%/);
        for (const [n, key] of ["SBA", "PBGC"].entries())
          assert.equal(await d.locator(".rp-filings a").nth(n).getAttribute("href"), support.sources[key].url);
      } else {
        assert.equal(await d.locator(".rp-filings a").count(), 0);
        assert((await d.locator("#rp-caption2").innerText()).startsWith("Width change from"));
        for (const [lo,hi] of cells) assert(graph.includes("−" + -lo + " to +" + hi), graph);
      }
      const last = expected.length - 1;
      await pick.selectOption(String(last));
      assert.equal(new URL(page.url()).searchParams.get("test"), i + "." + last);
      assert.equal(await d.locator(".rp-pair b").last().innerText(), "Reference");
      for (const action of ["csv", "image"]) {
        const file = await save(action);
        const body = readFileSync(await file.path(), "utf8");
        assert(body.includes(title) && !body.includes("95%") && !body.includes("3412048"));
        if (action === "csv") {
          assert(body.includes(source));
          const rows = body.trim().split(/\r?\n/).slice(1).map(row => row.split('","'));
          assert.deepEqual(rows.map(row => +row[3]), expected);
          if (i > 14) {
            assert(body.includes("Range width"));
            assert.deepEqual(rows.map(row => [+row[4], +row[5]]), cells);
            assert.deepEqual(rows.map(row => +row[7]), expected.map(v => v - expected[last]));
          }
        } else {
          assert(body.includes("source_audit/support"));
          assert(await page.evaluate((xml) => !new DOMParser().parseFromString(xml, "image/svg+xml").querySelector("parsererror"), body));
          for (const [lo,hi] of cells) assert(body.includes("−" + -lo + " to +" + hi));
        }
        await file.delete();
      }
      await pick.selectOption("0");
    }
    if (i >= 11 && i < 14) {
      assert.equal(new URL(page.url()).searchParams.get("test"), i + ".0");
      assert.match(await d.locator(".rp-links a").first().getAttribute("href"), /dhs\.gov.*xlsx$/);
      assert.match(await d.locator(".rp-links a").nth(1).getAttribute("href"), /audit\/revisions$/);
      const revision = JSON.parse(readFileSync(new URL("./source_audit/revisions/summary.json", import.meta.url), "utf8"));
      const picks = i === 11
        ? ["literal","education","title","stable"].map(k => revision.later[k].matched)
        : Object.values(revision.clocks).flatMap(v => i === 12 ? v.score_minus_influence.later : v.all_optimal_later);
      assert.deepEqual(await d.locator(".rp-pair strong").count(), picks.length);
      for (const action of ["csv", "image"]) {
        const file = await save(action);
        const body = readFileSync(await file.path(), "utf8");
        assert(body.includes(title) && !body.includes("95%"));
        if (action === "csv") {
          assert(body.includes("www.dhs.gov"));
          const values = body.trim().split(/\r?\n/).slice(1).map(row => Number(row.split('","')[3]));
          assert.deepEqual(values, picks);
        } else {
          assert(body.includes("DHS 2025 revision"));
        }
        await file.delete();
      }
    }
    if (i >= 9 && i < 11) {
      assert.match(await d.locator("h2").innerText(), /archive settle/);
      assert.match(await d.locator(".rp-links a").first().getAttribute("href"), /madialder/);
      assert.match(await d.locator(".rp-links a").nth(1).getAttribute("href"), /audit\/archive$/);
      assert.equal(new URL(page.url()).searchParams.get("test"), i + ".0");
      const data = JSON.parse(readFileSync(new URL("./source_audit/archive/summary.json", import.meta.url), "utf8"));
      const aria = await plot.getAttribute("aria-label");
      for (const [clock, cell] of Object.entries(data.fixed_queue_sensitivity)) {
        for (const [label, k] of (i === 9 ? [["Original", "55"], ["Archive", "0"]] : [["Up to 5", "5"], ["Up to 10", "10"]])) {
          const [lo, hi] = cell.max_error_bounds[k];
          assert(aria.includes(clock + " · " + label + " " + (hi - lo)), aria);
        }
      }
      for (const action of ["csv", "image"]) {
        const file = await save(action);
        const body = readFileSync(await file.path(), "utf8");
        assert(body.includes("madialder") && body.includes(title));
        assert(!body.includes("3412048") && !body.includes("95%"));
        await file.delete();
      }
    }
    if (i >= 6 && i < 9) {
      assert.match(await d.locator("h2").innerText(), /second reader/);
      assert.match(await d.locator(".rp-links a").first().getAttribute("href"), /3412048/);
      assert.match(await d.locator(".rp-links a").nth(1).getAttribute("href"), /extension\/timed$/);
      assert.equal(new URL(page.url()).searchParams.get("test"), i+".0");
      const display = ["10.61", "56.35%", "11.08"][i-6];
      assert((await plot.getAttribute("aria-label")).includes(display));
      for (const action of ["csv", "image"]) {
        const file = await save(action);
        const body = readFileSync(await file.path(), "utf8");
        assert(body.includes("3412048") && body.includes(title));
        assert(!body.includes("agency") && !body.includes("federal"));
        await file.delete();
      }
    }
    if (title === "Search outcomes") {
      const aria = await plot.getAttribute("aria-label");
      for (const pct of ["70.22%", "9.57%", "20.21%"]) assert(aria.includes(pct));
    }
    if (title === "Unresolved cases") {
      assert.match(await plot.getAttribute("aria-label"), /Flat 74.*Compare 70.*Search 68/);
    }
    assert(await d.evaluate((el) => el.scrollWidth <= el.clientWidth + 1));
  }
  await pick.selectOption("2");
  await menu.selectOption("0");
  assert.equal(await pick.inputValue(), "0");
  assert.equal(await d.locator("h2").innerText(), study.title);
  assert.equal(await d.locator(".rp-links a").first().getAttribute("href"), study.sourceUrl);
  await page.keyboard.press("Escape");
  await d.waitFor({ state: "detached" });
  assert(!new URL(page.url()).searchParams.has("test"));
  assert(await open.evaluate((e) => e === document.activeElement));
}

// Exercise a shared comparison at the smallest viewport in the product test.
export async function verifyCompactSupport(page, base) {
  await page.goto(base + "/?test=15.2", { waitUntil: "networkidle", timeout: 40000 });
  const d = page.locator("#replica");
  await page.getByRole("dialog", { name: "How much do repeated titles matter?" }).waitFor();
  const menu = d.getByRole("combobox", { name: "Measure" });
  const reference = d.getByRole("combobox", { name: "Compare against" });
  assert.equal(await menu.inputValue(), "15");
  assert.equal(await reference.inputValue(), "2");
  assert.match(await d.getByRole("img").getAttribute("aria-label"), /Distinct offices \(47\) −13 to \+37/);
  await d.getByRole("button", { name: "Repeated titles" }).press("Enter");
  assert.equal(await menu.inputValue(), "14");
  assert.equal(await reference.inputValue(), "0");
  assert.match(await d.getByRole("img").getAttribute("aria-label"), /ED · unique title 16.4%/);
  assert(await d.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  await d.getByRole("button", { name: "Match rules" }).press("Space");
  await page.keyboard.press("Tab");
  assert(await menu.evaluate(el => el === document.activeElement));
  await page.keyboard.press("Tab");
  assert(await reference.evaluate(el => el === document.activeElement));
  assert(await d.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  assert(await d.locator("[data-jump]").evaluateAll(buttons =>
    buttons.every(b => b.getBoundingClientRect().height >= 44)));
  await page.keyboard.press("Escape");
  await d.waitFor({ state: "detached" });
  assert(await page.locator('[data-new="open"]').evaluate(el => el === document.activeElement));
  return true;
}
