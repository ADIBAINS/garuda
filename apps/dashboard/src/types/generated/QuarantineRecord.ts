/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Mission when recoverable.
 */
export type MissionId = string | null;
/**
 * UTC observation time.
 */
export type ObservedAt = string;
/**
 * Original frame bytes as hexadecimal.
 */
export type RawHex = string;
/**
 * Machine-readable rejection reason.
 */
export type Reason = string;
/**
 * Sequence when decodable.
 */
export type Sequence = number | null;

/**
 * Evidence for a rejected or late CAN frame.
 */
export interface QuarantineRecord {
  mission_id?: MissionId;
  observed_at: ObservedAt;
  raw_hex: RawHex;
  reason: Reason;
  sequence?: Sequence;
}
