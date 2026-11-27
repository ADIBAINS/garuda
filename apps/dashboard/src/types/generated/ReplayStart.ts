/* Generated from canonical Pydantic contracts. Do not edit. */

export type MissionId = string;
/**
 * Canonical production replay speed multiplier.
 */
export type ReplaySpeed = 1 | 2 | 5 | 10;

/**
 * Create a replay for one owned mission.
 */
export interface ReplayStart {
  mission_id: MissionId;
  speed?: ReplaySpeed;
}
