/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Top evidence signals.
 *
 * @maxItems 5
 */
export type Evidence =
  | []
  | [Evidence1]
  | [Evidence1, Evidence1]
  | [Evidence1, Evidence1, Evidence1]
  | [Evidence1, Evidence1, Evidence1, Evidence1]
  | [Evidence1, Evidence1, Evidence1, Evidence1, Evidence1];
/**
 * Evidence confidence.
 */
export type Confidence = number;
/**
 * Evidence direction.
 */
export type Direction = string;
/**
 * Expected value.
 */
export type Expected = number | null;
/**
 * Measured value.
 */
export type Measured = number | null;
/**
 * Residual value.
 */
export type Residual = number | null;
/**
 * Contributing signal.
 */
export type Signal = string;
/**
 * Rule, physics, or model evidence source.
 */
export type Source = string;
/**
 * Trend value.
 */
export type Trend = number | null;
/**
 * Canonical SI unit.
 */
export type Unit = "1" | "rpm" | "K" | "Pa" | "kg/s" | "m/s²" | "V" | "A" | "m" | "s" | "rad";
/**
 * Candidate fault family.
 */
export type FaultFamily =
  | "misfire"
  | "injector_abnormality"
  | "cooling_degradation"
  | "lubrication_issue"
  | "sensor_failure"
  | "combustion_instability"
  | "abnormal_vibration";
/**
 * Calibrated synthetic probability.
 */
export type Probability = number;
/**
 * One-based rank.
 */
export type Rank = number;

/**
 * One ranked diagnostic candidate.
 */
export interface RankedDiagnosis {
  evidence: Evidence;
  family: FaultFamily;
  probability: Probability;
  rank: Rank;
}
/**
 * Human-readable signal evidence for diagnosis.
 */
export interface Evidence1 {
  confidence: Confidence;
  direction: Direction;
  expected?: Expected;
  measured?: Measured;
  residual?: Residual;
  signal: Signal;
  source: Source;
  trend?: Trend;
  unit: Unit;
}
