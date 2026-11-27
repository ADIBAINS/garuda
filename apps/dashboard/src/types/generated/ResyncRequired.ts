/* Generated from canonical Pydantic contracts. Do not edit. */

export type OldestAvailableSequence = number;
export type Type = "resync_required";

/**
 * Typed instruction to fetch bounded REST history.
 */
export interface ResyncRequired {
  oldest_available_sequence: OldestAvailableSequence;
  type?: Type;
}
