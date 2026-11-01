import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { Buffer } from "node:buffer";
import { readFile } from "node:fs/promises";
import process from "node:process";

const fixture = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAFAAAAA8CAIAAAB+RarbAAAAeklEQVR4nOXOQQEAIBCAMKSEWUxh/za2OB8swdY+lxKJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRh/B6Y9i+oBF2Eddq0AAAAASUVORK5CYII=",
  "base64",
);
const disclaimer =
  "Automated analysis provides supporting evidence, not definitive proof of authenticity or manipulation.";

test("real local upload, evidence, reports, history and deletion", async ({
  page,
  request,
  baseURL,
}) => {
  const errors: string[] = [];
  const external: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("request", (req) => {
    if (
      /^https?:/.test(req.url()) &&
      new URL(req.url()).origin !== new URL(baseURL!).origin
    )
      external.push(req.url());
  });
  await page.goto("/");
  await expect(page.locator(".provider-card").first()).toBeVisible();
  if (process.env.FORENSIGHT_CAPTURE_SCREENSHOTS === "1")
    await page.screenshot({
      path: "../docs/images/dashboard.png",
      fullPage: true,
    });
  await page
    .getByRole("button", { name: "New analysis", exact: true })
    .first()
    .click();
  await page.locator("input[type=file]").setInputFiles({
    name: "browser-fixture.png",
    mimeType: "image/png",
    buffer: fixture,
  });
  if (process.env.FORENSIGHT_E2E_MODEL === "1") {
    await page
      .locator("label.detector-option")
      .filter({ hasText: "Local ViT research classifier" })
      .locator("input")
      .check();
  }
  const created = page.waitForResponse(
    (res) =>
      res.url().endsWith("/api/v1/analyses") &&
      res.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Analyze media", exact: true })
    .click();
  const response = await created;
  expect(response.status()).toBe(202);
  const job = await response.json();
  try {
    await expect(page.getByRole("link", { name: "JSON report" })).toBeVisible();
    const reportResponse = await request.get(
      `/api/v1/analyses/${job.id}/report`,
    );
    expect(reportResponse.ok()).toBeTruthy();
    const report = await reportResponse.json();
    const summaryAccessibility = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    expect(summaryAccessibility.violations).toEqual([]);
    expect(report.disclaimer).toBe(disclaimer);
    expect(
      report.evidence.every(
        (e: { status: string }) => e.status === "completed",
      ),
    ).toBeTruthy();
    expect(
      report.evidence.map((e: { provider_id: string }) => e.provider_id),
    ).toEqual(expect.arrayContaining(["diagnostics", "c2pa"]));
    if (process.env.FORENSIGHT_E2E_MODEL === "1")
      expect(
        report.evidence.some(
          (e: { provider_id: string }) => e.provider_id === "local_ml",
        ),
      ).toBeTruthy();
    if (process.env.FORENSIGHT_CAPTURE_SCREENSHOTS === "1")
      await page.screenshot({
        path: "../docs/images/results.png",
        fullPage: true,
      });
    const downloadEvent = page.waitForEvent("download");
    await page.getByRole("link", { name: "JSON report" }).click();
    const download = await downloadEvent;
    const downloadPath = await download.path();
    expect(downloadPath).toBeTruthy();
    expect(JSON.parse(await readFile(downloadPath!, "utf8")).analysis_id).toBe(
      job.id,
    );
    const popupEvent = page.waitForEvent("popup");
    await page.getByRole("link", { name: /Printable report/ }).click();
    const popup = await popupEvent;
    await expect(popup.locator("body")).toContainText(disclaimer);
    await popup.close();
    await page.getByRole("button", { name: /Evidence explorer/ }).click();
    await page.locator("details.evidence-item summary").first().click();
    await expect(
      page.getByText("Execution status", { exact: true }).first(),
    ).toBeVisible();
    const evidenceAccessibility = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    expect(evidenceAccessibility.violations).toEqual([]);
    await page
      .getByRole("button", { name: "Technical record", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Original asset", exact: true }),
    ).toBeVisible();
    await page.reload();
    await expect(page.locator(".provider-card").first()).toBeVisible();
    await page.getByRole("button", { name: /^Analysis history/ }).click();
    await page
      .getByRole("button", { name: /browser-fixture.png/ })
      .first()
      .click();
    await expect(page.getByRole("link", { name: "JSON report" })).toBeVisible();
    page.once("dialog", (dialog) => dialog.accept());
    await page
      .getByRole("button", {
        name: "Delete analysis & stored media",
        exact: true,
      })
      .click();
    await expect(
      page.getByRole("heading", { level: 1, name: "Analysis history" }),
    ).toBeVisible();
    expect((await request.get(`/api/v1/analyses/${job.id}`)).status()).toBe(
      404,
    );
    expect(errors).toEqual([]);
    expect(external).toEqual([]);
  } finally {
    const current = await request.get(`/api/v1/analyses/${job.id}`);
    if (
      current.ok() &&
      !["queued", "running"].includes((await current.json()).status)
    )
      await request.delete(`/api/v1/analyses/${job.id}`);
  }
});

test("mobile navigation and saved sampling preferences", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.locator(".provider-card").first()).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  if (process.env.FORENSIGHT_CAPTURE_SCREENSHOTS === "1")
    await page.screenshot({ path: "../docs/images/mobile.png" });
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page
    .getByRole("spinbutton", { name: "Video sampling interval in seconds" })
    .fill("10");
  await page.getByRole("button", { name: "Save preferences" }).click();
  await page.reload();
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await expect(
    page.getByRole("spinbutton", {
      name: "Video sampling interval in seconds",
    }),
  ).toHaveValue("10");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
});
