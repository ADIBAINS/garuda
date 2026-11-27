/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Stable channel name.
 */
export type Channel = string;
/**
 * State confidence.
 */
export type Confidence = number;
/**
 * Physics-expected value.
 */
export type Expected = number;
/**
 * Robust filtered estimate.
 */
export type Filtered = number | null;
/**
 * Age in microseconds.
 */
export type FreshnessUs = number;
/**
 * Whether filtered state relies on estimation.
 */
export type IsEstimated = boolean;
/**
 * Original measurement.
 */
export type Measured = number | null;
/**
 * Residual divided by healthy scale.
 */
export type NormalizedResidual = number | null;
/**
 * Current quality.
 */
export type Quality = "good" | "estimated" | "stale" | "unavailable" | "invalid";
/**
 * Measured minus expected.
 */
export type Residual = number | null;
/**
 * Recent change rate in SI units per second.
 */
export type Trend = number | null;
/**
 * Canonical SI unit.
 */
export type Unit = "1" | "rpm" | "K" | "Pa" | "kg/s" | "m/s²" | "V" | "A" | "m" | "s" | "rad";

/**
 * Synchronized measured and expected channel state.
 */
export interface ChannelState {
  channel: Channel;
  confidence: Confidence;
  expected: Expected;
  filtered?: Filtered;
  freshness_us: FreshnessUs;
  is_estimated: IsEstimated;
  measured?: Measured;
  normalized_residual?: NormalizedResidual;
  quality: Quality;
  residual?: Residual;
  trend?: Trend;
  unit: Unit;
}
