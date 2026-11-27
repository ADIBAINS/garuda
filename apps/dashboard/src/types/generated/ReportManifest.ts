/* Generated from canonical Pydantic contracts. Do not edit. */

export type ConfigHash = string;
export type EvidenceEventIds = string[];
export type MissionId = string;
export type ModelHash = string | null;
export type PdfAvailable = boolean;
export type PdfUnavailableReason = string | null;
export type ReportId = string;
export type SchemaVersion = string;
export type Synthetic = boolean;

/**
 * Immutable generated report artifact manifest.
 */
export interface ReportManifest {
  checksums: Checksums;
  config_hash: ConfigHash;
  evidence_event_ids?: EvidenceEventIds;
  files: Files;
  mission_id: MissionId;
  model_hash?: ModelHash;
  pdf_available: PdfAvailable;
  pdf_unavailable_reason?: PdfUnavailableReason;
  report_id: ReportId;
  schema_version: SchemaVersion;
  synthetic?: Synthetic;
}
export interface Checksums {
  [k: string]: string;
}
export interface Files {
  [k: string]: string;
}
