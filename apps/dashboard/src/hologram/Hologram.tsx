import { useEffect, useMemo, useState } from "react";
import EngineScene, { type Selection } from "./EngineScene";
import { useQuery } from "@tanstack/react-query";
import { useLiveStore } from "../app/store";
import {
  getAdvisories,
  getEvents,
  getHealth,
  getMissionStatus,
  getMissions,
  getReplayProgress,
  getReplays,
  getModel,
  getRul,
  getSystemStatus,
  getTwin,
} from "../lib/api";
import { formatDurationUs, formatLabel } from "../lib/format";
import { channelCatalog, syntheticLimits } from "./catalog";
import {
  displayedValue,
  healthFields,
  projectScene,
  qualityLabel,
  scoreTone,
  vibrationChannels,
} from "./mapping";
import { useHologramStream } from "./streamStore";
import { Pyramid } from "./Pyramid";
import { PipelinePanel } from "./PipelinePanel";
import { Environment } from "./Environment";
import { EventPanel } from "./EventPanel";
import "./hologram.css";

export default function Hologram() {
  const [selection, setSelection] = useState<Selection>({ part: "vibration" });
  const [exploded, setExploded] = useState(false);
  const [low, setLow] = useState(false);
  const [sceneKey, setSceneKey] = useState(0);
  const reduced =
    typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [pyramid, setPyramid] = useState(false);
  const [engine, setEngine] = useState(true);
  const [pipeline, setPipeline] = useState(false);
  const [environment, setEnvironment] = useState(true);
  const connected = useLiveStore((state) => state.connected);
  const [snapshot, setSnapshot] = useState(useHologramStream.getState);
  useEffect(() => {
    const timer = setInterval(() => setSnapshot(useHologramStream.getState()), 200);
    return () => clearInterval(timer);
  }, []);
  const { frame: stream, replay: streamedReplay, revision, resyncing } = snapshot;
  const missions = useQuery({
    queryKey: ["missions"],
    queryFn: ({ signal }) => getMissions(signal),
    refetchInterval: 1500,
  });
  const replays = useQuery({
    queryKey: ["replays"],
    queryFn: ({ signal }) => getReplays(signal),
    refetchInterval: 1500,
  });
  const session =
    replays.data?.items.filter((item) => item.state === "running" || item.state === "paused").at(-1) ??
    replays.data?.items.find((item) => item.replay_id === streamedReplay?.replay_id);
  const replayId = session?.replay_id ?? "";
  const progress = useQuery({
    queryKey: ["replay-progress", replayId],
    queryFn: ({ signal }) => getReplayProgress(replayId, signal),
    enabled: Boolean(replayId),
    refetchInterval: 1000,
  });
  const playback = streamedReplay?.replay_id === replayId ? streamedReplay : progress.data;
  const latestMission = missions.data?.items.at(-1);
  const sessionActive = playback?.state === "running" || playback?.state === "paused";
  const [replayMode, setReplayMode] = useState<"auto" | "live">("auto");
  const activeReplay =
    replayMode === "auto" &&
    (sessionActive || Boolean(playback && session?.mission_id === latestMission?.mission_id));
  const mission = activeReplay
    ? missions.data?.items.find((item) => item.mission_id === playback?.mission_id)
    : (missions.data?.items.find((item) => item.mission_id === stream?.twin.mission_id) ??
      missions.data?.items.at(-1));
  const id = mission?.mission_id ?? "";
  const status = useQuery({
    queryKey: ["mission-status", id],
    queryFn: ({ signal }) => getMissionStatus(id, signal),
    enabled: Boolean(id),
    refetchInterval: 1500,
  });
  const current = useQuery({
    queryKey: ["twin", id],
    queryFn: ({ signal }) => getTwin(id, signal),
    enabled: Boolean(id),
  });
  const health = useQuery({
    queryKey: ["health", id],
    queryFn: ({ signal }) => getHealth(id, signal),
    enabled: Boolean(id),
  });
  const events = useQuery({
    queryKey: ["events", id],
    queryFn: ({ signal }) => getEvents(id, signal),
    enabled: Boolean(id),
    refetchInterval: 1500,
  });
  const advisories = useQuery({
    queryKey: ["advisories", id],
    queryFn: ({ signal }) => getAdvisories(id, signal),
    enabled: Boolean(id),
    refetchInterval: 2000,
  });
  const rul = useQuery({
    queryKey: ["rul", id],
    queryFn: ({ signal }) => getRul(id, signal),
    enabled: Boolean(id),
    refetchInterval: 2000,
  });
  const system = useQuery({
    queryKey: ["system"],
    queryFn: ({ signal }) => getSystemStatus(signal),
    refetchInterval: 1500,
  });
  const model = useQuery({
    queryKey: ["model"],
    queryFn: ({ signal }) => getModel(signal),
    refetchInterval: 1500,
  });
  const replayTwin = stream?.twin.mission_id === id && stream.twin.metadata.source === "replay";
  const replayUnavailable = activeReplay && !replayTwin;

  const scores = replayUnavailable
    ? undefined
    : !resyncing && stream?.health?.mission_id === id
      ? stream.health
      : activeReplay
        ? undefined
        : health.data?.items.at(-1);
  const twin = replayUnavailable
    ? undefined
    : !resyncing && stream?.twin.mission_id === id && activeReplay === replayTwin
      ? stream.twin
      : current.data?.items.at(-1);

  const projection = useMemo(
    () =>
      projectScene(
        mission?.config,
        twin,
        scores,
        activeReplay
          ? []
          : (events.data?.items.filter((event) => !twin || event.detected_us <= twin.mission_time_us) ??
              []),
      ),
    [mission?.config, twin, scores, activeReplay, events.data],
  );
  const alerts = projection.visual.alerts;
  const scene = {
    mission: replayUnavailable || resyncing ? "" : id,
    twin,
    health: scores,
    selection,
    alerts,
    exploded,
    low,
    reduced,
    onSelect: setSelection,
  };
  if (pyramid)
    return (
      <Pyramid
        scene={scene}
        close={() => {
          if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
          setPyramid(false);
        }}
      />
    );
  return (
    <section className="holo">
      <header className="holo-heading">
        <div>
          <small>GARUDA / DIGITAL TWIN</small>
          <h1>Engine hologram</h1>
        </div>
        <a href="#mission">Mission control</a>
        <a href="#replay">Replay and reports</a>
      </header>
      <div className="holo-status">
        <strong>SIMULATED DATA · not flight certified</strong>
        <span>{mission ? formatLabel(projection.label ?? mission.config.profile) : "No mission"}</span>
        <span>{activeReplay || twin?.metadata.source === "replay" ? "REPLAY" : "LIVE"}</span>
        <span>{formatDurationUs(activeReplay ? playback?.mission_time_us : twin?.mission_time_us)}</span>
        <span>
          {connected
            ? "Connected"
            : twin
              ? "Disconnected · last frame stale"
              : "Connecting / disconnected"}
        </span>
        <span>Overall {scores?.overall.toFixed(1) ?? "—"}</span>
        <span>{model.data ? (model.data.rule_only ? "RULE ONLY" : "ML + rules") : "Analytics —"}</span>
        {system.data?.persistence?.database_available === false && (
          <span title={system.data.persistence.last_error ?? undefined}>Database degraded</span>
        )}
      </div>
      {resyncing && current.isFetching && <p role="status">Resynchronizing from API</p>}
      <p className="holo-note">
        {formatLabel((activeReplay ? playback?.state : status.data?.state) ?? "awaiting data")}
        {activeReplay && playback
          ? ` · ${playback.speed}× · ${playback.frames_replayed} replayed frames`
          : ""}
      </p>
      {replayUnavailable && (
        <p role="status">
          Replay progress is available. This API does not expose replay twin, health, or event snapshots.
        </p>
      )}
      {playback && (
        <button
          className="holo-mode"
          onClick={() => setReplayMode((value) => (value === "live" ? "auto" : "live"))}
        >
          {replayMode === "live" ? "Follow replay" : "View live recording"}
        </button>
      )}
      {(engine || pipeline) && (
        <div className="holo-stage">
          <EngineScene
            key={`${id}-${revision}-${sceneKey}-${pipeline}`}
            mission={scene.mission}
            pipeline={pipeline}
            system={system.data}
            twin={twin}
            health={scores}
            selection={selection}
            alerts={alerts}
            exploded={exploded}
            low={low}
            reduced={reduced}
            onSelect={setSelection}
          />
          <div className="holo-stage-label">{pipeline ? "SYSTEM PIPELINE" : "BOXER-4 · SCHEMATIC"}</div>
        </div>
      )}
      <div className="holo-actions">
        <button
          onClick={() => {
            setSelection({ part: "vibration" });
            setSceneKey((key) => key + 1);
          }}
        >
          Full engine / reset
        </button>
        <button aria-pressed={exploded} onClick={() => setExploded((value) => !value)}>
          Exploded view
        </button>
        <button onClick={() => setPyramid(true)}>Pyramid mode</button>
        <button aria-pressed={low} onClick={() => setLow((value) => !value)}>
          Low quality
        </button>
        {([1, 2, 3, 4] as const).map((cylinder) => (
          <button
            key={cylinder}
            aria-pressed={selection.cylinder === cylinder}
            onClick={() => setSelection({ part: "cooling", cylinder })}
          >
            Cylinder {cylinder}
          </button>
        ))}
      </div>
      <div className="holo-actions">
        <button aria-pressed={engine} onClick={() => setEngine((value) => !value)}>
          Engine layer
        </button>
        <button aria-pressed={pipeline} onClick={() => setPipeline((value) => !value)}>
          System pipeline
        </button>
        <button aria-pressed={environment} onClick={() => setEnvironment((value) => !value)}>
          Environment layer
        </button>
      </div>
      {pipeline && <PipelinePanel system={system.data} />}
      {environment && (
        <Environment
          twin={twin}
          trail={!replayUnavailable && stream?.twin.mission_id === id ? stream.trail : []}
          duration={mission?.config.duration_us}
        />
      )}
      <p className="holo-note">
        Drag to orbit · scroll to zoom · right-drag to pan. Crank motion is illustrative and slowed 60×.
      </p>
      <div className="holo-scores">
        {healthFields.map((field) => (
          <button
            key={field}
            type="button"
            data-tone={scoreTone(scores?.[field])}
            onClick={() => setSelection({ part: field })}
          >
            {formatLabel(field)} <strong>{scores?.[field].toFixed(1) ?? "—"}</strong>
          </button>
        ))}
      </div>
      <EventPanel
        key={`${id}-${revision}-${activeReplay}`}
        alerts={alerts}
        advisories={activeReplay ? [] : (advisories.data?.items ?? [])}
        rul={activeReplay ? [] : (rul.data?.items ?? [])}
        select={setSelection}
        refresh={() => {
          void events.refetch();
        }}
      />
      <div className="holo-panel">
        <h2>
          Inspect {formatLabel(selection.part)} {selection.cylinder ?? ""}
        </h2>
        {selection.part === "vibration" && (
          <div className="holo-spectrum" aria-label="Reported vibration spectrum">
            {vibrationChannels.map((name) => {
              const value = displayedValue(twin?.channels.find((item) => item.channel === name));
              return (
                <div key={name}>
                  <span>{formatLabel(name)}</span>
                  {value !== null && (
                    <meter aria-label={formatLabel(name)} min={0} max={30} value={value} />
                  )}
                  <strong>{value ?? "—"} m/s²</strong>
                </div>
              );
            })}
          </div>
        )}
        {projection.visual.channels
          .filter(
            (item) =>
              item.anchor[0] === selection.part &&
              (!selection.cylinder || item.anchor[2] === selection.cylinder),
          )
          .map(({ name, state }) => (
            <article className="holo-channel" key={name}>
              <strong>
                {formatLabel(name)} · {channelCatalog[name].unit}
              </strong>
              {name in syntheticLimits && (
                <small className="holo-limit">
                  Synthetic limit ·{" "}
                  {Object.entries(syntheticLimits[name as keyof typeof syntheticLimits])
                    .filter(([key]) => key !== "unit")
                    .map(([key, value]) => `${formatLabel(key)} ${value}`)
                    .join(" · ")}
                </small>
              )}
              <span>{qualityLabel[state?.quality ?? "unavailable"]}</span>
              <dl>
                {Object.entries({
                  Measured: displayedValue(state),
                  Expected: state?.expected,
                  Residual: state?.residual,
                  "Normalized residual": state?.normalized_residual,
                  Filtered: state?.filtered,
                  Trend: state?.trend,
                  "Freshness (µs)": state?.freshness_us,
                  Confidence: state?.confidence,
                  Estimated: state && (state.is_estimated ? "Yes" : "No"),
                }).map(([label, value]) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>{value ?? "—"}</dd>
                  </div>
                ))}
              </dl>
            </article>
          ))}
      </div>
      <div className="holo-panel">
        <h2>Channel diagnostics</h2>
        {(missions.isError ||
          current.isError ||
          health.isError ||
          events.isError ||
          advisories.isError ||
          rul.isError ||
          model.isError) && <p role="alert">API unavailable</p>}
        <table>
          <thead>
            <tr>
              <th>Channel</th>
              <th>Subsystem</th>
              <th>Measured</th>
              <th>Quality</th>
            </tr>
          </thead>
          <tbody>
            {projection.visual.channels.map(({ name, anchor, state }) => (
              <tr key={name}>
                <th scope="row">{formatLabel(name)}</th>
                <td>{formatLabel(anchor[0])}</td>
                <td>
                  {displayedValue(state) ?? "—"} <small>{channelCatalog[name].unit}</small>
                </td>
                <td>{qualityLabel[state?.quality ?? "unavailable"]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
