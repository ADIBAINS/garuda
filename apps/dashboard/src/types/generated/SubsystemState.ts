/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Subsystem confidence.
 */
export type Confidence = number;
/**
 * Whether subsystem state is degraded.
 */
export type Degraded = boolean;
/**
 * Subsystem name.
 */
export type Name = string;

/**
 * Named subsystem state and confidence.
 */
export interface SubsystemState {
  confidence: Confidence;
  degraded: Degraded;
  name: Name;
}
