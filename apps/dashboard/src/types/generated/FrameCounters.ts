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
