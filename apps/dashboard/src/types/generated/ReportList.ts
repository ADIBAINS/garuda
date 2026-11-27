/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * Supported deterministic report format.
 */
export type ReportFormat = "html" | "pdf";
export type AvailableFormats = ReportFormat[];
export type Error = string | null;
export type MissionId = string;
export type PdfAvailable = boolean;
export type PdfUnavailableReason = string | null;
export type ReportId = string;
/**
 * Report generation state.
 */
export type ReportState = "pending" | "running" | "complete" | "failed";
/**
 * @maxItems 100
 */
export type Items = ReportStatus[];
export type Total = number;

/**
 * Bounded report status listing.
 */
export interface ReportList {
  items: Items;
  total: Total;
}
/**
 * Current report generation and capability status.
 */
export interface ReportStatus {
  available_formats?: AvailableFormats;
  error?: Error;
  mission_id: MissionId;
  pdf_available: PdfAvailable;
  pdf_unavailable_reason?: PdfUnavailableReason;
  report_id: ReportId;
  state: ReportState;
}
