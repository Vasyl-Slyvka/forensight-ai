// Genuine localhost captures only: no mocked responses or edited findings.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(
  new URL("../frontend/package.json", import.meta.url),
);
const { chromium } = require("@playwright/test");
const root = new URL("../", import.meta.url);
const output = new URL("./screenshots/", import.meta.url);
const demo = new URL("./demo/", import.meta.url);
const base = "http://127.0.0.1:5173";
const record = process.argv.includes("--video");
const sample = await readFile(new URL("examples/generated/sample.png", root));
await mkdir(output, { recursive: true });
await mkdir(demo, { recursive: true });
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  locale: "en-US",
  viewport: { width: 1280, height: 960 },
  ...(record
    ? {
        recordVideo: {
          dir: fileURLToPath(new URL(".browser-qa/portfolio-recording/", root)),
          size: { width: 1280, height: 960 },
        },
      }
    : {}),
});
const page = await context.newPage();
const video = page.video();
const errors = [];
page.on("pageerror", (error) => errors.push(error.message));
const pause = (ms) => page.waitForTimeout(record ? ms : 150);
const capture = async (name, target = page) => {
  await target.screenshot({
    path: fileURLToPath(new URL(name, output)),
    animations: "disabled",
    fullPage: name === "02-upload.png",
  });
  console.log(`Captured ${name}`);
};
let jobId;
let report;
let mobile;
let finished = false;
try {
  const initial = await context.request.get(`${base}/api/v1/analyses`);
  assert(initial.ok());
  assert.equal(
    (await initial.json()).total,
    0,
    "Use an empty demonstration workspace; existing user analyses are never deleted or captured.",
  );
  await page.goto(base);
  await page.locator(".provider-card").first().waitFor();
  await pause(6000);
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "New analysis", exact: true })
    .click();
  await page.getByLabel("Choose media file").setInputFiles({
    name: "forensight-demo.png",
    mimeType: "image/png",
    buffer: sample,
  });
  const caps = await (
    await context.request.get(`${base}/api/v1/capabilities`)
  ).json();
  const hasModel = caps.providers.some(
    (p) => p.provider_id === "local_ml" && p.capability_status === "available",
  );
  if (hasModel)
    await page
      .locator("label.detector-option")
      .filter({ hasText: "Local ViT research classifier" })
      .locator("input")
      .check();
  await pause(6000);
  await page.evaluate(() => window.scrollTo(0, 0));
  await capture("02-upload.png");
  const created = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/v1/analyses") &&
      response.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Analyze media", exact: true })
    .click();
  const response = await created;
  assert.equal(response.status(), 202);
  jobId = (await response.json()).id;
  await page
    .getByRole("link", { name: "JSON report" })
    .waitFor({ timeout: 90_000 });
  const stored = await context.request.get(`${base}/api/v1/analyses/${jobId}`);
  const job = await stored.json();
  report = job.report;
  assert.equal(job.status, "completed");
  assert.equal(
    report.media.sha256,
    createHash("sha256").update(sample).digest("hex"),
  );
  assert(report.evidence.every((e) => e.status === "completed"));
  assert(report.evidence.some((e) => e.provider_id === "c2pa"));
  if (hasModel)
    assert(report.evidence.some((e) => e.provider_id === "local_ml"));
  await pause(8000);
  await capture("03-results.png");
  await page.getByRole("button", { name: /Evidence explorer/ }).click();
  const details = hasModel
    ? page.locator("details.evidence-item").filter({ hasText: "vit_ai_image" })
    : page.locator("details.evidence-item").first();
  await details.locator("summary").click();
  await details.scrollIntoViewIfNeeded();
  await pause(8000);
  await capture("04-evidence.png");
  const downloadEvent = page.waitForEvent("download");
  await page.getByRole("link", { name: "JSON report" }).click();
  await (
    await downloadEvent
  ).saveAs(fileURLToPath(new URL("forensight-demo-report.json", demo)));
  const html = await context.request.get(
    `${base}/api/v1/analyses/${jobId}/report?format=html`,
  );
  assert(html.ok());
  await writeFile(
    new URL("forensight-demo-report.html", demo),
    await html.body(),
  );
  await pause(3000);
  await page.goto(`${base}/api/v1/analyses/${jobId}/report?format=html`);
  await page
    .getByRole("heading", { name: "ForenSight / Evidence report" })
    .waitFor();
  await pause(6000);
  await capture("05-report.png");
  await page.goto(base);
  await page.locator(".recent-item").first().waitFor();
  await pause(6000);
  await capture("01-dashboard.png");
  await page
    .getByRole("navigation")
    .getByRole("button", { name: /^Analysis history/ })
    .click();
  await pause(3000);
  await page
    .getByRole("button", { name: /forensight-demo.png/ })
    .first()
    .click();
  await page.getByRole("link", { name: "JSON report" }).waitFor();
  await pause(5000);
  mobile = await browser.newContext({
    locale: "en-US",
    viewport: { width: 390, height: 844 },
  });
  const phone = await mobile.newPage();
  await phone.goto(base);
  await phone.locator(".recent-item").first().waitFor();
  await phone.locator(".recent-item").first().click();
  await phone.getByRole("link", { name: "JSON report" }).waitFor();
  assert(
    await phone.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await capture("06-mobile.png", phone);
  assert.deepEqual(errors, []);
  await writeFile(
    new URL("CAPTURE.json", output),
    JSON.stringify(
      {
        captured_at_utc: new Date().toISOString(),
        source:
          "Actual localhost application; no mocked responses or edited results",
        sample: "Original procedural PNG from scripts/create_samples.py",
        sample_sha256: report.media.sha256,
        analysis_id: jobId,
        providers: report.evidence.map((e) => ({
          provider_id: e.provider_id,
          detector_version: e.detector_version,
          status: e.status,
        })),
        independent_accuracy_established: false,
        desktop_viewport: { width: 1280, height: 960 },
        mobile_viewport: { width: 390, height: 844 },
        video_recorded: record,
      },
      null,
      2,
    ) + "\n",
  );
  finished = true;
} finally {
  if (jobId) {
    const current = await context.request.get(
      `${base}/api/v1/analyses/${jobId}`,
    );
    if (
      current.ok() &&
      !["queued", "running"].includes((await current.json()).status)
    ) {
      const removed = await context.request.delete(
        `${base}/api/v1/analyses/${jobId}`,
      );
      assert(removed.ok());
    }
  }
  await mobile?.close();
  await context.close();
  if (record && video && finished)
    await video.saveAs(
      fileURLToPath(new URL("forensight-walkthrough.webm", demo)),
    );
  await browser.close();
}
console.log(
  "Genuine portfolio captures complete; only the owned demo analysis was removed.",
);
