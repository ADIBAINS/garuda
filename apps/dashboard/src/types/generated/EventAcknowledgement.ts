/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Timezone-aware UTC timestamp.
 */
export type AcknowledgedAt = string;
export type Actor = string;
export type EventId = string;
export type Note = string | null;

/**
 * Immutable audit record acknowledging a detected event.
 */
export interface EventAcknowledgement {
  acknowledged_at: AcknowledgedAt;
  actor: Actor;
  event_id: EventId;
  note?: Note;
}
