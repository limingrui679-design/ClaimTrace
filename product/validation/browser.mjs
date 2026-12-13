import checkExtension from "./extension/browser.mjs";
import checkReplication from "./replication/browser.mjs";
import A from "node:assert/strict";
import fs from "node:fs";
const report = JSON.parse(fs.readFileSync(new URL("./evidence.json", import.meta.url), "utf8"));
export default async function studyCheck(p, details = false, extra = async () => {}) {
  const d = p.locator("#validation-study");
  const trigger = p.locator("[data-study-open=head]");
  await trigger.waitFor({ state: "visible", timeout: 25000 });
  await trigger.focus();
  await p.keyboard.press("Enter");
  await d.waitFor({ state: "visible", timeout: 14000 });
  A.equal(await d.locator("h2").innerText(), report.title);
  const all = report.views;
  A.equal(await d.locator("[data-sheet]").count(), all.length);
  const audits = [];
  for (const [idx, v] of all.entries()) {
    const btn = d.locator('[data-sheet="' + v.id + '"]');
    if (idx) await btn.click();
    A.equal(await btn.getAttribute("aria-pressed"), "true");
    A.equal(new URL(p.url()).searchParams.get("study"), v.id);
    const slider = d.locator("#trial-cut");
    A(Math.abs(Number(await slider.inputValue()) - v.goal) < 1e-6, v.id + " target");
    const expected = v.rows.filter((r) =>
      v.direction === "le" ? r[1] <= v.goal : r[1] >= v.goal,
    ).length;
    A(
      (await d.locator(".trial-assess").innerText()).startsWith(
        expected + " of " + v.rows.length + " ",
      ),
    );
    await extra(d, v, idx);
    const box = d.locator("input[type=number]");
    const direct = Number(
      (v.goal + (v.goal < +(await slider.getAttribute("max")) ? v.step : -v.step)).toFixed(6),
    );
    await box.fill(String(direct));
    await box.press("Tab");
    A.equal(await slider.inputValue(), String(direct));
    A.equal(new URL(p.url()).searchParams.get("target"), String(direct));
    await box.fill(String(Number(await slider.getAttribute("max")) + 100));
    await box.press("Tab");
    A.equal(await box.inputValue(), String(direct));
    await slider.focus();
    await slider.press("Home");
    const first = Number(await slider.inputValue());
    await slider.press("End");
    const last = Number(await slider.inputValue());
    A(last > first);
    A.equal(+new URL(p.url()).searchParams.get("target"), last);
    await d.locator("[data-set=reset]").click();
    A(Math.abs(Number(await slider.inputValue()) - v.goal) < 1e-6);
    await d.locator("summary").click();
    const vals = await d
      .locator("tbody tr")
      .evaluateAll((trs) => trs.map((row) => [row.cells[0].innerText, row.cells[1].innerText]));
    A.equal(vals.length, v.rows.length);
    for (const [i, [name, val]] of vals.entries()) {
      A.equal(name, v.rows[i][0]);
      A(
        Math.abs(Number(val.replaceAll(",", "").replace("−", "-")) - v.rows[i][1]) <=
          0.501 * Math.pow(10, -v.precision),
        v.id + " " + name + " value",
      );
    }
    A(await d.evaluate((e) => e.scrollWidth <= e.clientWidth + 1), "study overflow");
    if (details && idx === 0) {
      for (const what of ["csv", "figure"]) {
        const [download] = await Promise.all([
          p.waitForEvent("download"),
          d.locator("[data-set=" + what + "]").click(),
        ]);
        const body = fs.readFileSync(await download.path(), "utf8");
        if (what === "csv") {
          A.equal(body.trim().split("\n").length, v.rows.length + 1);
          A(body.includes(v.axis));
        } else {
          A(body.includes("<svg") && body.includes(v.rows[0][0]));
          A(
            await p.evaluate(
              (xml) =>
                !new DOMParser().parseFromString(xml, "image/svg+xml").querySelector("parsererror"),
              body,
            ),
          );
        }
        await download.delete();
      }
    }
    audits.push([v.id, vals.length, first, last]);
  }
  await p.keyboard.press("Escape");
  await d.waitFor({ state: "detached" });
  A(!new URL(p.url()).searchParams.has("study"));
  A(await trigger.evaluate((e) => e === document.activeElement), "focus did not return");
  const shelf = p.locator(".study-shelf");
  await shelf.scrollIntoViewIfNeeded();
  A(
    await shelf.locator("img").evaluate(async (e) => {
      await e.decode();
      return e.naturalWidth === 1200 && e.naturalHeight === 630;
    }),
  );
  await shelf.locator("button").click();
  await d.locator("[data-set=close]").click();
  await d.waitFor({ state: "detached" });
  await checkReplication(p);
  await checkExtension(p);
  return audits;
}

// Hold the module until activation so the test does not depend on network timing.
export async function coldStart(browser, base) {
  const p = await browser.newPage({ viewport: { width: 390, height: 850 } });
  let release;
  const gate = new Promise((done) => {
    release = done;
  });
  try {
    await p.route("**/study.js", async (route) => {
      await gate;
      if (!p.isClosed()) await route.continue();
    });
    await p.goto(base + "/", { waitUntil: "commit" });
    const trigger = p.locator("[data-study-open=head]");
    const pending = p.locator("#study-pending");
    await trigger.focus();
    await p.keyboard.press("Enter");
    await pending.waitFor({ state: "visible" });
    await p.keyboard.press("Escape");
    await pending.waitFor({ state: "hidden" });
    await trigger.click();
    await pending.waitFor({ state: "visible" });
    release();
    await p.locator("#validation-study").waitFor({ state: "visible" });
    A.equal(await pending.isVisible(), false);
    await p.keyboard.press("Escape");
    await p.locator("#validation-study").waitFor({ state: "detached" });
    A(await trigger.evaluate((e) => e === document.activeElement));
    return true;
  } finally {
    release();
    await p.close();
  }
}
