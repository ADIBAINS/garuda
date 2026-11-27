/* Generated from canonical Pydantic contracts. Do not edit. */

export type Accepted = boolean;
export type Detail = string;
/**
 * Deterministic UUIDv5 mission identifier.
 */
export type MissionId = string;
/**
 * Mission-relative time in microseconds.
 */
export type MissionTimeUs = number;
/**
 * Current mission state.
 */
export type MissionState = "configured" | "running" | "stopped" | "completed" | "failed";

/**
 * Typed result of a local simulator control request.
 */
export interface ControlResult {
  accepted: Accepted;
  detail: Detail;
  status?: MissionStatus | null;
}
/**
 * Current mission execution status.
 */
export interface MissionStatus {
  mission_id: MissionId;
  mission_time_us: MissionTimeUs;
  state: MissionState;
}
