import { expect, test } from "@playwright/test";
import { env } from "node:process";
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

test("paced CAN mission, fault acknowledgement, replay and report", async ({ page, request }) => {
  const evidence = env.GARUDA_ACCEPTANCE_DIR;
  test.skip(!evidence, "Requires the isolated offline Compose stack");
  if (!evidence) throw new Error("Missing evidence directory");
  test.setTimeout(120_000);
  let disconnect = async () => { throw new Error("Stream connection missing"); };
  await page.routeWebSocket("**/api/v1/stream?*", socket => {
    const server = socket.connectToServer();
    disconnect = async () => { await socket.close(); await server.close(); };
  });
  await page.goto("/#mission");
  await page.getByRole("combobox", { name: "Transport" }).selectOption("socketcan");
  await page.getByRole("spinbutton", { name: "Duration (seconds)" }).fill("40");
  await page.getByText("Misfire", { exact: true }).click();
  const started = page.waitForResponse(r => r.url().endsWith("/missions/control") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Start synthetic mission" }).press("Enter");
  const result = await (await started).json();
  expect(result.accepted).toBeTruthy();
  const mission = result.status.mission_id;
  await page.getByRole("link", { name: "Live overview" }).click();
  const progress = page.locator("[data-frame-sequence]");
  await expect(progress).toHaveAttribute("data-mission-id", mission, { timeout: 10_000 });
  const renders = await progress.evaluate(element => new Promise(resolve => {
    const samples = [];
    const observer = new MutationObserver(() => {
      const sequence = element.getAttribute("data-frame-sequence");
      if (sequence !== null) samples.push([Number(sequence), Date.now()]);
    });
    observer.observe(element, { attributes: true, attributeFilter: ["data-frame-sequence"] });
    setTimeout(() => { observer.disconnect(); resolve(samples); }, 8_000);
  }));
  const sends = new Map((await readFile(join(evidence, "transmissions", mission + ".csv"), "utf8")).trim().split("\n").map(row => {
    const [sequence, , epoch] = row.split(",");
    return [Number(sequence), Number(epoch) / 1e6];
  }));
  expect(renders.length).toBeGreaterThanOrEqual(16);
  const latency = renders.map(([sequence, observed]) => observed - (sends.get(sequence) ?? NaN)).sort((a, b) => a - b);
  expect(latency[0]).toBeGreaterThanOrEqual(-1);
  const p95 = latency[Math.ceil(latency.length * 0.95) - 1];
  const p99 = latency[Math.ceil(latency.length * 0.99) - 1];
  const maxGap = Math.max(...renders.slice(1).map(([, now], i) => now - renders[i][1]));
  expect(p95).toBeLessThanOrEqual(500);
  expect(p99).toBeLessThanOrEqual(1000);
  expect(maxGap).toBeLessThanOrEqual(1000);
  await disconnect();
  await expect(page.getByText("Disconnected", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("Live stream", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Insights" }).click();
  await expect.poll(async () => {
    const status = await (await request.get(`/api/v1/missions/${mission}/status`)).json();
    return status.state;
  }, {timeout: 55_000}).toBe("completed");
  const fault = page.locator("[data-event-id]");
  await expect(fault).toBeVisible({ timeout: 45_000 });
  const event = await fault.getAttribute("data-event-id");
  await page.getByRole("button", { name: "Acknowledge fault" }).press("Enter");
  await expect(fault.getByText("Acknowledged", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Replay and reports" }).click();
  await page.getByRole("combobox", { name: "Mission" }).selectOption(mission);
  await page.getByRole("button", { name: "10×" }).press("Enter");
  await page.getByRole("button", { name: "Start replay" }).press("Enter");
  await page.getByRole("button", { name: "Pause" }).press("Enter");
  await page.getByRole("button", { name: "Resume" }).press("Enter");
  await expect.poll(async () => {
    const replays = await (await request.get("/api/v1/replays")).json();
    return replays.items.filter(item => item.mission_id === mission).at(-1)?.state;
  }, { timeout: 20_000 }).toBe("completed");
  await page.getByRole("button", { name: "Generate HTML", exact: true }).press("Enter");
  const download = page.getByRole("link", { name: "Download HTML" });
  const path = await download.getAttribute("href");
  if (!path || !event) throw new Error("Missing report or event identity");
  const report = await (await request.get(path)).text();
  expect(report).toContain(mission);
  expect(report).toContain(`event-${event}`);
  const captured = page.waitForEvent("download");
  await download.press("Enter");
  expect(await (await captured).failure()).toBeNull();
  await writeFile(join(evidence, "browser.json"), JSON.stringify({
    mission, event, reportPath: path, p95, p99, maxGap, renderHz: renders.length / 8,
  }, null, 2));
});
