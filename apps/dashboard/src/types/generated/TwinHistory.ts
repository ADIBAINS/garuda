/* Generated from canonical Pydantic contracts. Do not edit. */

export type Decimated = boolean;
/**
 * Stable channel name.
 */
export type Channel = string;
/**
 * State confidence.
 */
export type Confidence = number;
/**
 * Physics-expected value.
 */
export type Expected = number;
/**
 * Robust filtered estimate.
 */
export type Filtered = number | null;
/**
 * Age in microseconds.
 */
export type FreshnessUs = number;
/**
 * Whether filtered state relies on estimation.
 */
export type IsEstimated = boolean;
/**
 * Original measurement.
 */
export type Measured = number | null;
/**
 * Residual divided by healthy scale.
 */
export type NormalizedResidual = number | null;
/**
 * Current quality.
 */
export type Quality = "good" | "estimated" | "stale" | "unavailable" | "invalid";
/**
 * Measured minus expected.
 */
export type Residual = number | null;
/**
 * Recent change rate in SI units per second.
 */
export type Trend = number | null;
/**
 * Canonical SI unit.
 */
export type Unit = "1" | "rpm" | "K" | "Pa" | "kg/s" | "m/s²" | "V" | "A" | "m" | "s" | "rad";
/**
 * Channel states.
 */
export type Channels = ChannelState[];
/**
 * Available channel count.
 */
export type AvailableChannels = number;
/**
 * Overall confidence.
 */
export type Overall = number;
/**
 * Configured channel count.
 */
export type TotalChannels = number;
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
 * Subsystem confidence.
 */
export type Confidence1 = number;
/**
 * Whether subsystem state is degraded.
 */
export type Degraded = boolean;
/**
 * Subsystem name.
 */
export type Name = string;
/**
 * Subsystem states.
 */
export type Subsystems = SubsystemState[];
/**
 * @maxItems 2000
 */
export type Items = TwinSnapshot[];
export type MissionId1 = string;

/**
 * One-mission bounded twin snapshot history.
 */
export interface TwinHistory {
  decimated?: Decimated;
  items: Items;
  mission_id: MissionId1;
}
/**
 * Twin state at one deterministic analysis tick.
 */
export interface TwinSnapshot {
  channels: Channels;
  confidence: TwinConfidence;
  metadata: RecordMetadata;
  mission_id: MissionId;
  mission_time_us: MissionTimeUs;
  subsystems: Subsystems;
}
/**
 * Synchronized measured and expected channel state.
 */
export interface ChannelState {
  channel: Channel;
  confidence: Confidence;
  expected: Expected;
  filtered?: Filtered;
  freshness_us: FreshnessUs;
  is_estimated: IsEstimated;
  measured?: Measured;
  normalized_residual?: NormalizedResidual;
  quality: Quality;
  residual?: Residual;
  trend?: Trend;
  unit: Unit;
}
/**
 * Aggregate confidence.
 */
export interface TwinConfidence {
  available_channels: AvailableChannels;
  overall: Overall;
  total_channels: TotalChannels;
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
/**
 * Named subsystem state and confidence.
 */
export interface SubsystemState {
  confidence: Confidence1;
  degraded: Degraded;
  name: Name;
}
