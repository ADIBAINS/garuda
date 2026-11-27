/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Expected sample period in microseconds.
 */
export type ExpectedPeriodUs = number;
/**
 * Expected inclusive maximum.
 */
export type Maximum = number | null;
/**
 * Expected inclusive minimum.
 */
export type Minimum = number | null;
/**
 * Stable channel name.
 */
export type Name = string;
/**
 * Canonical SI unit.
 */
export type Unit = "1" | "rpm" | "K" | "Pa" | "kg/s" | "m/s²" | "V" | "A" | "m" | "s" | "rad";

/**
 * Metadata describing a measured channel.
 */
export interface ChannelDescriptor {
  expected_period_us: ExpectedPeriodUs;
  maximum?: Maximum;
  minimum?: Minimum;
  name: Name;
  unit: Unit;
}
