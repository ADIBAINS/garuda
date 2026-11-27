/* Generated from canonical Pydantic contracts. Do not edit. */

export type Ready = boolean;
export type Service = string;
/**
 * Service health state.
 */
export type ServiceState = "healthy" | "degraded" | "unavailable";
export type Synthetic = boolean;

/**
 * Liveness and readiness response.
 */
export interface SystemHealth {
  details?: Details;
  ready: Ready;
  service: Service;
  state: ServiceState;
  synthetic?: Synthetic;
}
export interface Details {
  [k: string]: string;
}
