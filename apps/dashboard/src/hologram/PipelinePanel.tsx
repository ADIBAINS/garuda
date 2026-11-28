import type { FrameCounters } from "../types/generated/FrameCounters";
import type { SystemStatus } from "../types/generated/SystemStatus";
import { formatLabel } from "../lib/format";

const keys = [
  "produced",
  "received",
  "valid",
  "duplicate",
  "reordered",
  "late",
  "quarantined",
  "persisted",
  "streamed",
  "replayed",
  "stream_failed",
] as const satisfies ReadonlyArray<keyof FrameCounters>;

export function PipelinePanel({ system }: { system: SystemStatus | undefined }) {
  const persistence = system?.persistence;
  return (
    <section className="holo-panel">
      <h2>System pipeline</h2>
      <p>
        {persistence
          ? `Database ${persistence.database_available ? "available" : "unavailable"} · circuit ${persistence.circuit} · ${persistence.backlog_batches} queued batches · ${persistence.spool_bytes} of ${persistence.spool_cap_bytes} spool bytes · ${persistence.reconciled ? "reconciled" : "reconciliation pending"}`
          : "Persistence status unavailable"}
      </p>
      {persistence?.spool_warning && <p role="status">Spool capacity warning</p>}
      {persistence?.input_paused && <p role="status">Input paused · spool capacity reached</p>}
      {persistence?.last_error && <p>{persistence.last_error}</p>}
      <p>
        {system?.degraded.active
          ? `Degraded · ${system.degraded.reason ?? "reason unavailable"}`
          : system
            ? "API reports no degradation"
            : "API status unavailable"}
      </p>
      <dl className="holo-counts">
        {keys.map((key) => (
          <div key={key}>
            <dt>{formatLabel(key)}</dt>
            <dd>{system?.counters[key] ?? "—"}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
