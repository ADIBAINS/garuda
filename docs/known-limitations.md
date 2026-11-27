# Known limitations

- All telemetry, faults, limits, labels, diagnoses, probabilities, health, RUL, advisories, fixtures, reports and validation data are synthetic and simulation-calibrated. No certification, manufacturer calibration, production diagnostic accuracy, maintenance approval, or real-engine validation is claimed.
- The compact separable vector evaluation is not held-out trajectory event performance. Alert-window latency, overheat lead time and RUL MAE/coverage are unsupported and null.
- SHAP is unavailable for the calibrated classifier wrapper; only truthful rule/physics evidence is rendered.
- `vcan0` is absent on the validation host, so SocketCAN and CAN-to-browser latency are unmeasured; committed capture fallback is used.
- Port 5432 is occupied, so live TimescaleDB/Compose startup, DB throughput and native outage recovery were not run.
- Playwright browser tooling is absent. Vitest/TypeScript/build run, but refresh rate, UI freeze and accessibility browser checks are unavailable.
- The short soak samples the portable process only; container restart/OOM and long-run resource curves are unmeasured.
- HTML is canonical. PDF requires WeasyPrint/native libraries and PDF byte stability depends on that stack.
- Engine detail has typed placeholders before runtime data; mission controls are not fully API-wired. Runtime API state is process-local although migrations define deployed tables.
- Replay seek rebuild is linear from mission start. Overlapping faults and fleet behavior are outside MVP.
- Authentication, RBAC, mTLS, encryption at rest, signed telemetry, secure boot, safety case and certification are future work.
