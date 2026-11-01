import {
  test,
  expect,
  type Page,
  type APIRequestContext,
} from "@playwright/test";
import { readFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import process from "node:process";

let fixtures: string;
test.beforeAll(async ({ browserName }, info) => {
  const root = fileURLToPath(new URL("../../", import.meta.url));
  const python = join(
    root,
    process.platform === "win32"
      ? ".venv/Scripts/python.exe"
      : ".venv/bin/python",
  );
  fixtures = info.outputPath(browserName, "generated");
  execFileSync(
    existsSync(python) ? python : "python",
    [join(root, "scripts/create_samples.py"), "--video", "--output", fixtures],
    { timeout: 60000 },
  );
});

async function submit(page: Page, request: APIRequestContext, video = false) {
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "New analysis", exact: true })
    .click();
  await page.locator("input[type=file]").setInputFiles({
    name: video ? "sample.mp4" : "sample.png",
    mimeType: video ? "video/mp4" : "image/png",
    buffer: await readFile(join(fixtures, video ? "sample.mp4" : "sample.png")),
  });
  const responsePromise = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/v1/analyses") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Analyze media", exact: true })
    .click();
  const response = await responsePromise;
  expect(response.status()).toBe(202);
  const job = await response.json();
  try {
    expect(Number.isInteger(job.options.max_frames)).toBe(true);
    expect(job.options.max_frames).toBeGreaterThanOrEqual(1);
    const caps = await (await request.get("/api/v1/capabilities")).json();
    expect(job.options.max_frames).toBeLessThanOrEqual(
      caps.settings.max_frames,
    );
    expect(job.options.frame_interval_seconds).toBe(1.5);
    await expect
      .poll(
        async () =>
          (await (await request.get(`/api/v1/analyses/${job.id}`)).json())
            .status,
      )
      .toBe("completed");
  } finally {
    expect((await request.delete(`/api/v1/analyses/${job.id}`)).status()).toBe(
      204,
    );
  }
}

test("invalid frame edits are rejected; fractional intervals submit for image and video", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(page.locator(".provider-card").first()).toBeVisible();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Settings", exact: true })
    .click();
  const frames = page.getByRole("spinbutton", {
    name: "Maximum sampled frames",
  });
  const save = page.getByRole("button", { name: "Save preferences" });
  for (const value of ["2.5", "", "-1", "0", "9999"]) {
    await frames.fill(value);
    await save.click();
    await expect(
      page.getByRole("alert").filter({ hasText: "whole number" }),
    ).toBeVisible();
    expect(
      await page.evaluate(() => localStorage.getItem("forensight-preferences")),
    ).toBeNull();
  }
  await frames.fill("2");
  await page
    .getByRole("spinbutton", { name: "Video sampling interval in seconds" })
    .fill("1.5");
  await save.click();
  await expect(
    page.getByRole("button", { name: "Preferences saved" }),
  ).toBeVisible();
  await submit(page, request);
  await submit(page, request, true);
});

test("invalid stored frame values recover within actual server limits", async ({
  page,
  request,
}) => {
  for (const max_frames of [2.5, null, "NaN", -1, 0, 9999]) {
    await page.goto("/");
    await page.evaluate(
      (value) =>
        localStorage.setItem(
          "forensight-preferences",
          JSON.stringify({
            mode: "local",
            detectors: ["diagnostics"],
            max_frames: value,
            frame_interval_seconds: 1.5,
          }),
        ),
      max_frames,
    );
    await page.reload();
    await expect(page.locator(".provider-card").first()).toBeVisible();
    await submit(page, request);
  }
});
