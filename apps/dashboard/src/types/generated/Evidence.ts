/* Generated from canonical Pydantic contracts. Do not edit. */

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
 * Human-readable signal evidence for diagnosis.
 */
export interface Evidence {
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
