/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Timezone-aware UTC timestamp.
 */
export type EmittedAt = string;
export type MissionId = string | null;
export type Payload =
  TelemetryPayload | TwinPayload | HealthPayload | EventPayload | ReplayPayload | SystemPayload | ResyncRequired;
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
export type MissionId1 = string;
/**
 * Samples represented.
 */
export type Samples = number;
export type Type = "telemetry";
/**
 * Stable channel name.
 */
export type Channel1 = string;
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
export type MissionId2 = string;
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
export type Type1 = "twin";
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
 * Owning mission.
 */
export type MissionId3 = string;
/**
 * Mission-relative analysis time.
 */
export type MissionTimeUs1 = number;
/**
 * Bounded score from zero to 100.
 */
export type Overall1 = number;
/**
 * Bounded score from zero to 100.
 */
export type SensorDataQuality = number;
/**
 * Bounded score from zero to 100.
 */
export type Vibration = number;
export type Type2 = "health";
export type Acknowledged = boolean;
export type DetectedUs = number;
/**
 * @maxItems 7
 */
export type Diagnoses =
  | []
  | [RankedDiagnosis]
  | [RankedDiagnosis, RankedDiagnosis]
  | [RankedDiagnosis, RankedDiagnosis, RankedDiagnosis]
  | [RankedDiagnosis, RankedDiagnosis, RankedDiagnosis, RankedDiagnosis]
  | [RankedDiagnosis, RankedDiagnosis, RankedDiagnosis, RankedDiagnosis, RankedDiagnosis]
  | [RankedDiagnosis, RankedDiagnosis, RankedDiagnosis, RankedDiagnosis, RankedDiagnosis, RankedDiagnosis]
  | [
      RankedDiagnosis,
      RankedDiagnosis,
      RankedDiagnosis,
      RankedDiagnosis,
      RankedDiagnosis,
      RankedDiagnosis,
      RankedDiagnosis
    ];
/**
 * Top evidence signals.
 *
 * @maxItems 5
 */
export type Evidence =
  | []
  | [Evidence1]
  | [Evidence1, Evidence1]
  | [Evidence1, Evidence1, Evidence1]
  | [Evidence1, Evidence1, Evidence1, Evidence1]
  | [Evidence1, Evidence1, Evidence1, Evidence1, Evidence1];
/**
 * Evidence confidence.
 */
export type Confidence2 = number;
/**
 * Evidence direction.
 */
export type Direction = string;
/**
 * Expected value.
 */
export type Expected1 = number | null;
/**
 * Measured value.
 */
export type Measured1 = number | null;
/**
 * Residual value.
 */
export type Residual1 = number | null;
/**
 * Contributing signal.
 */
export type Signal = string;
/**
 * Rule, physics, or model evidence source.
 */
export type Source = string;
/**
 * Trend value.
 */
export type Trend1 = number | null;
/**
 * Canonical SI unit.
 */
export type Unit1 = "1" | "rpm" | "K" | "Pa" | "kg/s" | "m/s²" | "V" | "A" | "m" | "s" | "rad";
/**
 * Candidate fault family.
 */
export type FaultFamily =
  | "misfire"
  | "injector_abnormality"
  | "cooling_degradation"
  | "lubrication_issue"
  | "sensor_failure"
  | "combustion_instability"
  | "abnormal_vibration";
/**
 * Calibrated synthetic probability.
 */
export type Probability = number;
/**
 * One-based rank.
 */
export type Rank = number;
export type EventId = string;
/**
 * Exactly seven public synthetic fault families.
 */
export type FaultFamily1 =
  | "misfire"
  | "injector_abnormality"
  | "cooling_degradation"
  | "lubrication_issue"
  | "sensor_failure"
  | "combustion_instability"
  | "abnormal_vibration";
/**
 * Fault-event lifecycle state.
 */
export type Lifecycle = "normal" | "watch" | "warning" | "critical" | "recovering" | "resolved";
export type MissionId4 = string;
export type OnsetUs = number;
/**
 * Probability from zero to one.
 */
export type Probability1 = number;
/**
 * Operational severity classification.
 */
export type Severity = "info" | "watch" | "warning" | "critical";
export type Type3 = "event";
export type FramesReplayed = number;
export type MissionId5 = string;
export type MissionTimeUs2 = number;
export type ReplayId = string;
/**
 * Canonical production replay speed multiplier.
 */
export type ReplaySpeed = 1 | 2 | 5 | 10;
/**
 * Replay lifecycle state.
 */
export type ReplayState = "created" | "running" | "paused" | "stopped" | "completed" | "failed";
export type TotalTimeUs = number;
export type Type4 = "replay";
export type Duplicate = number;
export type Late = number;
export type Persisted = number;
export type Produced = number;
export type Quarantined = number;
export type Received = number;
export type Reordered = number;
export type Replayed = number;
export type StreamFailed = number;
export type Streamed = number;
export type Valid = number;
export type Active = boolean;
export type PersistenceSpooling = boolean;
export type Reason = string | null;
export type RulAvailable = boolean;
export type RuleOnly = boolean;
export type Ready = boolean;
export type Service = string;
/**
 * Service health state.
 */
export type ServiceState = "healthy" | "degraded" | "unavailable";
export type Synthetic1 = boolean;
export type BacklogBatches = number;
/**
 * External dependency circuit state.
 */
export type CircuitState = "closed" | "open" | "recovering";
export type DatabaseAvailable = boolean;
export type DrainedBatches = number;
export type FailedWrites = number;
export type InputPaused = boolean;
export type LastError = string | null;
export type Reconciled = boolean;
export type SpoolBytes = number;
export type SpoolCapBytes = number;
export type SpoolWarning = boolean;
export type SpooledBatches = number;
export type StreamBacklog = number;
export type Component = string;
export type Sha256 = string | null;
export type Version = string;
export type Versions = ComponentVersion[];
export type Type5 = "system";
export type OldestAvailableSequence = number;
export type Type6 = "resync_required";
export type StreamSequence = number;

/**
 * Monotonically sequence-numbered WebSocket message.
 */
export interface StreamEnvelope {
  emitted_at: EmittedAt;
  mission_id?: MissionId;
  payload: Payload;
  stream_sequence: StreamSequence;
}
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
  mission_id: MissionId1;
  samples: Samples;
}
/**
 * Twin stream payload.
 */
export interface TwinPayload {
  data: TwinSnapshot;
  type?: Type1;
}
/**
 * Twin state at one deterministic analysis tick.
 */
export interface TwinSnapshot {
  channels: Channels;
  confidence: TwinConfidence;
  metadata: RecordMetadata;
  mission_id: MissionId2;
  mission_time_us: MissionTimeUs;
  subsystems: Subsystems;
}
/**
 * Synchronized measured and expected channel state.
 */
export interface ChannelState {
  channel: Channel1;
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
/**
 * Named subsystem state and confidence.
 */
export interface SubsystemState {
  confidence: Confidence1;
  degraded: Degraded;
  name: Name;
}
/**
 * Health stream payload.
 */
export interface HealthPayload {
  data: HealthSnapshot;
  type?: Type2;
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
  metadata: RecordMetadata1;
  mission_id: MissionId3;
  mission_time_us: MissionTimeUs1;
  overall: Overall1;
  sensor_data_quality: SensorDataQuality;
  vibration: Vibration;
}
/**
 * Version and provenance metadata present at public boundaries.
 */
export interface RecordMetadata1 {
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
 * Fault-event stream payload.
 */
export interface EventPayload {
  data: FaultEvent;
  type?: Type3;
}
/**
 * Detected synthetic fault lifecycle event.
 */
export interface FaultEvent {
  acknowledged?: Acknowledged;
  detected_us: DetectedUs;
  diagnoses: Diagnoses;
  event_id: EventId;
  family: FaultFamily1;
  lifecycle: Lifecycle;
  metadata: RecordMetadata2;
  mission_id: MissionId4;
  onset_us: OnsetUs;
  probability: Probability1;
  severity: Severity;
}
/**
 * One ranked diagnostic candidate.
 */
export interface RankedDiagnosis {
  evidence: Evidence;
  family: FaultFamily;
  probability: Probability;
  rank: Rank;
}
/**
 * Human-readable signal evidence for diagnosis.
 */
export interface Evidence1 {
  confidence: Confidence2;
  direction: Direction;
  expected?: Expected1;
  measured?: Measured1;
  residual?: Residual1;
  signal: Signal;
  source: Source;
  trend?: Trend1;
  unit: Unit1;
}
/**
 * Version and provenance metadata present at public boundaries.
 */
export interface RecordMetadata2 {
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
 * Replay-progress stream payload.
 */
export interface ReplayPayload {
  data: ReplayProgress;
  type?: Type4;
}
/**
 * Current deterministic replay progress.
 */
export interface ReplayProgress {
  frames_replayed: FramesReplayed;
  mission_id: MissionId5;
  mission_time_us: MissionTimeUs2;
  replay_id: ReplayId;
  speed: ReplaySpeed;
  state: ReplayState;
  total_time_us: TotalTimeUs;
}
/**
 * System-status stream payload.
 */
export interface SystemPayload {
  data: SystemStatus;
  type?: Type5;
}
/**
 * Consolidated versions, counters, resources, and degradation state.
 */
export interface SystemStatus {
  counters: FrameCounters;
  degraded: DegradedMode;
  health: SystemHealth;
  persistence?: PersistenceStatus;
  versions: Versions;
}
/**
 * Auditable end-to-end frame counters.
 */
export interface FrameCounters {
  duplicate?: Duplicate;
  late?: Late;
  persisted?: Persisted;
  produced?: Produced;
  quarantined?: Quarantined;
  received?: Received;
  reordered?: Reordered;
  replayed?: Replayed;
  stream_failed?: StreamFailed;
  streamed?: Streamed;
  valid?: Valid;
}
/**
 * Visible degraded operating state.
 */
export interface DegradedMode {
  active: Active;
  persistence_spooling?: PersistenceSpooling;
  reason?: Reason;
  rul_available?: RulAvailable;
  rule_only?: RuleOnly;
}
/**
 * Liveness and readiness response.
 */
export interface SystemHealth {
  details?: Details;
  ready: Ready;
  service: Service;
  state: ServiceState;
  synthetic?: Synthetic1;
}
export interface Details {
  [k: string]: string;
}
/**
 * Canonical spool/circuit/reconciliation resource status.
 */
export interface PersistenceStatus {
  backlog_batches?: BacklogBatches;
  circuit?: CircuitState;
  database_available?: DatabaseAvailable;
  drained_batches?: DrainedBatches;
  failed_writes?: FailedWrites;
  input_paused?: InputPaused;
  last_error?: LastError;
  reconciled?: Reconciled;
  spool_bytes?: SpoolBytes;
  spool_cap_bytes?: SpoolCapBytes;
  spool_warning?: SpoolWarning;
  spooled_batches?: SpooledBatches;
  stream_backlog?: StreamBacklog;
}
/**
 * Version and integrity metadata for one component.
 */
export interface ComponentVersion {
  component: Component;
  sha256?: Sha256;
  version: Version;
}
/**
 * Typed instruction to fetch bounded REST history.
 */
export interface ResyncRequired {
  oldest_available_sequence: OldestAvailableSequence;
  type?: Type6;
}
