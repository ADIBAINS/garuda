import { expect, test } from "@playwright/test";

test("hologram loads offline, renders a fallback or canvas, and enters pyramid mode", async ({
  page,
}) => {
  const errors: string[] = [];
  const external: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (!["127.0.0.1", "localhost", ""].includes(url.hostname)) external.push(url.href);
  });
  await page.route("**/api/v1/**", (route) => route.fulfill({ json: { items: [] } }));
  await page.routeWebSocket("**/api/v1/stream?*", () => {});
  await page.goto("/#hologram");
  await expect(page.getByRole("heading", { name: "Engine hologram" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Channel diagnostics" })).toBeAttached();
  await page.getByRole("button", { name: "Pyramid mode" }).click();
  await expect(page.getByText("SIMULATED DATA", { exact: true })).toHaveCount(5);
  await page.getByRole("button", { name: "Exit pyramid" }).click();
  await expect(page.getByRole("heading", { name: "Engine hologram" })).toBeVisible();
  expect(errors).toEqual([]);
  expect(external).toEqual([]);
});

test("shared stream updates the scene, resynchronizes, and exposes rule-only and replay status", async ({
  page,
}) => {
  const mission = "10000000-0000-4000-8000-000000000000";
  let ruleOnly = false;
  let replay = false;
  let connections = 0;
  let disconnect: (() => Promise<void>) | undefined;
  const metadata = {
    config_version: "baseline-v1",
    ingest_timestamp: "2026-01-01T00:00:00Z",
    schema_version: "1.0.0",
    sequence: 42,
    source: "simulator",
    source_timestamp: "2026-01-01T00:00:00Z",
    synthetic: true,
  };
  const twin = {
    channels: [
      {
        channel: "rpm",
        unit: "rpm",
        measured: 1834,
        expected: 1800,
        confidence: 1,
        freshness_us: 0,
        is_estimated: false,
        quality: "good",
      },
    ],
    confidence: { available_channels: 1, total_channels: 33, overall: 0.5 },
    metadata,
    mission_id: mission,
    mission_time_us: 2_000_000,
    subsystems: [],
  };
  const progress = {
    replay_id: "replay-one",
    mission_id: mission,
    state: "paused",
    speed: 10,
    mission_time_us: 1_000_000,
    frames_replayed: 200,
    total_time_us: 2_000_000,
  };

  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname.replace("/api/v1", "");
    const replies: Record<string, unknown> = {
      "/missions": {
        items: [{ mission_id: mission, config: { profile: "endurance", duration_us: 5_000_000 } }],
      },
      [`/missions/${mission}/status`]: { state: "running" },
      "/twin/current": { items: [twin] },
      "/analytics/model": { rule_only: ruleOnly },
      "/replays": { items: replay ? [progress] : [] },
      "/replays/replay-one": progress,
    };
    await route.fulfill({ json: replies[path] ?? { items: [] } });
  });
  await page.routeWebSocket("**/api/v1/stream?*", (socket) => {
    connections += 1;
    disconnect = () => socket.close();
    socket.send(
      JSON.stringify(
        connections === 1
          ? { stream_sequence: 1, mission_id: mission, payload: { type: "twin", data: twin } }
          : { stream_sequence: 2, payload: { type: "resync_required", oldest_available_sequence: 2 } },
      ),
    );
  });
  await page.goto("/#hologram");
  await expect(page.locator(".holo-environment").getByText("1834", { exact: true })).toBeVisible();
  await expect.poll(() => connections).toBe(1);
  await disconnect?.();
  await expect.poll(() => connections).toBeGreaterThan(1);
  await expect(page.locator(".holo-environment").getByText("1834", { exact: true })).toBeVisible();
  ruleOnly = true;
  await expect(page.getByText("RULE ONLY", { exact: true })).toBeVisible();
  replay = true;
  await expect(page.getByText("REPLAY", { exact: true })).toBeVisible();
  await expect(page.getByText(/API does not expose replay twin/)).toBeVisible();
});
