# Requirements traceability — authoritative SIH26054 plan

**Claim boundary:** every item below concerns a deterministic **synthetic, simulation-calibrated prototype**. Nothing is flight-certification evidence, manufacturer calibration, production diagnostic accuracy, maintenance approval, or validation against a real engine.

Source: `../docs/sih26054-aero-engine-digital-twin.md` (sections 1–12). Status vocabulary: **Implemented** means portable source/test evidence exists; **Partial** identifies a real gap; **Host-unavailable** means the criterion was not measured on this host. Requirements are grouped only where the source expresses one indivisible behavior; no acceptance or final deliverable is silently omitted.

Enumerated requirement count: **70**.

| ID | Authoritative requirement / acceptance / deliverable | Exact module | Scenario | Exact test / validation evidence | Dashboard / report evidence | Status |
|---|---|---|---|---|---|---|
| RQ-001 | Deterministic offline single-laptop synthetic demonstrator | `garuda_simulator`, `infra/compose.yaml` | all | determinism tests; `validation/manifest.json` | persistent banner/report disclaimer | Implemented portable; full Compose startup not run |
| RQ-002 | No certification, production accuracy, manufacturer, or real-engine claim | contracts/docs/report template/dashboard | all | documentation/release tests | banner and every report | Implemented |
| RQ-003 | RPM and throttle over CAN | CAN catalog/codec/simulator | healthy | `test_catalog_schedule_and_all_channels_round_trip` | Operations/Engine | Implemented |
| RQ-004 | Four-cylinder CHT and EGT over CAN | `prototype-v1.yaml` thermal group | cooling/drift | catalog round-trip | Engine detail | Implemented |
| RQ-005 | Oil pressure/temperature and fuel flow over CAN | oil/fuel group | lubrication | catalog round-trip | Engine detail | Implemented |
| RQ-006 | Vibration RMS and spectral features over CAN | vibration group | vibration/misfire | catalog round-trip | Engine/Diagnostics | Implemented |
| RQ-007 | Battery and alternator current/voltage over CAN | electrical group | healthy | catalog round-trip | Engine/System | Implemented |
| RQ-008 | Per-cylinder injection timing/pulse width over CAN | injection group | injector | catalog round-trip | Engine/Diagnostics | Implemented |
| RQ-009 | Altitude, ambient temperature/pressure over CAN | environment group | altitude/hot | altitude unit test | Operations | Implemented |
| RQ-010 | Exactly four mission profiles | simulator/profile config | four profiles | determinism profile loop; fixture manifest | Mission view lists four | Implemented |
| RQ-011 | Exactly seven fault families with severity/onset/behavior/duration/seed | simulator/fault config | seven faults | determinism fault loop; seven fault fixtures | Mission view lists seven | Implemented |
| RQ-012 | Twin measured/expected/residual/estimated/quality/confidence | `garuda_twin_core/core.py` | healthy/stale | Phase 2 twin test | Engine detail | Implemented |
| RQ-013 | Exactly seven subsystem and one conservative overall health score | twin/analytics health | all | health tests/config list | Operations seven cards/report | Implemented |
| RQ-014 | Detect developing faults before hard limits | analytics rules/events | cooling | analytics tests | Diagnostics/report timeline | Partial: behavior exists; lead time unmeasured |
| RQ-015 | Show probable fault, confidence, evidence, trend, RUL range, advisory | analytics/advisories/contracts | faults | Phase 3 tests | Diagnostics/report | Implemented; RUL may honestly suppress |
| RQ-016 | Record/replay 1x/2x/5x/10x and reproduce events | `garuda_replay` | replay | Phase 4 replay test | Replay view/report | Implemented portable |
| RQ-017 | HTML and PDF-style mission report | `garuda_reporting` | replay/report | report deterministic test | downloads | HTML implemented; PDF optional capability |
| RQ-018 | Explicit rule-only monitoring when ML unavailable | analytics circuit/pipeline | outage | Phase 3/4 tests; resilience JSON | Diagnostics/System/report | Implemented |
| RQ-019 | Modular monorepo/modular monolith architecture | apps/packages | all | import/type gates | architecture diagrams | Implemented |
| RQ-020 | Canonical Pydantic contracts, generated strict TypeScript, no `any` | contracts generators/dashboard | all | contract generation; ESLint/TS | API/dashboard | Implemented |
| RQ-021 | Stable schema/type generation and CI diff failure | generators/CI | release | `make check-generated` | release manifest | Implemented |
| RQ-022 | Core records with provenance and simulation-only truth | contracts/persistence | all | contract tests/migration inspection | API/report | Implemented contracts; deployed DB host-unavailable |
| RQ-023 | SI internal units and presentation-only conversion | contracts/CAN/data dictionary | all | unit/catalog tests | unit labels | Implemented |
| RQ-024 | Explainable reduced-order atmosphere/engine/fuel/thermal models | simulator/config | profiles | simulator determinism | data dictionary | Implemented synthetic approximation |
| RQ-025 | Lubrication/electrical/vibration reduced-order models | simulator/config | relevant faults | fault tests | Engine detail | Implemented synthetic approximation |
| RQ-026 | Versioned coefficients, assumptions, ranges, equations | config/docs | all | release checksums | architecture/data dictionary | Implemented |
| RQ-027 | Mission-level leakage-safe split | training scripts/split JSON | training | Phase 3 model test/check | model card | Implemented |
| RQ-028 | Robust filtering/smoothing and explicit estimates | twin core | spike/dropout | Hampel/stale tests | Engine marking | Implemented |
| RQ-029 | Three diagnostic layers: rules, Isolation Forest, boosted classifier | analytics/model registry | faults | model checks/analytics tests | Diagnostics | Implemented; sklearn boosted equivalent documented |
| RQ-030 | Versioned event hysteresis lifecycle | analytics engine | fault/recovery | analytics tests/source | Diagnostics/report | Implemented |
| RQ-031 | Health formula/weights reproducible | analytics/twin/config | all | health tests | dashboard/report | Implemented |
| RQ-032 | Synthetic fault-specific RUL with interval and suppression gates | analytics engine/contracts | degradation/outage | analytics/ML degraded tests | Diagnostics/report | Implemented logic; MAE/coverage unmeasured |
| RQ-033 | SHAP plus human-readable rule/physics evidence | analytics model/rules | detected fault | model metadata test | Diagnostics | Partial: rule/physics present; SHAP explicitly unavailable |
| RQ-034 | Top contributing measured/expected/trend/confidence evidence | analytics engine | faults | analytics tests | Diagnostics/report | Implemented |
| RQ-035 | Reviewed versioned non-generative advisories linked to evidence | advisories YAML/package | faults | Phase 3 tests | Diagnostics/report | Implemented |
| RQ-036 | REST missions/telemetry/twin/health/events/advisories | API routes | live/history | API integration tests | dashboard clients | Implemented portable |
| RQ-037 | REST replay/reports/model/config/readiness and guarded circuit | API routes | replay/outage | Phase 4 API test | Replay/System | Implemented |
| RQ-038 | Typed monotonic WebSocket live stream | stream/ws/contracts | live | stream journal test | connection indicator | Implemented |
| RQ-039 | Reconnect backfill or typed resync with bounded REST | stream/ws/routes | disconnect | stream/resilience tests | dashboard reconnect | Implemented portable |
| RQ-040 | Bounded mission query and server LTTB | phase2 routes/decimation | history | API/LTTB tests | charts | Implemented |
| RQ-041 | Localhost-only, validated controls, no secrets/cloud calls | settings/Compose/contracts | startup | Compose config/preflight | System | Implemented source configuration |
| RQ-042 | Future auth/RBAC/mTLS/encryption/signed telemetry/secure boot documented | known limitations/roadmap | deployment | release docs | N/A | Implemented as future work |
| RQ-043 | Six accessible routed views and persistent synthetic banner | dashboard `App.tsx`/CSS | all | Vitest/ESLint/TS/build | six views | Implemented; browser E2E unavailable |
| RQ-044 | Operations overview content | dashboard Operations | healthy | Vitest/build | Operations | Implemented typed empty/live states |
| RQ-045 | Engine detail content | dashboard Engine | live | Vitest/build | Engine detail | Partial: typed placeholders until runtime data |
| RQ-046 | Diagnostics content | dashboard Diagnostics | faults/outage | Vitest/build | Diagnostics | Implemented |
| RQ-047 | Mission controls content | dashboard Mission | profiles/faults | Vitest/build | Mission | Partial: controls rendered, API wiring incomplete |
| RQ-048 | Replay/report content | dashboard Replay | replay | Phase 4 API + Vitest | Replay/report | Implemented |
| RQ-049 | System status content | dashboard System | outage/spool | Vitest/build | System | Implemented |
| RQ-050 | Accessible contrast/keyboard/focus/reduced motion/non-color severity | dashboard CSS/components | all | source/Vitest/build | all views | Implemented source; Playwright audit unavailable |
| RQ-051 | Deterministic report with hashes/counters/health/events/RUL/advisories/limitations | reporting package | report | deterministic report test | HTML/PDF | Implemented HTML |
| RQ-052 | Architecture, data flow, deployment diagrams | `docs/architecture.md` | judging | release verifier | Mermaid | Implemented |
| RQ-053 | Data dictionary with equations/units/ranges/CAN/assumptions | `docs/data-dictionary.md` | judging | release verifier | document | Implemented |
| RQ-054 | API/OpenAPI/WebSocket documentation | `docs/api.md`, FastAPI `/openapi.json` | integration | API tests | document | Implemented |
| RQ-055 | Model card with provenance/splits/metrics/hashes/limits | `docs/model-card.md` | evaluation | check-models | document | Implemented |
| RQ-056 | Validation report with confusion/per-fault/profile/false alarms/load/resources | `docs/validation-report.md`, results JSON | validation | validation targets | document/charts JSON | Implemented with unsupported values null |
| RQ-057 | Setup/demo/recovery runbooks and offline startup/clean state | docs runbooks | judging/recovery | release verifier/demo JSON | documents | Implemented |
| RQ-058 | Known limitations and deployment roadmap | docs | step 8 | release verifier | documents | Implemented |
| RQ-059 | Freeze images/fixtures/models/config/checksums and release evidence | Compose/manifests/registry | release | `validate_release.py` | manifest | Implemented; image digest/save is operator gate |
| RQ-060 | Preflight Docker/images/ports/vcan/migrations/disk/artifacts/browser | `scripts/preflight.py` | startup | `make preflight` | runbook | Implemented after Phase 5 update |
| RQ-061 | 200 fps 30 simulated min and 1000 fps 10 simulated sec | validation harness | load | `validation/results/load.json` | validation report | Implemented unthrottled codec/pipeline-boundary benchmark |
| RQ-062 | >=99.9% accounted and zero silent drops | gateway/harness | load/malformed | load/resilience JSON | System counters/report | Implemented measured portable |
| RQ-063 | CAN-to-browser p95 <=500 ms/p99 <=1 s; dashboard >=2 Hz/no >1 s freeze | latency harness | live UI | latency JSON | validation report | Host-unavailable; only in-process API measured |
| RQ-064 | Replay 10x and >=2000 stored samples/s, ordering | replay/harness | replay | load JSON/replay tests | Replay/report | Implemented portable decoder benchmark; actual DB host-unavailable |
| RQ-065 | Event precision/recall/F1 >=.90, confusion/per-fault/profile/false alarms | training evaluation | held-out synthetic | analytics metrics JSON | validation report | Measured on bounded synthetic vectors; not trajectory event validation |
| RQ-066 | Alert <=1 s after window and overheat lead >=30 s | analytics/harness | cooling | latency/analytics JSON | validation report | Unmeasured; null with reason |
| RQ-067 | Synthetic RUL MAE <=15% and 90% coverage | analytics evaluation | degradation | analytics JSON | validation report | Unmeasured; null with reason |
| RQ-068 | ML failure <=5 logical s/recovery <=30 s; DB/malformed/WS recovery | circuit/spool/gateway/journal | chaos | resilience JSON/tests | degraded banners | Implemented portable logical/adapters |
| RQ-069 | No restart/OOM soak and CPU/memory/disk charts | soak harness | soak | soak JSON | validation report | Process smoke measured; container/long soak unmeasured |
| RQ-070 | Exact eight-step demo, three clean P0 runs, final deliverable bundle and roadmap | `scripts/demo.py`, docs, fixtures | judging | demo JSON/release verifier | all views/docs/report | Eight steps reproducible portable; three clean full-stack runs host-unavailable |

## Count reconciliation

The table has exactly 70 rows (`RQ-001` through `RQ-070`), matching the declared count. `scripts/validate_release.py` and `tests/validation/test_validation.py` count the rows, compare this declaration, verify the eight demo steps, 11 fixture cases (healthy + three additional profiles + seven faults), and release checksums. Host-dependent and unsupported quantitative criteria remain explicit rows rather than omissions.
