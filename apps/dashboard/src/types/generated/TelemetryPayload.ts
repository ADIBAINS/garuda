/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Stable channel name.
 */
export type Channel = string;
/**
 * Latest canonical value.
 */
export type Latest = number;
/**
 * Window maximum.
 */
export type Maximum = number;
/**
 * Window arithmetic mean.
 */
export type Mean = number;
/**
 * Window minimum.
 */
export type Minimum = number;
/**
 * Owning mission.
 */
export type MissionId = string;
/**
 * Samples represented.
 */
export type Samples = number;
export type Type = "telemetry";

/**
 * Telemetry stream payload.
 */
export interface TelemetryPayload {
  data: TelemetrySummary;
  type?: Type;
}
/**
 * Bounded summary of recent channel telemetry.
 */
export interface TelemetrySummary {
  channel: Channel;
  latest: Latest;
  maximum: Maximum;
  mean: Mean;
  minimum: Minimum;
  mission_id: MissionId;
  samples: Samples;
}
