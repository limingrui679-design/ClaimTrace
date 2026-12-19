import checkStudy, { coldStart } from "./validation/browser.mjs";
import { verifyCompactSupport } from "./validation/extension/browser.mjs";
import { chromium } from "playwright";
import fs from "node:fs";
import crypto from "node:crypto";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { gunzipSync } from "node:zlib";
import { execFileSync } from "node:child_process";

process.chdir(fileURLToPath(new URL(".", import.meta.url)));
fs.mkdirSync(".artifacts", { recursive: true });
const root = fileURLToPath(new URL("../", import.meta.url));
const site = {
  slug: "claimtrace-audit",
  live: "https://claimtrace-audit.limingrui2.chatgpt.site",
  code: "https://github.com/limingrui679-design/ClaimTrace/tree/main/app",
  guide: "https://github.com/limingrui679-design/ClaimTrace/tree/main/product",
};
const base = (process.env.PRODUCT_URL || "http://127.0.0.1:4813").replace(/\/$/, "");
const live = base === site.live;
const read = (f) => JSON.parse(fs.readFileSync(root + "app/" + f + ".json", "utf8"));
const sha = (b) => crypto.createHash("sha256").update(b).digest("hex");
const result = { site: site.slug, origin: base, viewports: {}, files: {}, errors: [] };
const errors = result.errors;
const viewports = [320, 390, 768, 1024, 1440];
const render = (p) =>
  p.evaluate(
    () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r()))),
  );
const seen = async (p, w, where) => {
  const width = await p.evaluate(() =>
    Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
  );
  assert(width <= w + 1, where + " overflow " + w + " -> " + width);
};
const indexChoice = async (p, name, v) => {
  await p
    .getByRole("group", { name, exact: true })
    .getByRole("button", { name: String(v), exact: true })
    .evaluate((el) => el.click());
};

async function files(p) {
  const manifest = JSON.parse(fs.readFileSync(root + "public/studies/release.json", "utf8"));
  const names = Object.keys(manifest.assets).map((x) => x.slice("public".length));
  names.unshift("/studies/release.json");
  for (let k = 0; k < names.length; k += 4)
    await Promise.all(
      names.slice(k, k + 4).map(async (name) => {
        const r = await p.request.get(base + name, { timeout: 45000, maxRetries: 2 });
        assert.equal(r.status(), 200, name);
        const digest = sha(await r.body());
        const archive = fs.readFileSync(root + "public" + name);
        // Vite can send .csv.gz as text/csv with HTTP gzip compression. Playwright then decodes it.
        if (
          name.endsWith(".gz") &&
          r.headers()["content-encoding"] === "gzip" &&
          digest !== sha(archive)
        ) {
          assert.equal(digest, sha(gunzipSync(archive)), name);
          (result.decoded ??= []).push(name);
        } else assert.equal(digest, sha(archive), name);
        result.files[name] = digest;
        await r.dispose();
      }),
    );
}
async function claim(p, w, m) {
  const rows = read("capacity"),
    trials = read("priorities");
  for (const row of rows) {
    await indexChoice(p, "Verification budget", row.budget);
    await indexChoice(p, "Checks per agency", row.cap === row.budget ? "None" : row.cap);
    await indexChoice(p, "Exploration share", row.share + "%");
    await render(p);
    assert.deepEqual(await p.locator(".ct-status [data-value]").allTextContents(), [
      row.used + " / " + row.budget,
      String(row.budget - row.used),
      String(row.agencies),
    ]);
    assert.deepEqual(
      await p.locator(".ct-width>div b").allTextContents(),
      [row.before, row.after, row.free].map((v) => v.toFixed(5)),
    );
    assert.equal(await p.locator(".ct-organizations button").count(), row.groups.length);
    assert.equal(await p.locator(".ct-slots i.used").count(), row.used);
    const frontier = rows
      .filter((d) => d.budget === row.budget && d.share === row.share)
      .sort((a, b) => a.cap - b.cap);
    const actual = await p
      .locator("[data-ceiling]")
      .evaluateAll((rs) =>
        rs.map((r) => [
          Number(r.dataset.ceiling),
          ...Array.from(r.querySelectorAll("td"), (t) => t.textContent),
        ]),
      );
    assert.deepEqual(
      actual,
      frontier.map((d) => [d.cap, String(d.used), String(d.agencies), d.after.toFixed(5)]),
    );
    assert.equal(await p.locator(".ct-now").getAttribute("data-ceiling"), String(row.cap));
    m.ceilingRows = (m.ceilingRows || 0) + actual.length;
  }
  m.capacity = rows.length;
  await p.locator(".ct-organizations button").last().click();
  await p.locator(".ct-reset").click();
  for (const s of [50, 100, 200]) {
    await indexChoice(p, "Oversight slots", s);
    for (const q of [25, 50, 75]) {
      await indexChoice(p, "Hybrid exploration share", q + "%");
      await render(p);
      const t = trials.filter((x) => x.total === s && x.share === q);
      const contents = await p
        .locator(".ct-series [data-n]")
        .evaluateAll((bs) =>
          bs.map((b) => [
            b.dataset.n,
            ...[...b.querySelectorAll("span")].map((e) => e.textContent),
          ]),
        );
      assert.deepEqual(
        contents,
        t.map((r) => [String(r.n), r.target.toFixed(3), r.uniform.toFixed(3)]),
      );
    }
  }
  m.priority = trials.length;
  await p.locator('.ct-series [data-n="426"]').click();
  assert.match(await p.locator(".ct-verdict").textContent(), /every unknown/);
  await p.locator(".ct-launch").click();
  await p.locator(".case-library article").first().waitFor();
  assert.equal(await p.locator(".case-library article").count(), 10);
  m.cases = 10;
  assert.equal(await p.locator("[data-claimtrace-mutation]").count(), 0);
  assert.equal(await p.getByRole("button", { name: "Import your project" }).count(), 0);
  await seen(p, w, "audit");
  await p.locator(".ct-return").click();
  await p.locator('a[href="#treasury"]').click();
  const h = p.getByRole("region", { name: "Daily Treasury stability history" });
  await h.waitFor();
  assert.match(await h.textContent(), /37 of 249 published dates/);
  m.treasury = "37 of 249";
  await seen(p, w, "treasury");
  const [dl] = await Promise.all([
    p.waitForEvent("download"),
    p.getByRole("button", { name: "Export AuditBundle", exact: true }).click(),
  ]);
  const bundle = JSON.parse(fs.readFileSync(await dl.path(), "utf8"));
  assert.match(bundle.integrity.payloadHash, /^[a-f0-9]{64}$/);
  m.bundle = dl.suggestedFilename();
  const path =
    process.cwd() + "/.artifacts/" + (live ? "prod" : "local") + "-export-" + w + ".json";
  fs.writeFileSync(path, JSON.stringify(bundle));
  execFileSync(
    process.execPath,
    ["--import", "tsx", "tools/verify-audit-bundle.ts", "bundle", path],
    { cwd: root, stdio: "pipe" },
  );
  m.validated = true;
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    await Promise.all(
      viewports.map(async (w) => {
        const p = await browser.newPage({
          viewport: { width: w, height: w < 500 ? 860 : 960 },
          acceptDownloads: true,
        });
        p.setDefaultTimeout(30000);
        p.on("pageerror", (e) => errors.push([w, "exception", e.message.slice(0, 130)]));
        p.on("response", (r) => {
          if (r.url().startsWith(base) && r.status() >= 400)
            errors.push([w, r.status(), r.url().slice(0, 140)]);
        });
        try {
          const nav = await p.goto(base + "/", { waitUntil: "networkidle", timeout: 40000 });
          assert.equal(nav.status(), 200);
          await p.locator("h1:visible").first().waitFor();
          const m = (result.viewports[w] = {
            heading: await p.locator("h1:visible").first().innerText(),
          });
          await seen(p, w, "home");
          const source = p.locator('[data-repo="code"]');
          assert(await source.isVisible(), "Source link is hidden");
          for (const [id, url] of Object.entries({
            code: site.code,
            guide: site.guide,
            manifest: "/studies/release.json",
          })) {
            assert.equal(await p.locator('[data-repo="' + id + '"]').getAttribute("href"), url);
          }
          m.links = 3;
          if (w === 390 || w === 1440) {
            await p.evaluate(() => document.fonts.ready);
            await render(p);
            await p.screenshot({
              path: ".artifacts/" + (live ? "live" : "local") + "-" + w + ".png",
              animations: "disabled",
            });
          }
          if (w === 1024) await files(p);
          if (w === 320) m.linkageKeyboard = await verifyCompactSupport(p, base);
          if (w === 390 || w === 1440) {
            m.validation = await checkStudy(p, true);
            await p.evaluate(() => window.scrollTo(0, 0));
          }
          if (w === 390 || w === 1440) await claim(p, w, m);
        } catch (e) {
          errors.push([w, e.stack.slice(0, 670)]);
        } finally {
          await p.close();
        }
      }),
    );
    if (!live) result.coldStart = await coldStart(browser, base);
  } finally {
    await browser.close();
  }
  result.verified = !errors.length;
  fs.writeFileSync(
    ".artifacts/" + (live ? "live" : "local") + ".json",
    JSON.stringify(result, null, 2),
  );
  console.log(
    site.slug,
    result.verified,
    Object.keys(result.files).length,
    "hashes",
    Object.keys(result.viewports),
    JSON.stringify(errors).slice(0, 1500),
  );
  process.exitCode = errors.length ? 1 : 0;
})();
