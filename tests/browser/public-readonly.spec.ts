import { verifyEvidencePackage } from "../../src/core";
import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";

const packageMetadata = JSON.parse(await readFile(new URL("../../package.json", import.meta.url), "utf8")) as { version: string };

async function expectNoMutationControls(page: Page) {
  await expect(page.locator("[data-claimtrace-mutation]")).toHaveCount(0);
  await expect(page.locator("[data-claimtrace-mutation]:enabled")).toHaveCount(0);
}

async function expectInsideViewport(page: Page, buttonName: string) {
  const button = page.getByRole("button", { name: buttonName, exact: true });
  await expect(button).toBeVisible();
  const box = await button.boundingBox();
  const viewportWidth = page.viewportSize()?.width ?? 0;
  expect(box, `${buttonName} must have a rendered bounding box`).not.toBeNull();
  expect(box!.x, `${buttonName} must start inside the viewport`).toBeGreaterThanOrEqual(0);
  expect(box!.x + box!.width, `${buttonName} must end inside the viewport`).toBeLessThanOrEqual(viewportWidth);
  return button;
}

test("public build renders no import, claim, review, or sign-off controls", async ({ page }) => {
  const pageErrors: string[] = [];
  const failedRequests: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("requestfailed", (request) => failedRequests.push(`${request.method()} ${request.url()}: ${request.failure()?.errorText ?? "unknown failure"}`));

  await page.goto("/");
  await expect(page.getByRole("heading", {level:1, name:"Which AI cases should reviewers check first?"})).toBeVisible();
  await expect(page.locator('[data-value="used"]')).toContainText("35");
  await page.getByRole("link", {name:"Audit workspace", exact:true}).click();
  await expect(page).toHaveURL(/#workspace$/);
  await expect(page.getByText("Read-only portfolio mode · controls disabled")).toBeVisible();
  await expect(page.getByTestId("build-receipt")).toContainText(`v${packageMetadata.version}`);
  await expect(page.getByTestId("build-receipt")).toContainText("commit readonl · read-only");
  await expect(page.locator(".executive-brief")).toBeVisible();
  await expect(page.locator(".status-mix-track").first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Import your project" })).toHaveCount(0);
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expectNoMutationControls(page);

  const caseCards = page.locator(".case-library article");
  await expect(caseCards).toHaveCount(10);
  await expect(caseCards.filter({ hasText: "Synthetic data" })).toHaveCount(4);
  await expect(caseCards.filter({ hasText: "External public data" })).toHaveCount(6);
  let treasuryReviewed = false;
  for (let index = 0; index < 10; index += 1) {
    const card = caseCards.nth(index);
    await card.getByRole("button", { name: /Load and audit|Rerun case/ }).click();
    await expect(card).toHaveClass(/active/);
    await expect(card.getByRole("button", { name: "Rerun case" })).toBeVisible();
    await expect(page.locator(".case-library article.active")).toHaveCount(1);
    const history = page.getByRole("region", { name: "Daily Treasury stability history" });
    if ((await card.textContent())?.includes("U.S. Treasury Yield-Curve")) {
      await expect(history).toContainText("37 of 249 published dates");
      await expect(history).toContainText("10 of 22 published dates");
      await expect(history.getByRole("row", { name: /2025-10-14 2025-10-15/ })).toBeVisible();
      await expect(history.getByRole("row", { name: /2025-11-21 Open at 2025-12-31/ })).toBeVisible();
      const downloadEvent = page.waitForEvent("download");
      await history.getByRole("link", { name: "Download daily audit (JSON)" }).click();
      const download = await downloadEvent;
      const downloaded = JSON.parse(await readFile((await download.path())!, "utf8"));
      expect(downloaded.history.peak.date).toBe("2025-12-18");
      treasuryReviewed = true;
    } else {
      await expect(history).toHaveCount(0);
    }
  }

  expect(treasuryReviewed).toBe(true);
  await page.getByRole("button", { name: /Data Versions/ }).click();
  await expect(page.locator(".diff-intelligence")).toBeVisible();
  await expect(page.getByRole("button", { name: "Import new project" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /Import current CSV/ })).toHaveCount(0);
  await expectNoMutationControls(page);

  await page.getByRole("button", { name: /Claim Rules/ }).click();
  await expect(page.locator(".claim-portfolio-summary")).toBeVisible();
  await expect(page.getByRole("button", { name: /Add testable claim/ })).toHaveCount(0);
  await expectNoMutationControls(page);

  await page.getByRole("button", { name: /Human Review/ }).click();
  await expect(page.locator(".governance-pipeline")).toBeVisible();
  await expect(page.getByText("Review and sign-off controls are disabled. The content below displays governance state and existing records only.")).toBeVisible();
  await expect(page.locator(".review-identity, .review-actions, .review-queue textarea")).toHaveCount(0);
  await expectNoMutationControls(page);

  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expectNoMutationControls(page);

  const mobileRoutes = [
    { name: "Project Audit", heading: "See whether a data refresh changes what you can say or do.", visual: ".executive-brief" },
    { name: "Data Versions", heading: "Data Versions and Changes", visual: ".diff-intelligence" },
    { name: "Claim Rules", heading: "Claims and Evidence", visual: ".claim-portfolio-summary" },
    { name: "Decision Impact", heading: "Does the change actually alter the action?", visual: ".decision-portfolio" },
    { name: "Human Review", heading: "Human Review and Locally Recorded, Unauthenticated Sign-Offs", visual: ".governance-pipeline" },
    { name: "Audit Export", heading: "Audit Report", visual: ".report-sheet" },
  ];

  for (const route of mobileRoutes) {
    const button = await expectInsideViewport(page, route.name);
    await button.click();
    await expect(button).toHaveClass(/active/);
    await expect(page.getByRole("heading", { level: 1, name: route.heading, exact: true })).toBeVisible();
    await expect(page.locator(route.visual).first()).toBeVisible();
    const horizontalFit = await page.evaluate(() => ({
      documentWidth: document.documentElement.scrollWidth,
      viewportWidth: window.innerWidth,
    }));
    expect(horizontalFit.documentWidth, `${route.name} must not overflow the ${horizontalFit.viewportWidth}px viewport`).toBeLessThanOrEqual(horizontalFit.viewportWidth);
  }

  expect(pageErrors).toEqual([]);
  expect(failedRequests).toEqual([]);
});

test("a phone can inspect Treasury history and download a verified audit", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto("/");
  await page.getByRole("link", { name: "Inspect Treasury yields" }).click();
  const history = page.getByRole("region", { name: "Daily Treasury stability history" });
  await expect(history).toContainText("37 of 249 published dates");
  await expectNoMutationControls(page);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Export AuditBundle" }).click(),
  ]);
  const bundle = JSON.parse(await readFile((await download.path())!, "utf8"));
  expect(bundle.integrity.payloadHash).toMatch(/^[a-f0-9]{64}$/);
  expect((await verifyEvidencePackage(bundle)).valid).toBe(true);
  await page.getByRole("link", { name: "Federal inventory study" }).click();
  await expect(page.locator('[data-value="used"]')).toBeVisible();
});
