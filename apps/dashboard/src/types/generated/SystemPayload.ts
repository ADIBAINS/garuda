/* Generated from canonical Pydantic contracts. Do not edit. */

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
export type Synthetic = boolean;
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
export type Type = "system";

/**
 * System-status stream payload.
 */
export interface SystemPayload {
  data: SystemStatus;
  type?: Type;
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
  synthetic?: Synthetic;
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
