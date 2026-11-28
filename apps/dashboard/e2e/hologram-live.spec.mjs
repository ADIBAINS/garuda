import { expect, test } from "@playwright/test";
import { env } from "node:process";

test("real pipeline session, replay, model outage and pyramid", async ({ page, request }) => {
  test.skip(env.GARUDA_HOLOGRAM_LIVE !== "1", "Requires a disposable running Garuda stack");
  test.setTimeout(120_000);
  const root = "/api/v1";
  const errors = [];
  const external = [];
  let disconnect;
  const applicationOrigin = new URL(test.info().project.use.baseURL).origin;
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (outgoing) => {
    if (new URL(outgoing.url()).origin !== applicationOrigin) external.push(outgoing.url());
  });
  await page.routeWebSocket("**/api/v1/stream?*", (socket) => {
    const upstream = socket.connectToServer();
    disconnect = async () => {
      await socket.close();
      await upstream.close();
    };
  });
  await page.goto("/#hologram");
  const started = await request.post(root + "/missions/control", {
    data: {
      action: "start",
      config: {
        profile: "rapid_throttle",
        seed: 42,
        duration_us: 20_000_000,
        engine_config_version: "baseline-v1",
        fault_schedule_version: "library-v1:Misfire",
      },
    },
  });
  expect(started.ok()).toBe(true);
  const result = await started.json();
  expect(result.accepted).toBe(true);
  const mission = result.status.mission_id;
  await expect(page.getByText("Rapid Throttle", { exact: true })).toBeVisible();
  await expect(page.locator(".holo-environment")).toContainText("Ambient Pressure");
  await expect
    .poll(async () => {
      const response = await request.get(`${root}/missions/${mission}/status`);
      return (await response.json()).state;
    })
    .toBe("completed");
  await disconnect();
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  expect((await request.post(root + "/analytics/model/circuit", { data: { outage: true } })).ok()).toBe(
    true,
  );
  try {
    await expect(page.getByText("RULE ONLY", { exact: true })).toBeVisible();
  } finally {
    await request.post(root + "/analytics/model/circuit", { data: { outage: false } });
  }
  const replay = await request.post(root + "/replays", { data: { mission_id: mission, speed: 1 } });
  expect(replay.ok()).toBe(true);
  await expect(page.getByText("REPLAY", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Pyramid mode" }).click();
  await expect(page.locator(".holo-reflection-label")).toHaveCount(4);
  await page.getByRole("button", { name: "Exit pyramid" }).click();
  expect(errors).toEqual([]);
  expect(external).toEqual([]);
});
