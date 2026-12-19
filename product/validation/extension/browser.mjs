import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
const study = JSON.parse(readFileSync(new URL("./results.json", import.meta.url), "utf8"));

export default async function verifyExtension(page) {
  const open = page.locator('[data-new="open"]'),
    d = page.locator("#replica");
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
  assert.equal(await menu.locator("optgroup").count(), 4);
  for (const [index, view] of [0, 6, 9, 11, 12, 13].entries()) {
    const link = d.locator("[data-jump]").nth(index);
    await link.focus();
    await page.keyboard.press("Enter");
    assert.equal(await link.getAttribute("aria-pressed"), "true");
    assert.equal(await menu.inputValue(), String(view));
    assert.equal(new URL(page.url()).searchParams.get("test"), view + ".0");
  }
  assert.deepEqual(choices.slice(3), ["Tied queues", "Search outcomes", "Unresolved cases", "Timed flags", "Policy weight", "Single visits", "Archive bounds", "Label errors", "Agency revisions", "Fixed queues", "All optimal queues"]);
  for (const [i, title] of choices.entries()) {
    await menu.selectOption(String(i));
    assert((await d.locator(".rp-key").innerText()).includes(title));
    assert((await d.locator(".rp-reading").innerText()).length > 15);
    assert.equal(await pick.locator("option").count(), await labels.count());
    if (title === "Tied queues") {
      assert.match(await d.locator(".rp-key").innerText(), /all tied optima/);
      for (const action of ["csv", "image"]) {
        const waiting = page.waitForEvent("download");
        await d.locator('[data-rp="' + action + '"]').click();
        const file = await waiting;
        const contents = readFileSync(await file.path(), "utf8");
        assert(contents.includes("all tied optima") && !contents.includes("95%"));
        assert(contents.includes(action === "image" ? "9.09" : "18"));
        await file.delete();
      }
    }
    if (i >= 11) {
      assert.equal(new URL(page.url()).searchParams.get("test"), i + ".0");
      assert.match(await d.locator(".rp-links a").first().getAttribute("href"), /dhs\.gov.*xlsx$/);
      assert.match(await d.locator(".rp-links a").nth(1).getAttribute("href"), /audit\/revisions$/);
      const revision = JSON.parse(readFileSync(new URL("./source_audit/revisions/summary.json", import.meta.url), "utf8"));
      const picks = i === 11
        ? ["literal","education","title","stable"].map(k => revision.later[k].matched)
        : Object.values(revision.clocks).flatMap(v => i === 12 ? v.score_minus_influence.later : v.all_optimal_later);
      assert.deepEqual(await d.locator(".rp-pair strong").count(), picks.length);
      for (const action of ["csv", "image"]) {
        const waiting = page.waitForEvent("download");
        await d.locator('[data-rp="' + action + '"]').click();
        const file = await waiting;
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
        const waiting = page.waitForEvent("download");
        await d.locator('[data-rp="' + action + '"]').click();
        const file = await waiting;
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
        const waiting = page.waitForEvent("download");
        await d.locator('[data-rp="' + action + '"]').click();
        const file = await waiting;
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
