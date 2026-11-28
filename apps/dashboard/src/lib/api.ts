import type { AdvisoryList, ControlResult, EventList, HealthHistory, MissionList, MissionStatus, ModelMetadata, ReplayControl, ReplayList, ReplayProgress, ReplaySession, ReportList, ReportStatus, RulList, RuntimeMetadata, SystemStatus, TwinHistory } from "../types/generated";
import type { MissionProfile } from "../types/generated/Mission";
import type { ReplaySpeed } from "../types/generated/ReplayStart";
import type { ReportFormat } from "../types/generated/ReportRequest";

const base = "/api/v1";

/** Fetch and validate a typed JSON REST boundary response. */
export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${base}${path}`, signal === undefined ? {} : { signal });
  if (!response.ok) throw new Error(`API request failed (${response.status})`);
  return response.json() as Promise<T>;
}

/** Fetch the current system status. */
export const getSystemStatus = (signal?: AbortSignal): Promise<SystemStatus> => getJson("/system/status", signal);
/** Fetch bounded missions. */
export const getMissions = (signal?: AbortSignal): Promise<MissionList> => getJson("/missions?limit=50", signal);
/** Fetch current execution status for one mission. */
export const getMissionStatus = (missionId: string, signal?: AbortSignal): Promise<MissionStatus> => getJson(`/missions/${encodeURIComponent(missionId)}/status`, signal);
/** Start a deterministic synthetic mission. */
export async function startMission(profile: MissionProfile, faultScheduleVersion: string, transport: "simulator" | "socketcan" = "simulator", seconds = 180, seed = 42): Promise<ControlResult> {
  const response = await fetch(`${base}/missions/control`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({action:"start",transport,config:{profile,seed,duration_us:seconds * 1_000_000,engine_config_version:"baseline-v1",fault_schedule_version:faultScheduleVersion}})});
  if (!response.ok) throw new Error(`Mission start failed (${response.status})`);
  const result = await response.json() as ControlResult;
  if (!result.accepted) throw new Error(result.detail ?? "Mission control rejected");
  return result;
}
/** Stop the currently running synthetic mission. */
export async function stopMission(): Promise<ControlResult> {
  const response = await fetch(`${base}/missions/control`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({action:"stop"})});
  if (!response.ok) throw new Error(`Mission stop failed (${response.status})`);
  const result = await response.json() as ControlResult;
  if (!result.accepted) throw new Error(result.detail ?? "Mission control rejected");
  return result;
}
/** Fetch runtime metadata. */
export const getMetadata = (signal?: AbortSignal): Promise<RuntimeMetadata> => getJson("/metadata", signal);
/** Fetch latest health for one mission. */
export const getHealth = (missionId: string, signal?: AbortSignal): Promise<HealthHistory> => getJson(`/health/current?mission_id=${encodeURIComponent(missionId)}`, signal);
/** Fetch latest twin for one mission. */
export const getTwin = (missionId: string, signal?: AbortSignal): Promise<TwinHistory> => getJson(`/twin/current?mission_id=${encodeURIComponent(missionId)}`, signal);
/** Fetch detected runtime events; never simulator truth. */
export const getEvents = (missionId: string, signal?: AbortSignal): Promise<EventList> => getJson(`/analytics/events?mission_id=${encodeURIComponent(missionId)}`, signal);
/** Fetch reviewed evidence-linked advisories. */
export const getAdvisories = (missionId: string, signal?: AbortSignal): Promise<AdvisoryList> => getJson(`/analytics/advisories?mission_id=${encodeURIComponent(missionId)}`, signal);
/** Fetch synthetic RUL or precise suppression reasons. */
export const getRul = (missionId: string, signal?: AbortSignal): Promise<RulList> => getJson(`/analytics/rul?mission_id=${encodeURIComponent(missionId)}`, signal);
/** Fetch verified model and explanation availability. */
export const getModel = (signal?: AbortSignal): Promise<ModelMetadata> => getJson("/analytics/model", signal);
/** Acknowledge a detected event with immutable audit identity. */
export async function acknowledgeEvent(eventId: string, actor: string, note?: string): Promise<void> {
  const response = await fetch(`${base}/analytics/events/${encodeURIComponent(eventId)}/acknowledge`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({event_id:eventId,acknowledged_at:new Date().toISOString(),actor,note:note ?? null})});
  if (!response.ok) throw new Error(`Acknowledgement failed (${response.status})`);
}
/** List canonical replay sessions. */
export const getReplays = (signal?: AbortSignal): Promise<ReplayList> => getJson("/replays", signal);
/** Fetch current progress for one replay session. */
export const getReplayProgress = (replayId: string, signal?: AbortSignal): Promise<ReplayProgress> => getJson(`/replays/${encodeURIComponent(replayId)}`, signal);
/** Start a canonical replay for one mission. */
export async function startReplay(missionId: string, speed: ReplaySpeed): Promise<ReplaySession> {
  const response = await fetch(`${base}/replays`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({mission_id:missionId,speed})});
  if (!response.ok) throw new Error(`Replay start failed (${response.status})`);
  return response.json() as Promise<ReplaySession>;
}
/** Apply validated replay pause/resume/seek/speed control. */
export async function controlReplay(replayId: string, control: ReplayControl): Promise<ReplayProgress> {
  const response = await fetch(`${base}/replays/${encodeURIComponent(replayId)}/control`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(control)});
  if (!response.ok) throw new Error(`Replay control failed (${response.status})`);
  return response.json() as Promise<ReplayProgress>;
}
/** List deterministic mission reports. */
export const getReports = (signal?: AbortSignal): Promise<ReportList> => getJson("/reports", signal);
/** Generate canonical HTML and optional PDF. */
export async function requestReport(missionId: string, formats: ReportFormat[]): Promise<ReportStatus> {
  const response = await fetch(`${base}/reports`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({mission_id:missionId,formats})});
  if (!response.ok) throw new Error(`Report request failed (${response.status})`);
  return response.json() as Promise<ReportStatus>;
}
/** Return the safe API artifact URL. */
export const reportDownloadUrl = (reportId: string, format: ReportFormat): string => `${base}/reports/${encodeURIComponent(reportId)}/download/${format}`;
/** Toggle the advertised development-only logical outage. */
export async function setModelOutage(outage: boolean): Promise<ModelMetadata> {
  const response = await fetch(`${base}/analytics/model/circuit`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({outage})});
  if (!response.ok) throw new Error(`Model control failed (${response.status})`);
  return response.json() as Promise<ModelMetadata>;
}
