/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Mission duration in microseconds.
 */
export type DurationUs = number;
/**
 * Engine configuration version.
 */
export type EngineConfigVersion = string;
/**
 * Fault schedule version.
 */
export type FaultScheduleVersion = string;
/**
 * Mission command profile.
 */
export type MissionProfile = "endurance" | "high_altitude" | "hot_weather" | "rapid_throttle";
/**
 * Deterministic random seed.
 */
export type Seed = number;

/**
 * Versioned deterministic mission input.
 */
export interface MissionConfig {
  duration_us: DurationUs;
  engine_config_version: EngineConfigVersion;
  fault_schedule_version: FaultScheduleVersion;
  profile: MissionProfile;
  seed: Seed;
}
