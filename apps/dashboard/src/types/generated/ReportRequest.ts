/* Generated from canonical Pydantic contracts. Do not edit. */

/**
 * @minItems 1
 */
export type Formats = [ReportFormat, ...ReportFormat[]];
/**
 * Supported deterministic report format.
 */
export type ReportFormat = "html" | "pdf";
export type MissionId = string;

/**
 * Request for a deterministic synthetic mission report.
 */
export interface ReportRequest {
  formats: Formats;
  mission_id: MissionId;
}
