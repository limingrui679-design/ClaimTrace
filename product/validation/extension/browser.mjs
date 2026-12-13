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
  assert(choices.length >= 2);
  for (const [i, title] of choices.entries()) {
    await menu.selectOption(String(i));
    assert((await d.locator(".rp-key").innerText()).includes(title));
    assert((await d.locator(".rp-reading").innerText()).length > 15);
    assert.equal(await pick.locator("option").count(), await labels.count());
    assert(await d.evaluate((el) => el.scrollWidth <= el.clientWidth + 1));
  }
  await page.keyboard.press("Escape");
  await d.waitFor({ state: "detached" });
  assert(!new URL(page.url()).searchParams.has("test"));
  assert(await open.evaluate((e) => e === document.activeElement));
}
