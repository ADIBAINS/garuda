/* Generated from canonical Pydantic contracts. Do not edit. */

export type Component = string;
export type Sha256 = string | null;
export type Version = string;

/**
 * Version and integrity metadata for one component.
 */
export interface ComponentVersion {
  component: Component;
  sha256?: Sha256;
  version: Version;
}
