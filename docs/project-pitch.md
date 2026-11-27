# Garuda: AI-Assisted Aero-Engine Health Monitoring for MALE UAVs

**Project:** Garuda synthetic aero-engine digital twin  
**Challenge reference:** SIH 26054 — official challenge wording to be inserted  
**Team:** [Team Name]  
**Institute:** [Institute Name]  
**Members:** [Team Members]

> **Important claim boundary:** Garuda is a localhost-only, deterministic, simulation-calibrated MVP. It is not flight-certified, manufacturer-calibrated, production diagnostic software, maintenance approval, or real-engine validation. All current telemetry, faults, limits, ML results, RUL estimates, and reports are synthetic.

## 1. Executive summary

MALE UAVs—Medium Altitude Long Endurance unmanned aircraft—depend on long-duration engine operation. A fault that is noticed only after a hard threshold can reduce mission availability, increase maintenance cost, and create avoidable operational risk. Traditional monitoring often presents isolated sensor values; an operator still has to determine whether a value is genuinely abnormal, what subsystem is affected, and what evidence supports the decision.

Garuda proposes an explainable engine-health platform that combines a reduced-order physics model, deterministic engineering rules, and machine-learning analytics. It receives versioned CAN-FD telemetry, compares measured behaviour with expected engine behaviour, identifies abnormal patterns, scores seven subsystems, links diagnoses to evidence, estimates synthetic remaining useful life when its safety gates are satisfied, and exports a traceable report.

The current MVP demonstrates the complete workflow:

1. Configure and run a mission.
2. Monitor live engine state and health.
3. Investigate faults using measured-versus-expected evidence.
4. Replay a mission through the same processing path.
5. Export a deterministic HTML or optional PDF report.
6. Continue with rule-based health monitoring if the ML model is unavailable.
7. Preserve mission history in the database across dashboard refreshes and API restarts.

The core proposition is simple: **turn raw engine telemetry into explainable, replayable, and auditable maintenance evidence.**

## 2. What is SIH 26054?

The project is prepared in the Smart India Hackathon context. The repository does not contain the official SIH 26054 problem-statement text, so this document deliberately does not invent an official title, sponsor wording, or acceptance criteria. The official problem statement should be added in the marked placeholder once confirmed.

The number `26054` is verifiably used inside the project as the deterministic seed for synthetic data generation and ML training. It is used in the simulator/training pipeline to make the same dataset, split, and model artifacts reproducible. Therefore:

- `26054` is definitely a project reproducibility seed.
- It may also be the SIH challenge identifier, but that is not proven by this repository.
- The official SIH description must be treated as an external source and inserted separately.

### Official challenge placeholder

> **Official SIH 26054 challenge title:** [Insert verified title]  
> **Official problem statement:** [Insert verified official text or concise faithful summary]

Garuda’s demonstrated response to the target problem is an engine-health digital twin and hybrid AI diagnostic workflow for synthetic MALE-UAV engine telemetry.

## 3. MALE-UAV system context

MALE stands for **Medium Altitude Long Endurance**. A MALE UAV normally includes an air vehicle, propulsion system, flight-control and avionics systems, communications, payloads, ground control, and maintenance/support infrastructure. Garuda focuses on the propulsion-health and maintenance-evidence part of that larger system.

### Relevant engine-monitoring signals

The current synthetic engine baseline represents a horizontally opposed four-cylinder engine and includes these signal groups:

| Group | Example signals | Monitoring purpose |
|---|---|---|
| Core | RPM, throttle, load | Operating point and commanded-versus-observed behaviour |
| Cylinder thermal | CHT and EGT for cylinders 1–4 | Thermal balance, cooling, combustion, and cylinder comparison |
| Oil/fuel | Oil pressure, oil temperature, fuel flow | Lubrication and fuel-system health |
| Vibration | RMS, order 1, order 2, broadband, bearing-like energy | Mechanical and combustion-related vibration |
| Injection | Timing and pulse width for cylinders 1–4 | Injector consistency and cylinder fueling |
| Electrical | Battery voltage, alternator current/voltage | Electrical generation and power quality |
| Environment | Altitude, ambient temperature/pressure | Operating context and expected-value correction |

In a future aircraft integration, these signals would originate from engine sensors, an ECU or data-acquisition unit, and an aircraft data bus. Garuda’s current CAN-FD envelope is a controlled demonstrator interface; it is not a claim about a particular UAV manufacturer’s bus or aircraft configuration.

### Why engine health matters for MALE operations

- Long endurance increases the value of early detection and trend monitoring.
- A maintenance team needs evidence, not only an alarm label.
- A false alarm can cause unnecessary inspection or mission interruption.
- A missed developing fault can reduce availability or lead to an in-flight emergency.
- A replayable record helps engineers reproduce the event and improve the diagnostic model.
- A fleet-ready system must preserve provenance, data quality, and model/version information.

## 4. What we are proposing

Garuda is a mission-oriented engine-health platform with four connected capabilities:

### A. Digital-twin state estimation

The system maintains an independent view of engine state. For each channel it retains:

- Measured value
- Expected value from the physics baseline
- Residual: measured minus expected
- Normalized residual
- Filtered estimate
- Trend
- Freshness and quality
- Confidence

The twin makes it possible to distinguish “the sensor says something unusual” from “the engine is behaving differently from the expected operating condition.”

### B. Hybrid fault analytics

Rules and physics provide deterministic evidence. ML adds pattern recognition across multiple signals and time windows. The result is a ranked fault diagnosis with probability, severity, lifecycle, and evidence signals.

### C. Operational monitoring

The React dashboard is organized around the active mission:

- Mission control
- Live overview
- Engine detail
- Insights and diagnostics
- Replay and reports
- Secondary system status

It exposes overall health, mission progress, seven subsystem scores, fault evidence, cylinder comparison, latest telemetry, frame accounting, model state, and connection status.

### D. Investigation and evidence export

Operators can acknowledge a detected event, expand its evidence, replay a mission at controlled speed, and export a deterministic report. Live and replay processing use the same shared pipeline, which reduces the risk that a replay behaves differently from the original run.

## 5. System architecture

```mermaid
flowchart LR
    SIM[Deterministic simulator or capture] --> CAN[Versioned CAN-FD frame]
    CAN --> GW[CAN gateway\nCRC, range, order, dedupe]
    GW --> PIPE[Shared processing pipeline]
    PIPE --> TEL[Canonical SI telemetry]
    PIPE --> TWIN[Independent digital twin]
    TWIN --> ANALYTICS[Rules + Isolation Forest + boosted classifier]
    ANALYTICS --> HEALTH[7 health scores + fault evidence + synthetic RUL]
    TEL --> DB[(TimescaleDB)]
    TWIN --> DB
    HEALTH --> DB
    HEALTH --> WS[Typed WebSocket journal]
    WS --> DASH[React operations dashboard]
    DB --> REPLAY[Replay clock and orchestrator]
    DB --> REPORT[Deterministic HTML/PDF report]
    TRUTH[Simulator truth] -. offline evaluation only .-> EVAL[Evaluation]
```

### End-to-end data flow

```mermaid
sequenceDiagram
    participant Source as Simulator or capture
    participant Gateway as CAN gateway
    participant Pipeline as Shared pipeline
    participant Twin as Digital twin
    participant ML as Rules and ML analytics
    participant Store as TimescaleDB / resilience spool
    participant UI as Dashboard

    Source->>Gateway: Versioned CAN-FD frame
    Gateway->>Gateway: Validate flags, DLC, CRC, range, sequence
    Gateway->>Pipeline: Release source-ordered frame
    Pipeline->>Store: Persist raw frame and SI telemetry
    Pipeline->>Twin: Update expected and measured state
    Twin->>ML: Residuals, trends, quality, context
    ML->>Store: Persist health, events, RUL, advisories
    ML->>UI: Typed stream envelope
    Store-->>UI: REST history after refresh/restart
```

### Timing and throughput targets represented by the MVP

- Physics simulation tick: 50 ms.
- Analysis tick: 100 ms.
- Dashboard publication: 200 ms.
- Nominal CAN input: 200 frames per second.
- Load-mode input: 1,000 frames per second.
- Gateway reorder window: 250 ms.
- Mission time is logical and deterministic; it does not depend on wall-clock speed.

## 6. Technology stack

| Layer | Technology | Role |
|---|---|---|
| Simulation | Python, NumPy, YAML | Deterministic engine and fault scenarios |
| Transport | CAN-FD, SocketCAN/vcan, committed captures | Live-like or offline frame input |
| Gateway | Python package | Decode, CRC, range, order, dedupe, quarantine, accounting |
| Twin | Python digital-twin package | Expected values, residuals, filtering, confidence, freshness |
| Analytics | scikit-learn, SciPy, rules engine | Isolation, fault classification, trend checks, health fusion |
| API | FastAPI, Uvicorn, Pydantic | REST and WebSocket contracts |
| Persistence | PostgreSQL/TimescaleDB, SQLAlchemy, Alembic | Durable mission and telemetry history |
| Resilience | SQLite WAL spool | Ordered, checksummed outage buffering |
| Dashboard | React, TypeScript, Vite | Mission control and operations views |
| Client state | TanStack Query, Zustand | REST cache, stream state, reconnect handling |
| Charts | ECharts | Telemetry and trend visualizations |
| Deployment | Docker Compose, Nginx | Local reproducible stack |
| Reports | HTML and optional PDF | Evidence export and review artifact |

The normal Compose deployment uses loopback-only services:

- Dashboard: `127.0.0.1:5173`
- API: `127.0.0.1:8000`
- TimescaleDB: `127.0.0.1:5432`

## 7. CAN-FD and data integrity

The demonstrator frame envelope contains version, quality, mission key, mission time, sequence, group, value count, scaled signal values, and CRC-32. The mission UUID is retained in public metadata and mapped to a 32-bit wire key.

The gateway checks:

- Frame flags and identifier format
- Data length and field count
- CRC validity
- Signal ranges
- Mission-key ownership
- Sequence order
- Duplicate identity
- Late-frame boundaries

Malformed, unknown, duplicate, and late data are accounted for explicitly. The system quarantines invalid evidence instead of silently dropping it. Produced, received, valid, persisted, streamed, replayed, duplicate, reordered, late, quarantined, and stream-failure counters remain separate.

This matters in a maintenance system because a diagnostic result should be accompanied by an honest statement of how complete and trustworthy its input was.

## 8. Digital-twin and health logic

The physics model is intentionally reduced-order and explainable. It includes relationships for atmospheric pressure and density, target RPM, cylinder-head temperature, exhaust-gas temperature, fuel flow, oil pressure, oil temperature, vibration, injection, and electrical behaviour.

Examples of the synthetic baseline include:

- Pressure adjusted using altitude.
- Target RPM adjusted by throttle and density ratio.
- Healthy CHT and EGT adjusted by load.
- Oil pressure related to engine speed.
- Vibration related to load and injected fault level.
- Cylinder values retained individually for imbalance analysis.

These equations are not manufacturer maps or thermodynamic validation. Their value in the MVP is that they produce a transparent expected operating envelope against which measured values can be compared.

Health is reported for exactly seven subsystems:

1. Combustion
2. Cooling
3. Lubrication
4. Fuel injection
5. Vibration
6. Electrical
7. Sensor/data quality

An overall score is conservative: it considers both the mean health and the weakest subsystem. This avoids allowing several healthy subsystems to hide one critically degraded subsystem.

## 9. Machine learning in detail

### 9.1 Why ML is used

Physics and rules are effective when the expected failure mechanism is known and the evidence is easy to express. ML is useful when multiple signals combine into a pattern that is difficult to encode as a single threshold. Garuda therefore uses ML as a complementary layer rather than as the sole authority.

ML contributes:

- Multivariate anomaly detection
- Fault-family classification
- Calibrated probabilities
- Pattern recognition over multiple time windows
- Model/rule disagreement signals for monitoring

### 9.2 Training data

The committed `phase3-v1` registry was trained and evaluated on bounded synthetic vectors:

- 768 synthetic vectors
- 128 mission identities
- Four mission profiles
- Healthy plus seven synthetic fault families
- Mission-level train/validation/test separation
- Reproducible seed `26054`

The training split is grouped by mission identity to avoid placing vectors from the same mission in both training and evaluation. Ground truth is used for offline evaluation only and is not sent into runtime twin or analytics contracts.

### 9.3 Runtime feature construction

Runtime features are derived from the digital twin and canonical telemetry, not from hidden simulator truth. The feature registry contains 403 features under `features-1.0.0`.

The feature extractor uses:

- Residual means
- Residual trends
- Residual variance
- Missing-data fractions
- 5-second, 30-second, and 120-second windows
- CHT and EGT cylinder imbalance
- Injection imbalance
- Vibration energy
- Operating context such as RPM, throttle, and load

This design lets the model learn from how the engine differs from its expected state, rather than only memorizing raw values.

### 9.4 Model components

#### Isolation Forest

Isolation Forest identifies unusual feature combinations without requiring every abnormal pattern to be manually labeled. It is useful for detecting outlier behaviour and supporting a model/rule disagreement signal.

#### Histogram Gradient Boosting Classifier

The classifier ranks the seven synthetic fault families and the healthy class. It is a compact gradient-boosted model selected for portable builds. Its output is passed through sigmoid calibration so that the displayed probability is intended to be more interpretable than an uncalibrated score.

#### Artifact registry

The API loads the verified `phase3-v1` registry and checks:

- Model version
- Feature version
- Expected schema
- Artifact checksums
- Compatible runtime metadata

The model is not silently loaded if its artifact or feature schema is invalid.

### 9.5 Hybrid decision flow

For each analysis tick:

1. The twin produces measured, expected, residual, trend, freshness, and quality values.
2. Deterministic rules assess known operating-limit and evidence relationships.
3. The feature extractor creates multi-window residual features.
4. Isolation Forest evaluates abnormality.
5. The classifier ranks candidate fault families.
6. Rule and model evidence are fused into a diagnosis.
7. Event hysteresis prevents rapid alert flapping.
8. Health scores combine residual severity, persistence, fault probability, and trend severity.
9. RUL is evaluated only when its history, trend, fit, channel, and model gates are satisfied.

### 9.6 Explainability

The dashboard does not show an unexplained ML label alone. Evidence includes:

- Signal name
- Direction, such as high, low, rising, or inconsistent
- Measured value
- Expected value
- Residual
- Trend
- Unit
- Confidence
- Evidence source

SHAP is currently unavailable for the calibrated classifier wrapper. Garuda does not fabricate SHAP values. It instead presents truthful rule/physics evidence and reports the limitation in the model status.

### 9.7 ML outage and recovery

The model is protected by a logical-time circuit breaker. During a model outage:

- The twin continues operating.
- Deterministic rules continue operating.
- Health scores continue operating.
- The dashboard shows rule-only/degraded status.
- RUL is suppressed because the required model state is not healthy.

Recovery requires successful probes before the system returns to normal ML operation. This prevents a transient model failure from silently producing unreliable results.

### 9.8 RUL behaviour

RUL means **remaining useful life**. In this MVP, RUL is a guarded, synthetic trend-based estimate—not a validated production run-to-failure model.

RUL requires:

- At least 120 seconds of mission history.
- At least 30 usable history samples.
- Required telemetry channels.
- A sufficiently monotonic degradation trend.
- A strong enough fit to the trend.
- A remaining-life estimate within the configured horizon.
- Healthy model/circuit state.

If a gate is not satisfied, the API returns a typed reason such as `insufficient_history`, `poor_fit`, `channels_unavailable`, `outside_horizon`, or `ml_unavailable`. RUL accuracy and interval coverage are not claimed because the repository does not contain an accepted held-out run-to-failure dataset.

## 10. USP: unique selling proposition

Garuda’s strongest differentiators are:

### Explainable hybrid AI

The platform combines physics expectations, deterministic engineering rules, anomaly detection, and classification. Operators see why the system is concerned, not only what label the model produced.

### One pipeline for live and replay

The same decode, twin, analytics, and evidence path is used for live-like input and replay. This improves reproducibility and makes an exported result easier to audit.

### Evidence-first operations

Every diagnosis is tied to signals, residuals, trends, quality, confidence, and provenance. The output is designed for an operator and maintenance engineer rather than only a data-science notebook.

### Safe degradation

Model failure does not automatically disable all monitoring. Rules, twin state, and health continue, while the dashboard explicitly marks ML and RUL availability.

### Simulation-first validation

The platform can be developed and demonstrated without connecting to a real aircraft. This supports early testing, repeatability, and safer experimentation before HIL or field integration.

### Data integrity and evidence continuity

The gateway accounts for accepted, duplicate, late, quarantined, persisted, streamed, and replayed data. Database-backed mission history and reconnectable stream sequences support investigation after refresh or restart.

### Cylinder-level visibility

Four-cylinder CHT, EGT, expected values, residuals, quality, and imbalance make the engine view more actionable than a single aggregate health number.

## 11. Business model

This is a proposed commercialization model, not a claim of current contracts, pricing, or market size.

### Target customers

- MALE-UAV manufacturers and integrators
- Defence operators and fleet-support organizations
- Aero-engine manufacturers
- MRO and condition-based-maintenance providers
- Test-cell and HIL laboratories
- Research and training institutions

### Revenue streams

1. Platform licensing for mission monitoring and evidence management.
2. Integration services for a specific engine, ECU, sensor map, and data bus.
3. HIL/test-cell validation packages.
4. Fleet analytics and model-monitoring support.
5. Configuration, rules, and model lifecycle management.
6. Operator and maintenance-team training.

### Adoption path

1. **Simulation and replay:** Validate data contracts, diagnostics, and workflows safely.
2. **Test-cell/HIL:** Connect representative engine and ECU signals under controlled conditions.
3. **Shadow mode:** Run beside existing monitoring without making maintenance decisions.
4. **Human-approved support:** Provide evidence and prioritization to qualified personnel.
5. **Certification-aligned deployment:** Complete safety, security, calibration, human-factors, and regulatory gates.

### Customer value

- Earlier visibility into developing abnormal behaviour.
- Reduced time spent correlating isolated signals.
- Better maintenance prioritization.
- Fewer repeated diagnostic experiments through replay.
- Traceable evidence for engineering review.
- Faster model improvement using captured, labelled, replayable cases.
- More repeatable test and validation workflows.

Actual ROI must be measured with representative fleet data, maintenance records, downtime costs, false-alarm rates, and field trials.

## 12. Impacts and benefits

### Operational impact

Garuda aims to move engine monitoring from reactive threshold response toward continuous condition awareness. A mission team can see whether degradation is isolated to a cylinder, supported by multiple signals, or more likely to be a sensor problem.

### Maintenance impact

Maintenance personnel receive a compact fault row with probability, severity, evidence count, and acknowledgement state. Evidence details help guide inspection without claiming to replace qualified engineering judgement.

### Engineering impact

Replay, deterministic seeds, versioned contracts, and reports create a repeatable engineering loop:

1. Reproduce the mission.
2. Inspect the exact evidence.
3. Compare rules and ML output.
4. Adjust configuration or model.
5. Re-run the same scenario.

### Safety and governance impact

The project treats limitations as part of the product:

- Synthetic status stays visible.
- Model outage is visible.
- RUL suppression is explicit.
- Ground truth is isolated from runtime analytics.
- Unsupported metrics remain unsupported instead of being inferred.
- Data accounting exposes transport and persistence quality.

### Current validation evidence

The repository records portable evidence including:

- Zero silent drops in the tested accounting scenarios.
- Ordered replay behaviour.
- API latency measurements for the portable ASGI boundary.
- Synthetic classification metrics.
- Logical ML outage/recovery checks.
- SQLite spool ordering and reconciliation.
- Malformed-frame quarantine.

These measurements are useful for demonstrating engineering discipline. They are not equivalent to flight-test performance, real-engine accuracy, or certification evidence.

## 13. Demonstration plan

### Startup

From the repository root:

```bash
sudo docker compose -f infra/compose.yaml up --build -d
```

Open:

```text
http://127.0.0.1:5173/#mission
```

The Compose stack starts TimescaleDB, applies migrations from the API image, starts the FastAPI service, and serves the built dashboard through Nginx. Do not use `docker compose down -v` during a demonstration because it removes the database volume.

### Eight-step pitch flow

1. Show the persistent synthetic-data badge and active mission header.
2. Run a healthy endurance mission and show synchronized telemetry.
3. Run cooling degradation and show CHT residual, fault evidence, health, advisory, and RUL gate status.
4. Run sensor drift and show that sensor/data-quality evidence is separated from corroborated cooling failure.
5. Run rapid-throttle, misfire, or injector scenarios and show cylinder imbalance and vibration/injection evidence.
6. Start a replay at speed 10 and export an HTML report.
7. Trigger the logical ML outage control and show continued rule-only health, then recover it.
8. Show validation results, limitations, and the roadmap to HIL and real-engine validation.

Throughout the presentation, say “synthetic” or “simulation-calibrated” when describing current results.

## 14. Roadmap from MVP to deployment

### Phase 1: MVP hardening

- Improve dashboard accessibility and browser coverage.
- Expand long-trajectory synthetic degradation fixtures.
- Measure full Compose restart and persistence recovery.
- Add stronger report and stream integration tests.

### Phase 2: HIL and test-cell validation

- Connect representative ECU and sensor interfaces.
- Validate timing, data quality, and fault injection against controlled hardware.
- Calibrate physics expectations with measured engine behaviour.
- Build held-out trajectories for alert lead time and RUL evaluation.

### Phase 3: Shadow-mode field evaluation

- Run beside an approved monitoring system.
- Compare alerts against maintenance findings.
- Measure false alarms, missed events, alert lead time, and operator workload.
- Monitor per-profile and per-engine drift.

### Phase 4: Production and certification alignment

- Complete authentication, RBAC, mTLS, secure deployment, signed telemetry, and encryption controls.
- Establish configuration and model change control.
- Complete safety analysis, human-factors review, and independent verification.
- Obtain the approvals required for the intended aircraft and maintenance use.

## 15. Limitations and honest claim boundary

Current limitations include:

- Synthetic, simulation-calibrated data only.
- No manufacturer calibration.
- No real-engine or flight validation.
- No production maintenance approval.
- No validated RUL error or interval-coverage metric.
- No overlapping-fault validation.
- No accepted real run-to-failure dataset.
- SHAP unavailable for the calibrated wrapper.
- SocketCAN, full Timescale throughput, and browser-to-CAN latency require host-specific validation.
- Authentication, RBAC, mTLS, signed telemetry, secure boot, and encryption controls are future work.
- Replay seek is currently linear from mission start.

The correct next step is controlled HIL/test-cell validation, not immediate use for flight or maintenance decisions.

## 16. Suggested closing statement

> Garuda is a practical bridge between raw engine telemetry and trustworthy maintenance evidence. It combines the transparency of physics and rules with the pattern-recognition capability of ML, keeps live and replay behaviour consistent, preserves history for investigation, and makes its limitations visible. Today it is a reproducible synthetic MVP; the proposed path is to validate it progressively in HIL, test-cell, shadow-mode, and certification-aligned environments for real MALE-UAV propulsion systems.

## 17. Glossary

| Term | Meaning |
|---|---|
| CHT | Cylinder-head temperature |
| EGT | Exhaust-gas temperature |
| HIL | Hardware-in-the-loop testing |
| MALE | Medium Altitude Long Endurance |
| MRO | Maintenance, repair, and overhaul |
| ML | Machine learning |
| CAN-FD | Flexible Data-rate Controller Area Network |
| Digital twin | A software representation that compares observed state with expected system behaviour |
| Residual | Measured value minus expected value |
| RUL | Remaining useful life |
| Hysteresis | Logic that prevents an alert from rapidly toggling at a boundary |
| Circuit breaker | A runtime control that isolates a failing dependency and supports explicit recovery |

## Related project documentation

- [Architecture and diagrams](architecture.md)
- [Model card](model-card.md)
- [Data dictionary](data-dictionary.md)
- [Validation report](validation-report.md)
- [Demo runbook](demo-runbook.md)
- [Setup runbook](setup-runbook.md)
- [Known limitations](known-limitations.md)
- [Requirements traceability](requirements-traceability.md)
