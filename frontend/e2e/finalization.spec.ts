import AxeBuilder from "@axe-core/playwright";
import {
  test,
  expect,
  type APIRequestContext,
  type Page,
} from "@playwright/test";
import { Buffer } from "node:buffer";

const fixture = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAFAAAAA8CAIAAAB+RarbAAAAeklEQVR4nOXOQQEAIBCAMKSEWUxh/za2OB8swdY+lxKJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRiJkRh/B6Y9i+oBF2Eddq0AAAAASUVORK5CYII=",
  "base64",
);

async function ready(page: Page) {
  await page.goto("/");
  await expect(page.locator(".provider-card").first()).toBeVisible();
}

async function accessible(page: Page) {
  const scan = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(scan.violations).toEqual([]);
}

async function completed(request: APIRequestContext, filename: string) {
  const created = await request.post("/api/v1/analyses", {
    multipart: {
      file: { name: filename, mimeType: "image/png", buffer: fixture },
      options: JSON.stringify({ mode: "local", detectors: ["diagnostics"] }),
    },
  });
  expect(created.status()).toBe(202);
  const job = await created.json();
  await expect
    .poll(async () => {
      const response = await request.get(`/api/v1/analyses/${job.id}`);
      return (await response.json()).status;
    })
    .toBe("completed");
  return (await request.get(`/api/v1/analyses/${job.id}`)).json();
}

test("keyboard navigation, invalid preferences and accessible main pages", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.addInitScript(() =>
    localStorage.setItem(
      "forensight-preferences",
      JSON.stringify({ detectors: null, mode: "obsolete", max_frames: "bad" }),
    ),
  );
  await ready(page);
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to main content" }),
  ).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  await accessible(page);
  for (const name of ["New analysis", "Analysis history", "Settings"]) {
    await page
      .getByRole("navigation")
      .getByRole("button", { name: new RegExp(`^${name}`) })
      .click();
    await expect(page.getByRole("main")).toBeFocused();
    await accessible(page);
  }
  await expect(
    page.getByRole("spinbutton", { name: "Maximum sampled frames" }),
  ).toHaveValue("12");
  await page.setViewportSize({ width: 390, height: 844 });
  await ready(page);
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  const toggle = page.getByRole("button", { name: "Toggle navigation" });
  await expect(toggle).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(toggle).toBeFocused();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await toggle.click();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Settings", exact: true })
    .click();
  await expect(page.getByRole("main")).toBeFocused();
  await accessible(page);
  expect(errors).toEqual([]);
});

test("unavailable saved provider cannot block or enter a local job", async ({
  page,
  request,
}) => {
  await page.addInitScript(() =>
    localStorage.setItem(
      "forensight-preferences",
      JSON.stringify({
        mode: "hybrid",
        detectors: ["diagnostics", "resemble"],
      }),
    ),
  );
  // A capability fixture reproduces keys/policy changing after preferences were saved.
  await page.route("**/api/v1/capabilities", async (route) => {
    const response = await route.fetch();
    const caps = await response.json();
    caps.providers.find(
      (p: { provider_id: string }) => p.provider_id === "resemble",
    ).capability_status = "unavailable";
    caps.settings.external_enabled = false;
    await route.fulfill({ json: caps });
  });
  await ready(page);
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "New analysis", exact: true })
    .click();
  await page.getByLabel("Choose media file").setInputFiles({
    name: "available-check.png",
    mimeType: "image/png",
    buffer: fixture,
  });
  const resemble = page
    .locator("label.detector-option")
    .filter({ hasText: "Resemble" })
    .locator("input");
  await expect(resemble).toBeDisabled();
  await expect(resemble).not.toBeChecked();
  const create = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/v1/analyses") &&
      response.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Analyze media", exact: true })
    .click();
  const response = await create;
  expect(response.status()).toBe(202);
  const job = await response.json();
  try {
    await expect(page.getByRole("link", { name: "JSON report" })).toBeVisible();
    const result = await (
      await request.get(`/api/v1/analyses/${job.id}`)
    ).json();
    expect(result.options.detectors).toEqual(["diagnostics"]);
    expect(
      result.report.evidence.map((e: { provider_id: string }) => e.provider_id),
    ).toEqual(["diagnostics"]);
    await accessible(page);
  } finally {
    await request.delete(`/api/v1/analyses/${job.id}`);
  }
});

test("file and provider changes require fresh external and watermark consent", async ({
  page,
  request,
}) => {
  await page.addInitScript(() =>
    localStorage.setItem(
      "forensight-preferences",
      JSON.stringify({
        mode: "hybrid",
        detectors: ["diagnostics", "resemble"],
      }),
    ),
  );
  // UI-only capabilities fixture; the actual server remains external-disabled.
  await page.route("**/api/v1/capabilities", async (route) => {
    const caps = await (await route.fetch()).json();
    caps.providers.find(
      (p: { provider_id: string }) => p.provider_id === "resemble",
    ).capability_status = "available";
    caps.settings.external_enabled = true;
    caps.settings.watermark_enabled = true;
    await route.fulfill({ json: caps });
  });
  await ready(page);
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "New analysis", exact: true })
    .click();
  const consent = page.getByRole("checkbox", { name: /I consent to sharing/ });
  const watermark = page.getByRole("checkbox", {
    name: /Enable additional Resemble watermark/,
  });
  await page.getByLabel("Choose media file").setInputFiles({
    name: "consent-first.png",
    mimeType: "image/png",
    buffer: fixture,
  });
  await consent.check();
  await watermark.check();
  await page.getByLabel("Choose media file").setInputFiles({
    name: "consent-second.png",
    mimeType: "image/png",
    buffer: fixture,
  });
  await expect(consent).not.toBeChecked();
  await expect(watermark).not.toBeChecked();
  await expect(
    page.getByRole("button", { name: "Analyze media", exact: true }),
  ).toBeDisabled();
  await consent.check();
  await watermark.check();
  await page
    .locator("label.detector-option")
    .filter({ hasText: "Resemble" })
    .locator("input")
    .uncheck();
  await expect(consent).not.toBeChecked();
  const created = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/v1/analyses") &&
      response.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Analyze media", exact: true })
    .click();
  const response = await created;
  expect(response.status()).toBe(202);
  const job = await response.json();
  try {
    await expect(page.getByRole("link", { name: "JSON report" })).toBeVisible();
    const actual = await (
      await request.get(`/api/v1/analyses/${job.id}`)
    ).json();
    expect(actual.options.detectors).toEqual(["diagnostics"]);
    expect(actual.options.external_consent).toBe(false);
    expect(actual.options.watermark_consent).toBe(false);
  } finally {
    await request.delete(`/api/v1/analyses/${job.id}`);
  }
});

test("storage failure explains that preferences are session-only", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Storage.prototype.setItem = () => {
      throw new DOMException("Storage unavailable", "QuotaExceededError");
    };
  });
  await ready(page);
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Settings", exact: true })
    .click();
  await page
    .getByRole("spinbutton", { name: "Video sampling interval in seconds" })
    .fill("10");
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByRole("alert")).toContainText("this session only");
  await expect(
    page.getByRole("button", { name: "Save preferences", exact: true }),
  ).toBeVisible();
});

test("a delayed poll cannot replace a newly opened real analysis", async ({
  page,
  request,
}) => {
  const older = await completed(request, "poll-older.png");
  const newer = await completed(request, "poll-newer.png");
  let release = () => {};
  let started = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const polling = new Promise<void>((resolve) => {
    started = resolve;
  });
  let reads = 0;
  await page.route(`**/api/v1/analyses/${older.id}`, async (route) => {
    reads += 1;
    if (reads === 1) {
      await route.fulfill({
        json: { ...older, status: "running", report: null, progress: 40 },
      });
    } else {
      started();
      await gate;
      await route.fulfill({ json: older });
    }
  });
  try {
    await ready(page);
    await page
      .getByRole("navigation")
      .getByRole("button", { name: /^Analysis history/ })
      .click();
    await page
      .getByRole("button", { name: /poll-older.png/ })
      .first()
      .click();
    await polling;
    await page
      .getByRole("navigation")
      .getByRole("button", { name: /^Analysis history/ })
      .click();
    await page
      .getByRole("button", { name: /poll-newer.png/ })
      .first()
      .click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      "poll-newer.png",
    );
    const oldResponse = page.waitForResponse((response) =>
      response.url().endsWith(`/analyses/${older.id}`),
    );
    release();
    await oldResponse;
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      "poll-newer.png",
    );
  } finally {
    release();
    await request.delete(`/api/v1/analyses/${older.id}`);
    await request.delete(`/api/v1/analyses/${newer.id}`);
  }
});

test("deleting the final page item returns to a populated history page", async ({
  page,
  request,
}) => {
  const first = await completed(request, "page-first.png");
  const last = await completed(request, "page-last.png");
  let deleted = false;
  // Only pagination totals are fixtures; analysis opening/deletion use actual jobs.
  await page.route("**/api/v1/analyses?limit=20&offset=*", async (route) => {
    const offset = Number(
      new URL(route.request().url()).searchParams.get("offset"),
    );
    await route.fulfill({
      json: {
        items: offset ? (deleted ? [] : [last]) : [first],
        total: deleted ? 20 : 21,
        offset,
        limit: 20,
      },
    });
  });
  try {
    await ready(page);
    await page
      .getByRole("navigation")
      .getByRole("button", { name: /^Analysis history/ })
      .click();
    await page.getByRole("button", { name: "Next", exact: true }).click();
    await expect(
      page.getByRole("button", { name: /page-last.png/ }).first(),
    ).toBeVisible();
    page.once("dialog", (dialog) => dialog.accept());
    deleted = true;
    await page
      .getByRole("button", { name: "Delete page-last.png", exact: true })
      .click();
    await expect(
      page.getByRole("button", { name: /page-first.png/ }).first(),
    ).toBeVisible();
    await expect(
      page.getByRole("button", { name: "Previous", exact: true }),
    ).toBeDisabled();
    expect((await request.get(`/api/v1/analyses/${last.id}`)).status()).toBe(
      404,
    );
  } finally {
    await request.delete(`/api/v1/analyses/${first.id}`);
    await request.delete(`/api/v1/analyses/${last.id}`);
  }
});
