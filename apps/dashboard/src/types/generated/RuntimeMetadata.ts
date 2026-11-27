/* Generated from canonical Pydantic contracts. Do not edit. */

export type AnalyticsActive = boolean;
export type AnalyticsStatus = string;
export type Synthetic = boolean;
export type Component = string;
export type Sha256 = string | null;
export type Version = string;
export type Versions = ComponentVersion[];

/**
 * Synthetic runtime model and configuration metadata.
 */
export interface RuntimeMetadata {
  analytics_active?: AnalyticsActive;
  analytics_status?: AnalyticsStatus;
  synthetic?: Synthetic;
  versions: Versions;
}
/**
 * Version and integrity metadata for one component.
 */
export interface ComponentVersion {
  component: Component;
  sha256?: Sha256;
  version: Version;
}
