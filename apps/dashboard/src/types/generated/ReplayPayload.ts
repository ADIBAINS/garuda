/* Generated from canonical Pydantic contracts. Do not edit. */

export type FramesReplayed = number;
export type MissionId = string;
export type MissionTimeUs = number;
export type ReplayId = string;
/**
 * Canonical production replay speed multiplier.
 */
export type ReplaySpeed = 1 | 2 | 5 | 10;
/**
 * Replay lifecycle state.
 */
export type ReplayState = "created" | "running" | "paused" | "stopped" | "completed" | "failed";
export type TotalTimeUs = number;
export type Type = "replay";

/**
 * Replay-progress stream payload.
 */
export interface ReplayPayload {
  data: ReplayProgress;
  type?: Type;
}
/**
 * Current deterministic replay progress.
 */
export interface ReplayProgress {
  frames_replayed: FramesReplayed;
  mission_id: MissionId;
  mission_time_us: MissionTimeUs;
  replay_id: ReplayId;
  speed: ReplaySpeed;
  state: ReplayState;
  total_time_us: TotalTimeUs;
}
