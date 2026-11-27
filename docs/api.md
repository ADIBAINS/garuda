# REST, OpenAPI and WebSocket reference

All responses describe synthetic, simulation-calibrated data; they are not real-engine/certification evidence. The service binds to loopback. Canonical live OpenAPI is `GET http://127.0.0.1:8000/openapi.json` and interactive docs are `/docs`; Pydantic models in `packages/contracts` are the source of truth.

## REST under `/api/v1`

- Missions: `GET /missions?limit=1..100`; `POST /missions/control` (`start|stop`, start requires typed config).
- Telemetry: `GET /telemetry/current`; `GET /telemetry/history?mission_id&channel&start_us&end_us&max_points`. One mission, <=30 minutes, 2–2,000 points; LTTB preserves stored data and endpoints.
- Twin/health: current/history equivalents, bounded by mission/time/points.
- Events/advisories: `GET /events`, `/advisories`; analytics aliases `/analytics/events`, `/analytics/advisories`; `POST /analytics/events/{uuid}/acknowledge`.
- RUL/model: `GET /analytics/rul`, `/analytics/model`; `POST /analytics/model/circuit` is development-setting guarded and local-only.
- Replay: `GET/POST /replays`; `GET /replays/{uuid}`; `POST /replays/{uuid}/control`. Speed is exactly 1/2/5/10; controls are pause/resume/stop/seek/speed with state and mission bounds.
- Reports: `GET/POST /reports`; `GET /reports/{uuid}`; `GET /reports/{uuid}/download/{html|pdf}`. HTML is canonical; PDF status carries capability/reason and no fake file.
- Persistence/system: `GET /persistence/status`, `POST /persistence/recover`, `GET /system/health`, `GET /system/status`, `GET /metadata`.

Errors use FastAPI JSON `{"detail": ...}` with 404 missing identity, 409 invalid state/capability, or 422 validation/range failures. No online route exposes simulator truth.

## WebSocket

Connect to `ws://127.0.0.1:8000/api/v1/stream?last_sequence=N`. Every `StreamEnvelope` has `stream_sequence` (monotonically increasing), UTC `emitted_at`, nullable mission UUID, and a discriminated payload: telemetry summary, twin, health, event, replay progress, system status, or `resync_required`. On reconnect, retained entries after `N` are backfilled. If `N` predates the bounded journal, a typed `resync_required` gives the oldest sequence and the client fetches bounded REST history. Client keepalive/control messages are limited to 1,024 bytes.

## Browser proxy

The dashboard uses relative `/api/v1` HTTP and WS URLs. Development Vite and the release nginx image proxy both to the API service. Actual browser/proxy/SocketCAN latency requires a running stack and Playwright and is not represented by the portable TestClient latency result.
