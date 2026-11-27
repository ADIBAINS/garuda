/* Generated from canonical Pydantic contracts. Do not edit. */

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
