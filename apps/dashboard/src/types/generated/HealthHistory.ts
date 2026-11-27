/* Generated from canonical Pydantic contracts. Do not edit. */

export type Decimated = boolean;
/**
 * Bounded score from zero to 100.
 */
export type Combustion = number;
/**
 * Bounded score from zero to 100.
 */
export type Cooling = number;
/**
 * Bounded score from zero to 100.
 */
export type Electrical = number;
/**
 * Bounded score from zero to 100.
 */
export type FuelInjection = number;
/**
 * Bounded score from zero to 100.
 */
export type Lubrication = number;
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
 * Mission-relative analysis time.
 */
export type MissionTimeUs = number;
/**
 * Bounded score from zero to 100.
 */
export type Overall = number;
/**
 * Bounded score from zero to 100.
 */
export type SensorDataQuality = number;
/**
 * Bounded score from zero to 100.
 */
export type Vibration = number;
/**
 * @maxItems 2000
 */
export type Items = HealthSnapshot[];
export type MissionId1 = string;

/**
 * One-mission bounded health history.
 */
export interface HealthHistory {
  decimated?: Decimated;
  items: Items;
  mission_id: MissionId1;
}
/**
 * Exactly seven subsystem scores and conservative overall health.
 */
export interface HealthSnapshot {
  combustion: Combustion;
  cooling: Cooling;
  electrical: Electrical;
  fuel_injection: FuelInjection;
  lubrication: Lubrication;
  metadata: RecordMetadata;
  mission_id: MissionId;
  mission_time_us: MissionTimeUs;
  overall: Overall;
  sensor_data_quality: SensorDataQuality;
  vibration: Vibration;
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
