/* Generated from canonical Pydantic contracts. Do not edit. */

export type Active = boolean;
export type PersistenceSpooling = boolean;
export type Reason = string | null;
export type RulAvailable = boolean;
export type RuleOnly = boolean;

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
