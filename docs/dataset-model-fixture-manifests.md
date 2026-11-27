# Dataset, model and fixture manifests

All artifacts are synthetic/simulation-calibrated and provide no certification or real-engine evidence.

- Dataset: `training/data/manifest.json` hashes `dataset.npz`, records 768 rows, 128 missions, four profiles, healthy plus seven faults, and confirms ground truth is not a runtime feature.
- Model: `training/registry/phase3-v1/metadata.json`, `split.json` and `checksums.json` freeze feature schema, dependencies, mission split, calibration and every artifact hash. `scripts/check_models.py` verifies compatibility without retraining.
- Fixtures: `tests/fixtures/phase1/manifest.json` has exactly 11 cases: one healthy endurance, three additional profiles and seven fault-family captures. Each records capture/truth SHA-256 and deterministic mission UUID. Truth NDJSON is offline-only.
- Validation/release: `validation/results/*.json` stores measured/null criteria and `validation/manifest.json` hashes configs, contracts, generated types, fixtures, models, results and docs. Environment facts are separate from hashed content and timestamps are omitted.
