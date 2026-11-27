# Garuda architecture and diagrams

Garuda is a localhost-only modular monolith for a synthetic, simulation-calibrated horizontally opposed four-cylinder engine. It is not flight-certified, manufacturer-calibrated, production diagnostic software, or real-engine validation.

## Component architecture

```mermaid
flowchart LR
  S[Deterministic simulator\nseparate truth artifact] -->|CAN-FD| C[SocketCAN vcan0\nor committed .gcap]
  C --> G[CAN gateway\ndecode / CRC / reorder / dedupe / quarantine]
  G --> P[Shared ProcessingPipeline.process_frame]
  P --> DB[(TimescaleDB)]
  P --> T[10 Hz independent twin]
  T --> A[Rules + Isolation Forest + boosted classifier]
  A --> H[7 subsystem health + synthetic RUL + advisories]
  H --> DB
  H --> J[Sequence WebSocket journal]
  J --> API[FastAPI REST / WS]
  API --> D[React dashboard]
  DB --> R[ReplayClock / ReplayOrchestrator]
  R --> P
  DB --> REP[Deterministic HTML / optional PDF report]
  GT[Simulator ground truth] -. offline evaluation only .-> E[Evaluation]
```

Ground truth is absent from public contracts, API/WS routes, the twin and online analytics. Replay invokes the identical decoder/twin/analytics pipeline with replay provenance and a deterministic logical clock.

## Ordered data flow

```mermaid
sequenceDiagram
  participant Sim as Simulator or capture
  participant Gate as Gateway
  participant Pipe as ProcessingPipeline
  participant Store as DB / SQLite WAL spool
  participant Twin as Twin + analytics
  participant Stream as WS journal/dashboard
  Sim->>Gate: versioned CAN-FD frame
  Gate->>Gate: flags/DLC/CRC/range/order/dedupe
  Gate->>Pipe: released source-ordered frame
  Pipe->>Store: raw + SI telemetry (idempotent)
  Pipe->>Twin: measurements at 10 Hz logical tick
  Twin-->>Pipe: state, event, 7 health, RUL/suppression
  Pipe->>Store: snapshots/evidence
  Pipe->>Stream: monotonic typed envelope
  Note over Store: On outage: checksummed ordered SQLite spool; full cap pauses input
```

## Deployment

```mermaid
flowchart TB
  subgraph Laptop[Single offline judging laptop]
    subgraph Loopback[127.0.0.1 only]
      Dash[nginx dashboard :5173]
      API[FastAPI :8000]
      DB[(TimescaleDB :5432)]
    end
    VCAN[vcan0] --> API
    CAP[Committed .gcap fallback] --> API
    Dash --> API
    API --> DB
    VOL[(DB volume)] --- DB
    RUNTIME[(report/config/model dirs)] --- API
  end
```

Images and bases are version-pinned in Compose/Dockerfiles; runtime has no cloud API. Port occupancy is never changed automatically. Production authentication, RBAC, mTLS, encryption at rest, signed telemetry, secure boot, safety case, HIL calibration, and certification are future gates.

## Timing, filtering, analytics and resilience

Physics is 50 ms, analysis 100 ms, dashboard publication 200 ms. CAN is 200 fps nominal and 1,000 fps load mode with a 250 ms reorder window. Twin state preserves measured values, computes independent expectation/residual/normalized residual, uses a 2 s Hampel window plus exponential smoothing, and marks stale after three expected periods/unavailable after ten. Event hysteresis and ML circuit timers use mission logical time. Model failure opens explicit rule-only operation; rules/twin/health remain active and RUL is suppressed. Database failures spool ordered checksummed idempotent batches; reaching the 2 GiB cap pauses input rather than dropping it.
