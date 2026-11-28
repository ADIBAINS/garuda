/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Requested mission action.
 */
export type Action = string;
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
export type Transport = "simulator" | "socketcan" | "capture";

/**
 * Validated mission start or stop command.
 */
export interface MissionControl {
  action: Action;
  /**
   * Required configuration for start.
   */
  config?: MissionConfig | null;
  transport?: Transport;
}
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
