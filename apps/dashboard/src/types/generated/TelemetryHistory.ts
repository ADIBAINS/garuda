/* Generated from canonical Pydantic contracts. Do not edit. */

export type Channel = string;
export type Decimated = boolean;
/**
 * CAN extended identifier.
 */
export type CanId = number;
/**
 * Stable channel name.
 */
export type Channel1 = string;
/**
 * Configuration version.
 */
export type ConfigVersion = string;
/**
 * UTC-aware ingest timestamp.
 */
export type IngestTimestamp = string;
/**
 * Model version when applicable.
 */
export type ModelVersion = string | null;
/**
 * Contract schema version.
 */
export type SchemaVersion = string;
/**
 * Monotonic source sequence.
 */
export type Sequence = number;
/**
 * Record origin.
 */
export type SourceKind = "simulator" | "live_can" | "replay" | "rule" | "model";
/**
 * UTC-aware source timestamp.
 */
export type SourceTimestamp = string;
/**
 * Whether this record contains synthetic data.
 */
export type Synthetic = boolean;
/**
 * Owning mission.
 */
export type MissionId = string;
/**
 * Mission-relative timestamp.
 */
export type MissionTimeUs = number;
/**
 * Sample quality.
 */
export type Quality = "good" | "estimated" | "stale" | "unavailable" | "invalid";
/**
 * Canonical SI unit.
 */
export type Unit = "1" | "rpm" | "K" | "Pa" | "kg/s" | "m/s²" | "V" | "A" | "m" | "s" | "rad";
/**
 * Canonical SI value.
 */
export type Value = number;
/**
 * @maxItems 2000
 */
export type Items = TelemetrySample[];
export type MissionId1 = string;

/**
 * One-mission bounded telemetry history.
 */
export interface TelemetryHistory {
  channel: Channel;
  decimated?: Decimated;
  items: Items;
  mission_id: MissionId1;
}
/**
 * A decoded canonical telemetry sample.
 */
export interface TelemetrySample {
  can_id: CanId;
  channel: Channel1;
  metadata: RecordMetadata;
  mission_id: MissionId;
  mission_time_us: MissionTimeUs;
  quality: Quality;
  unit: Unit;
  value: Value;
}
/**
 * Record provenance.
 */
export interface RecordMetadata {
  config_version: ConfigVersion;
  ingest_timestamp: IngestTimestamp;
  model_version?: ModelVersion;
  schema_version: SchemaVersion;
  sequence: Sequence;
  source: SourceKind;
  source_timestamp: SourceTimestamp;
  synthetic?: Synthetic;
}
