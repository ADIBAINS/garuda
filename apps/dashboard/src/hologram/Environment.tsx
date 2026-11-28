import { useEffect, useRef } from "react";
import type { TwinSnapshot } from "../types/generated/TwinSnapshot";
import { formatDurationUs, formatLabel } from "../lib/format";
import { channelCatalog } from "./catalog";
import { displayedValue } from "./mapping";
import type { Channel } from "./mapping";

type Sample = Pick<TwinSnapshot, "mission_time_us" | "channels">;
const view = { rpm: [650, 2700], throttle: [0, 1], load: [0, 1.2], altitude: [-500, 5000] } as const;
const series = ["throttle", "load", "rpm"] as const;

export function Environment({
  twin,
  trail,
  duration,
}: {
  twin: TwinSnapshot | undefined;
  trail: readonly Sample[];
  duration: number | undefined;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const channel = (name: Channel) =>
    displayedValue(twin?.channels.find((item) => item.channel === name));
  const altitude = channel("altitude");
  const time = twin?.mission_time_us;
  useEffect(() => {
    const context = canvas.current?.getContext("2d");
    if (!context) return;
    context.clearRect(0, 0, 620, 105);
    context.fillStyle = "#1c3341";
    for (let row = 0; row < 3; row += 1) context.fillRect(0, row * 35 + 34, 620, 1);
    const end = time ?? 0;
    const start = Math.max(0, end - 24_000_000);
    series.forEach((name, index) => {
      const [min, max] = view[name];
      context.strokeStyle = ["#70edf1", "#a49cff", "#bdf8c4"][index] ?? "#fff";
      context.lineWidth = 2;
      context.beginPath();
      let drawing = false;
      for (const sample of trail) {
        if (sample.mission_time_us < start || sample.mission_time_us > end) continue;
        const value = displayedValue(sample.channels.find((item) => item.channel === name));
        if (value === null) {
          drawing = false;
          continue;
        }
        const x = ((sample.mission_time_us - start) / 24_000_000) * 620;
        const fraction = Math.max(0, Math.min(1, (value - min) / (max - min)));
        const y = index * 35 + 30 - 25 * fraction;
        if (drawing) context.lineTo(x, y);
        else context.moveTo(x, y);
        drawing = true;
      }
      context.stroke();
    });
  }, [time, trail]);
  return (
    <section className="holo-panel holo-environment">
      <h2>Mission environment</h2>
      <div className="holo-readouts">
        {(["altitude", "ambient_temperature", "ambient_pressure"] as const).map((name) => (
          <div key={name}>
            <small>{formatLabel(name)}</small>
            <strong>
              {channel(name) ?? "—"} <small>{channelCatalog[name].unit}</small>
            </strong>
          </div>
        ))}
      </div>
      <div className="holo-ladder">
        <span>−500 m</span>
        <meter
          aria-label="Altitude viewing window"
          min={view.altitude[0]}
          max={view.altitude[1]}
          value={altitude ?? view.altitude[0]}
          hidden={altitude === null}
        />
        <span>5,000 m</span>
      </div>
      <div className="holo-readouts">
        {series.map((name) => (
          <div key={name}>
            <small>{formatLabel(name)}</small>
            <strong>{channel(name) ?? "—"}</strong>
          </div>
        ))}
      </div>
      <canvas
        ref={canvas}
        width={620}
        height={105}
        aria-label="Throttle, load and RPM over the last 24 mission seconds"
      />
      <p className="holo-note">
        Trails show up to 24 seconds of received mission time. Gauge windows are fixed.
      </p>
      {duration && time !== undefined ? (
        <progress aria-label="Mission timeline" max={duration} value={Math.min(duration, time)} />
      ) : null}
      <p>
        {formatDurationUs(time)} / {formatDurationUs(duration)}
      </p>
    </section>
  );
}
