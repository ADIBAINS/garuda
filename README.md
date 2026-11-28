# Garuda synthetic aero-engine digital twin

Garuda Phase 5 is a localhost-only, deterministic, simulation-calibrated MVP for a synthetic horizontally opposed four-cylinder engine. It is **not flight certified**, manufacturer calibrated, production diagnostic software, maintenance approval, or validated against a real engine.

It includes versioned CAN-FD simulation/captures, one shared live/replay processing pipeline, independent twin state, hybrid rules/ML analytics, seven health scores, synthetic RUL suppression, reviewed advisories, FastAPI REST/WS, React dashboard with a 3D hologram view, Timescale/SQLite resilience, deterministic reports, and a machine-readable validation/release package.

```bash
make bootstrap
make verify
make validate-load
make validate-latency
make validate-soak
make validate-demo
make validate-release
```

See `docs/setup-runbook.md`, `docs/demo-runbook.md`, `docs/validation-report.md`, and `docs/known-limitations.md`. Portable checks require no live CAN/database. The full offline Compose/browser/SocketCAN gates must only be claimed when actually run; current release evidence records unavailable host gates explicitly.

See [Engine hologram](docs/hologram.md) for dashboard, pyramid calibration, and verification steps.
