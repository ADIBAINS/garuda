# Model card — `phase3-v1`

**Intended use:** demonstrate hybrid physics/rules/ML on deterministic synthetic aero-engine telemetry. **Not intended:** flight or maintenance decisions, certification, manufacturer calibration, production accuracy, or inference about a real engine.

## Model and inputs

The committed registry combines scikit-learn Isolation Forest and sigmoid-calibrated `HistGradientBoostingClassifier` (a compact gradient-boosted equivalent selected instead of XGBoost for portable builds). Input `features-1.0.0` contains 5/30/120 s normalized-residual mean/trend/variance/missing fraction for 33 channels plus CHT/EGT/injection imbalance, vibration energy and operating context. Runtime refuses checksum or schema/version mismatch.

SHAP TreeExplainer is **unavailable** for the calibrated wrapper and no attribution is fabricated. Rule and physics evidence remains measured/expected/residual/trend/confidence-linked. Rules stay active during ML outage and RUL is suppressed.

## Data, split, provenance

`training/data/manifest.json`: 768 bounded synthetic vectors, 128 mission identities, four profiles, healthy plus seven fault classes. `training/registry/phase3-v1/split.json` lists mutually disjoint train/validation/test mission IDs. Generation seed is 26054; ground truth is not a runtime feature. Exact Python/scikit-learn versions, feature schema, classifier/calibration description and dataset SHA-256 are in `metadata.json`; artifact hashes are in `checksums.json`.

## Evaluation

`validation/analytics-metrics.json` contains confusion matrix, per-class precision/recall/F1, macro metrics, profile accuracy, drift-vs-cooling recall and false alarms per synthetic mission hour. The bounded separable vectors currently score 1.0 macro precision/recall/F1. This is not trajectory event performance and not real-engine accuracy. Lead time and RUL MAE/coverage are null because no accepted held-out long degradation/run-to-failure fixture supports those measurements.

## Limitations and monitoring

Synthetic simulator shortcuts, small class-structured data, no overlapping faults, no real sensor artifacts, no ECU/test-rig calibration, and unavailable SHAP limit external validity. Monitor artifact hashes, feature schema, circuit heartbeat, per-profile/per-fault drift, false alarms and rule/model disagreement. Any real deployment requires representative data, HIL/test-rig validation, safety analysis, security controls, human factors, configuration control and independent certification.
