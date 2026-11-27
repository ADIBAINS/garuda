/* Generated from canonical Pydantic contracts. Do not edit. */

export type Confidence = number | null;
/**
 * Exactly seven public synthetic fault families.
 */
export type FaultFamily =
  | "misfire"
  | "injector_abnormality"
  | "cooling_degradation"
  | "lubrication_issue"
  | "sensor_failure"
  | "combustion_instability"
  | "abnormal_vibration";
export type LowerSeconds = number | null;
export type MedianSeconds = number | null;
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
export type MissionId = string;
export type ModelVersion1 = string;
/**
 * Explicit reason an estimate is suppressed.
 */
export type RulUnavailableReason =
  "insufficient_history" | "non_monotonic" | "poor_fit" | "outside_horizon" | "ml_unavailable" | "channels_unavailable";
export type UpperSeconds = number | null;
/**
 * @maxItems 500
 */
export type Items = RulEstimate[];
export type MissionId1 = string;

/**
 * Bounded synthetic RUL history.
 */
export interface RulList {
  items: Items;
  mission_id: MissionId1;
}
/**
 * Simulation-calibrated RUL estimate or explicit suppression.
 */
export interface RulEstimate {
  confidence?: Confidence;
  family: FaultFamily;
  lower_seconds?: LowerSeconds;
  median_seconds?: MedianSeconds;
  metadata: RecordMetadata;
  mission_id: MissionId;
  model_version: ModelVersion1;
  unavailable_reason?: RulUnavailableReason | null;
  upper_seconds?: UpperSeconds;
}
/**
 * Version and provenance metadata present at public boundaries.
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
