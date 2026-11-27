/* Generated from canonical Pydantic contracts. Do not edit. */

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
 * Current mission execution status.
 */
export interface MissionStatus {
  mission_id: MissionId;
  mission_time_us: MissionTimeUs;
  state: MissionState;
}
