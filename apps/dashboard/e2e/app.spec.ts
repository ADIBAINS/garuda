import { expect, test } from "@playwright/test";

test("renders the mission-focused monitoring shell", async ({ page }) => {
  await page.goto("/#overview");

  await expect(page.getByRole("status")).toContainText("SIMULATED DATA");
  await expect(page.getByText("ACTIVE MISSION", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Live overview" })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toContainText("Insights");

  await page.getByRole("link", { name: "Mission control", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Mission control" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start synthetic mission" })).toBeVisible();
  await page.getByRole("link", { name: "Insights", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Insights" })).toBeVisible();
  await page.getByRole("link", { name: "Replay and reports", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Replay and reports" })).toBeVisible();
  await page.getByRole("link", { name: "Engine", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Engine" })).toBeVisible();
  await page.getByRole("link", { name: "System status" }).click();
  await expect(page.getByRole("heading", { name: "System" })).toBeVisible();
});

test("keeps the mission controls usable on a narrow viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#mission");
  await expect(page.getByRole("heading", { name: "Mission control" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start mission", exact: true })).toBeVisible();
  const width = await page.evaluate(() => ({ documentWidth: document.documentElement.scrollWidth, viewportWidth: window.innerWidth }));
  expect(width.documentWidth).toBeLessThanOrEqual(width.viewportWidth);
});
