import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import type { Advisory } from "../types/generated/Advisory";
import type { RulEstimate } from "../types/generated/RulEstimate";
import { acknowledgeEvent } from "../lib/api";
import { formatDurationUs, formatLabel } from "../lib/format";
import type { Selection } from "./EngineScene";
import { mapEvents, rulReason } from "./mapping";

export function EventPanel({
  alerts,
  advisories,
  rul,
  select,
  refresh,
}: {
  alerts: ReturnType<typeof mapEvents>;
  advisories: readonly Advisory[];
  rul: readonly RulEstimate[];
  select: (selection: Selection) => void;
  refresh: () => void;
}) {
  const [selected, setSelected] = useState("");
  const event = alerts.find((alert) => alert.event.event_id === selected);
  const ack = useMutation({
    mutationFn: (id: string) => acknowledgeEvent(id, "local-operator"),
    onSuccess: refresh,
  });
  const latestRul = new Map(rul.map((item) => [item.family, item]));
  function choose(alert: NonNullable<typeof event>) {
    setSelected(alert.event.event_id);
    const cylinder = !alert.group && alert.cylinders.length === 1 ? alert.cylinders[0] : undefined;
    select(cylinder ? { part: alert.part, cylinder } : { part: alert.part });
  }
  return (
    <div className="holo-panel">
      <h2>Detected events</h2>
      {([true, false] as const).map((active) => (
        <section key={String(active)}>
          <h3>{active ? "Open events" : "Event history"}</h3>
          {alerts
            .filter((alert) => alert.active === active)
            .map((alert) => (
              <p key={alert.event.event_id} className={`holo-event ${alert.event.severity}`}>
                <button aria-pressed={selected === alert.event.event_id} onClick={() => choose(alert)}>
                  {formatLabel(alert.event.family)} · {formatLabel(alert.event.severity)} ·{" "}
                  {formatLabel(alert.event.lifecycle)} · {formatDurationUs(alert.event.detected_us)}
                </button>
              </p>
            ))}
          {!alerts.some((alert) => alert.active === active) && <p>—</p>}
        </section>
      ))}
      {event && (
        <section aria-label="Event evidence">
          <h3>{formatLabel(event.event.family)} evidence</h3>
          <p>
            {event.cylinders.length ? `Cylinder ${event.cylinders.join(", ")}` : formatLabel(event.part)}{" "}
            · {event.event.acknowledged ? "Acknowledged" : "Needs review"}
          </p>
          {!event.event.acknowledged && (
            <button disabled={ack.isPending} onClick={() => ack.mutate(event.event.event_id)}>
              Acknowledge event
            </button>
          )}
          {ack.error && <p role="alert">{ack.error.message}</p>}
          {event.diagnoses.map((diagnosis) => (
            <div className="holo-channel" key={diagnosis.family}>
              <strong>
                #{diagnosis.rank} {formatLabel(diagnosis.family)} ·{" "}
                {Math.round(diagnosis.probability * 100)}%
              </strong>
              {diagnosis.evidence.map((item, index) => (
                <p key={`${item.signal}-${index}`}>
                  {formatLabel(item.signal)} · {item.direction} · measured {item.measured ?? "—"} ·
                  expected {item.expected ?? "—"} · residual {item.residual ?? "—"} · trend{" "}
                  {item.trend ?? "—"} {item.unit} · {item.source} · confidence {item.confidence}
                </p>
              ))}
            </div>
          ))}
          {advisories
            .filter((item) => item.event_id === event.event.event_id)
            .map((item) => (
              <p key={item.advisory_id}>
                {item.recommendation} · {item.inspection} · {item.action}
              </p>
            ))}
        </section>
      )}
      <h3>Synthetic remaining useful life</h3>
      {!latestRul.size && <p>No estimate reported.</p>}
      {[...latestRul.values()].map((item) => (
        <p key={item.family}>
          <strong>{formatLabel(item.family)}</strong> ·{" "}
          {item.unavailable_reason
            ? rulReason[item.unavailable_reason]
            : item.median_seconds != null && item.lower_seconds != null && item.upper_seconds != null
              ? `${item.median_seconds.toFixed(1)} s (${item.lower_seconds.toFixed(1)}–${item.upper_seconds.toFixed(1)} s)`
              : "—"}
        </p>
      ))}
    </div>
  );
}
