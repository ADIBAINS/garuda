/* Generated from canonical Pydantic contracts. Do not edit. */

export type Action = string;
export type SeekUs = number | null;
/**
 * Canonical production replay speed multiplier.
 */
export type ReplaySpeed = 1 | 2 | 5 | 10;

/**
 * Validated replay control request.
 */
export interface ReplayControl {
  action: Action;
  seek_us?: SeekUs;
  speed?: ReplaySpeed | null;
}
