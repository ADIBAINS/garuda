# Phase 4 replay and reporting

## Replay architecture

`garuda_replay.ReplayOrchestrator` reads capture or persisted raw frames, decodes them for ordering by `(mission_time_us, uint32 sequence)`, and invokes only `ProcessingPipeline.process_frame(..., provenance=SourceKind.REPLAY)` and `flush`. `ReplayClock` derives UTC from mission-relative time and never reads wall time. Production 1×/2×/5×/10× pacing accepts an injected async sleeper; deterministic tests are unthrottled and never sleep. Seek creates a new pipeline through the supplied factory and replays from the beginning to the requested bounded timestamp, avoiding unsafe model-state mutation.

Original mission UUID, CAN identifier, mission timestamp, sequence, and source timestamp remain intact. Telemetry/twin boundary metadata marks replay provenance. Ground-truth artifacts are never read.

## Report capability

HTML is the deterministic canonical report. It contains the synthetic disclaimer, hashes, frame reconciliation, health, events and ranked evidence, RUL or suppression, evidence-linked advisories, acknowledgements, limitations, and validation provenance. Stable manifest JSON records SHA-256 checksums and event IDs.

PDF is optional. `/api/v1/reports` and its `ReportStatus` expose `pdf_available` and `pdf_unavailable_reason`. If WeasyPrint or native libraries are absent, HTML still succeeds and no fake PDF is created. PDF byte reproducibility depends on the pinned WeasyPrint/native rendering stack; the HTML and manifest are the deterministic interchange artifacts.

Downloads require UUID report identity plus the `html`/`pdf` enum. `ReportStore` resolves artifacts beneath its configured root and rejects other extensions, preventing traversal.

## API summary

- `GET/POST /api/v1/replays`
- `GET /api/v1/replays/{replay_id}`
- `POST /api/v1/replays/{replay_id}/control`
- `GET/POST /api/v1/reports`
- `GET /api/v1/reports/{report_id}`
- `GET /api/v1/reports/{report_id}/download/{format}`
- `GET /api/v1/persistence/status`
- `POST /api/v1/persistence/recover`

Replay speed is exactly 1, 2, 5, or 10. Seeks are mission-bounded and invalid state transitions return typed HTTP errors.
