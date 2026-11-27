import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getMissions, getMissionStatus, startMission, stopMission } from "../lib/api";
import { formatDurationUs, formatLabel } from "../lib/format";
import { useLiveStore } from "../app/store";
import { ActionButton, StatusBadge } from "./ui";
import type { MissionProfile } from "../types/generated/Mission";

function faultLabel(version: string | undefined): string {
  if (!version || version === "library-v1") return "None selected";
  return formatLabel(version.replace("library-v1:", ""));
}

/** Persistent context and safe controls for the currently selected mission. */
export function MissionHeader(): React.JSX.Element {
  const client = useQueryClient();
  const connected = useLiveStore((state) => state.connected);
  const missions = useQuery({ queryKey: ["missions"], queryFn: ({ signal }) => getMissions(signal), retry: false, refetchInterval: 2_000 });
  const mission = missions.data?.items.at(-1);
  const status = useQuery({ queryKey: ["mission-status", mission?.mission_id], queryFn: ({ signal }) => getMissionStatus(mission?.mission_id ?? "", signal), enabled: mission !== undefined, retry: false, refetchInterval: 1_000 });
  const running = status.data?.state === "running";
  const refresh = (): void => {
    void client.invalidateQueries({ queryKey: ["missions"] });
    void client.invalidateQueries({ queryKey: ["mission-status"] });
  };
  const start = (): void => {
    const profile: MissionProfile = mission?.config.profile ?? "endurance";
    void startMission(profile, mission?.config.fault_schedule_version ?? "library-v1").then(refresh);
  };
  const stop = (): void => { void stopMission().then(refresh); };
  return <header className="mission-header">
    <div className="mission-context"><span className="section-eyebrow">ACTIVE MISSION</span><strong>{mission ? mission.mission_id : "No mission configured"}</strong><span className="mission-meta">{mission ? `${formatLabel(mission.config.profile)} · ${faultLabel(mission.config.fault_schedule_version)}` : "Configure a synthetic run to begin"}</span></div>
    <div className="mission-facts"><StatusBadge label={status.data?.state ? formatLabel(status.data.state) : "Ready"} tone={running ? "ok" : status.data?.state === "failed" ? "danger" : "neutral"} /><span className="mission-time">{formatDurationUs(status.data?.mission_time_us)}<small> mission time</small></span></div>
    <div className="mission-actions"><StatusBadge label={connected ? "Connected" : "Disconnected"} tone={connected ? "ok" : "danger"} />{running ? <ActionButton tone="danger" onClick={stop}>Stop mission</ActionButton> : <ActionButton onClick={start}>Start mission</ActionButton>}</div>
  </header>;
}

