/* Generated from canonical Pydantic contracts. Do not edit. */

export type FeatureVersion = string;
export type Healthy = boolean;
export type ModelVersion = string | null;
export type Reason = string;
export type RuleOnly = boolean;
export type ShapAvailable = boolean;
export type ShapUnavailableReason = string | null;
export type Synthetic = boolean;

/**
 * Verified runtime artifact and explanation state.
 */
export interface ModelMetadata {
  feature_version: FeatureVersion;
  healthy: Healthy;
  model_version?: ModelVersion;
  reason: Reason;
  rule_only: RuleOnly;
  shap_available: ShapAvailable;
  shap_unavailable_reason?: ShapUnavailableReason;
  synthetic?: Synthetic;
}
