# Garuda engine hologram

Start the API and dashboard according to the repository README. Open `http://127.0.0.1:5173/#hologram`. The view uses the same-origin API and bundled procedural geometry. There are no remote scene assets.

## Three-minute demo

1. **0:00–1:00**. Open Mission control, select High altitude or Rapid throttle, select a fault if desired, and start a mission. Return to 3D hologram. Orbit the engine and select a cylinder. Read its reported CHT and EGT and compare ambient conditions and throttle in the environment layer.
2. **1:00–2:00**. Open a detected event, inspect its ranked evidence, and acknowledge it. Select System pipeline to see actual counters and the persistence state. Open Replay and reports and start a replay. The hologram displays the replay clock and status as supplied by the API.
3. **2:00–3:00**. Open Pyramid mode, adjust size, spacing and flip, and select Fullscreen. Use a four-sided reflective acrylic pyramid on the display. A flat screen alone displays four projections and cannot produce a floating image.

The boxer-4 and cylinder placement are schematic. RPM-driven crank movement is slowed 60×. Values and fault callouts are reported data. Synthetic limit markers describe reference values.

## Runtime observations

- The current replay worker processes into an isolated runtime. The WebSocket publishes replay progress, while replay twin, health and event snapshots remain internal. During such a session the view leaves those values unavailable. An API extension would enable replay scene playback.
- Mission IDs are deterministic. The current API rejects a second start with the same configuration once a recording exists. Change the seed for another run.
- Twin and health envelopes are emitted at each analysis tick by the current pipeline. The architecture document describes a separate 200 ms dashboard publication cadence.
- The hot-weather simulator changes ambient temperature. Its CHT equation depends on load and synthetic cooling-fault level. The scene keeps ambient and cylinder heat separate.
- Startup watch events and low scores are shown as reported. Analytics lifecycle and score behavior are unchanged.

## Verification

Run `pnpm run lint`, `pnpm run typecheck`, `pnpm run test`, and `pnpm run build`. Use `uv run python scripts/validation/hologram.py --check-catalog` to compare channel ranges and synthetic limits to YAML. Run the same script without flags to regenerate the 32 180-second API fixtures with the model loaded. The fixtures normalize wall timestamps for repeatability.

Browser smoke coverage exercises the built route with recorded API payloads through the same-origin paths and a controlled WebSocket reconnect. Run the Playwright suite with the local dashboard server to repeat the browser checks. An integrated-GPU benchmark requires a hardware-rendered browser on the target laptop.

The checked-in smoke matrix covers all 32 profile and schedule combinations at seed 42 for 20 mission seconds. In those runs the four no-fault overall scores were approximately 74.3, 73.9, 74.4 and 66.2 in profile order. All four reported lubrication and sensor watch events. The view displays those values directly. The default fixture command runs the longer 180-second matrix. A separate seed-42 check of all four 180-second simulator CAN streams, excluding the first five seconds, reproduced the reference RPM, altitude, throttle and ambient ranges.

A three-second foreground Chromium sample with SwiftShader software WebGL on a 12-logical-core browser host measured about 30 fps in the normal view and 32 fps in the reduced-detail pyramid. The browser received a recorded high-altitude API response. Fixture capture was also running on the host. These figures describe this software-rendered preview.

To run the opt-in live browser test on a disposable running stack:

```bash
GARUDA_HOLOGRAM_LIVE=1 GARUDA_ACCEPTANCE_URL=http://127.0.0.1:5173 \
  pnpm --filter @garuda/dashboard exec playwright test hologram-live.spec.mjs
```
