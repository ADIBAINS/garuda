/* Generated from canonical Pydantic contracts. Do not edit. */

export type Action = string;
export type AdvisoryId = string;
export type EventId = string;
export type Inspection = string;
export type Recommendation = string;
export type ConfigHash = string;
export type RuleId = string;
export type Version = string;
/**
 * Operational severity classification.
 */
export type Severity = "info" | "watch" | "warning" | "critical";
/**
 * @maxItems 500
 */
export type Items = Advisory[];
export type MissionId = string;

/**
 * Bounded advisory list.
 */
export interface AdvisoryList {
  items: Items;
  mission_id: MissionId;
}
/**
 * Reviewed maintenance advisory linked to fault evidence.
 */
export interface Advisory {
  action: Action;
  advisory_id: AdvisoryId;
  event_id: EventId;
  inspection: Inspection;
  recommendation: Recommendation;
  source: AdvisoryRuleSource;
  urgency: Severity;
}
/**
 * Immutable advisory decision-table provenance.
 */
export interface AdvisoryRuleSource {
  config_hash: ConfigHash;
  rule_id: RuleId;
  version: Version;
}
