/* Generated from canonical Pydantic contracts. Do not edit. */

export type MissionId = string;
export type ReplayId = string;
export type Source = string;
/**
 * Canonical production replay speed multiplier.
 */
export type ReplaySpeed = 1 | 2 | 5 | 10;
/**
 * Replay lifecycle state.
 */
export type ReplayState = "created" | "running" | "paused" | "stopped" | "completed" | "failed";
export type Synthetic = boolean;
/**
 * @maxItems 100
 */
export type Items = ReplaySession[];
export type Total = number;

/**
 * Bounded replay session listing.
 */
export interface ReplayList {
  items: Items;
  total: Total;
}
/**
 * Replay provenance and state.
 */
export interface ReplaySession {
  mission_id: MissionId;
  replay_id: ReplayId;
  source?: Source;
  speed: ReplaySpeed;
  state: ReplayState;
  synthetic?: Synthetic;
}
