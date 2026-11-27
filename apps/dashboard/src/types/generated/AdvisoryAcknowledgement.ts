/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Timezone-aware UTC timestamp.
 */
export type AcknowledgedAt = string;
export type Actor = string;
export type AdvisoryId = string;
export type Note = string | null;

/**
 * Auditable acknowledgement of an advisory.
 */
export interface AdvisoryAcknowledgement {
  acknowledged_at: AcknowledgedAt;
  actor: Actor;
  advisory_id: AdvisoryId;
  note?: Note;
}
