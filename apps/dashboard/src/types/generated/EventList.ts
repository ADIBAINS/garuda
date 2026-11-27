/* Generated from canonical Pydantic contracts. Do not edit. */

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
export type Confidence = number;
/**
 * Evidence direction.
 */
export type Direction = string;
/**
 * Expected value.
 */
export type Expected = number | null;
/**
 * Measured value.
 */
export type Measured = number | null;
/**
 * Residual value.
 */
export type Residual = number | null;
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
export type Trend = number | null;
/**
 * Canonical SI unit.
 */
export type Unit = "1" | "rpm" | "K" | "Pa" | "kg/s" | "m/s²" | "V" | "A" | "m" | "s" | "rad";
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
export type OnsetUs = number;
/**
 * Probability from zero to one.
 */
export type Probability1 = number;
/**
 * Operational severity classification.
 */
export type Severity = "info" | "watch" | "warning" | "critical";
/**
 * @maxItems 500
 */
export type Items = FaultEvent[];
export type MissionId1 = string;

/**
 * Bounded detected-event list; simulator ground truth is never included.
 */
export interface EventList {
  items: Items;
  mission_id: MissionId1;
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
  metadata: RecordMetadata;
  mission_id: MissionId;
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
  confidence: Confidence;
  direction: Direction;
  expected?: Expected;
  measured?: Measured;
  residual?: Residual;
  signal: Signal;
  source: Source;
  trend?: Trend;
  unit: Unit;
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
