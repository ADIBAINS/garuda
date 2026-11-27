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
 * UTC end time.
 */
export type EndedAt = string | null;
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
 * Deterministic UUIDv5 mission identifier.
 */
export type MissionId = string;
/**
 * Optional operator notes.
 */
export type OperatorNotes = string | null;
/**
 * UTC start time.
 */
export type StartedAt = string | null;
/**
 * @maxItems 100
 */
export type Items = Mission[];
export type Total = number;

/**
 * Bounded mission list response.
 */
export interface MissionList {
  items: Items;
  total: Total;
}
/**
 * Persisted mission metadata.
 */
export interface Mission {
  config: MissionConfig;
  ended_at?: EndedAt;
  metadata: RecordMetadata;
  mission_id: MissionId;
  operator_notes?: OperatorNotes;
  started_at?: StartedAt;
}
/**
 * Mission inputs.
 */
export interface MissionConfig {
  duration_us: DurationUs;
  engine_config_version: EngineConfigVersion;
  fault_schedule_version: FaultScheduleVersion;
  profile: MissionProfile;
  seed: Seed;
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
