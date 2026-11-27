/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Available channel count.
 */
export type AvailableChannels = number;
/**
 * Overall confidence.
 */
export type Overall = number;
/**
 * Configured channel count.
 */
export type TotalChannels = number;

/**
 * Aggregate twin confidence detail.
 */
export interface TwinConfidence {
  available_channels: AvailableChannels;
  overall: Overall;
  total_channels: TotalChannels;
}
