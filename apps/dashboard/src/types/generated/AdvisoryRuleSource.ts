/* Generated from canonical Pydantic contracts. Do not edit. */

export type ConfigHash = string;
export type RuleId = string;
export type Version = string;

/**
 * Immutable advisory decision-table provenance.
 */
export interface AdvisoryRuleSource {
  config_hash: ConfigHash;
  rule_id: RuleId;
  version: Version;
}
