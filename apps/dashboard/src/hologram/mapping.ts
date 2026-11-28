import { channelCatalog } from "./catalog";
import type { ChannelState, Quality, TwinSnapshot } from "../types/generated/TwinSnapshot";
import type { HealthSnapshot } from "../types/generated/HealthSnapshot";
import type { FaultEvent, FaultFamily, Severity } from "../types/generated/FaultEvent";
import type { RulUnavailableReason } from "../types/generated/RulEstimate";

export type Channel = keyof typeof channelCatalog;
export const channels = Object.keys(channelCatalog) as Channel[];
export const cylinders = { 1: [1, 1], 2: [-1, 1], 3: [1, -1], 4: [-1, -1] } as const;
export const healthFields = [
  "combustion",
  "cooling",
  "lubrication",
  "fuel_injection",
  "vibration",
  "electrical",
  "sensor_data_quality",
] as const satisfies ReadonlyArray<keyof HealthSnapshot>;
export type Subsystem = (typeof healthFields)[number];
export type Part = Subsystem | "intake" | "environment";
type Treatment =
  "thermal" | "injection" | "flow" | "rotation" | "position" | "spectrum" | "electrical" | "gauge";
export const channelMap = {
  rpm: ["vibration", "rotation"],
  throttle: ["intake", "position"],
  load: ["intake", "gauge"],
  cht_1: ["cooling", "thermal", 1],
  cht_2: ["cooling", "thermal", 2],
  cht_3: ["cooling", "thermal", 3],
  cht_4: ["cooling", "thermal", 4],
  egt_1: ["combustion", "thermal", 1],
  egt_2: ["combustion", "thermal", 2],
  egt_3: ["combustion", "thermal", 3],
  egt_4: ["combustion", "thermal", 4],
  injection_timing_1: ["fuel_injection", "injection", 1],
  injection_timing_2: ["fuel_injection", "injection", 2],
  injection_timing_3: ["fuel_injection", "injection", 3],
  injection_timing_4: ["fuel_injection", "injection", 4],
  injection_pulse_width_1: ["fuel_injection", "injection", 1],
  injection_pulse_width_2: ["fuel_injection", "injection", 2],
  injection_pulse_width_3: ["fuel_injection", "injection", 3],
  injection_pulse_width_4: ["fuel_injection", "injection", 4],
  fuel_flow: ["fuel_injection", "flow"],
  oil_pressure: ["lubrication", "flow"],
  oil_temperature: ["lubrication", "thermal"],
  vibration_rms: ["vibration", "spectrum"],
  vibration_order_1: ["vibration", "spectrum"],
  vibration_order_2: ["vibration", "spectrum"],
  vibration_broadband: ["vibration", "spectrum"],
  vibration_bearing: ["vibration", "spectrum"],
  battery_voltage: ["electrical", "electrical"],
  alternator_current: ["electrical", "electrical"],
  alternator_voltage: ["electrical", "electrical"],
  altitude: ["environment", "gauge"],
  ambient_temperature: ["environment", "gauge"],
  ambient_pressure: ["environment", "gauge"],
} as const satisfies Record<Channel, readonly [Part, Treatment, (keyof typeof cylinders)?]>;
export const faultPart = {
  misfire: "combustion",
  injector_abnormality: "fuel_injection",
  cooling_degradation: "cooling",
  lubrication_issue: "lubrication",
  sensor_failure: "sensor_data_quality",
  combustion_instability: "combustion",
  abnormal_vibration: "vibration",
} satisfies Record<FaultFamily, Subsystem>;
export const qualityLabel = {
  good: "Solid",
  estimated: "EST · Dashed",
  stale: "Stale · Dimmed",
  unavailable: "Unavailable · Wireframe",
  invalid: "Invalid · Hatched",
} satisfies Record<Quality, string>;
export const rulReason = {
  insufficient_history: "Insufficient history",
  non_monotonic: "Trend is not monotonic",
  poor_fit: "Poor model fit",
  outside_horizon: "Outside the estimate horizon",
  ml_unavailable: "ML unavailable",
  channels_unavailable: "Channels unavailable",
} satisfies Record<RulUnavailableReason, string>;
const severityOrder = { critical: 0, warning: 1, watch: 2, info: 3 } satisfies Record<Severity, number>;

export function scoreTone(value: number | undefined) {
  return value === undefined ? "missing" : value < 50 ? "danger" : value < 75 ? "warning" : "healthy";
}

export function mapChannels(twin: TwinSnapshot | undefined) {
  const reported = new Map(twin?.channels.map((item) => [item.channel, item]));
  return channels.map((name) => ({ name, anchor: channelMap[name], state: reported.get(name) }));
}

export function displayedValue(state: ChannelState | undefined) {
  return state?.quality === "unavailable" ? null : (state?.measured ?? null);
}

export function mapEvents(events: readonly FaultEvent[]) {
  return [...events]
    .sort(
      (a, b) =>
        severityOrder[a.severity] - severityOrder[b.severity] ||
        a.detected_us - b.detected_us ||
        a.event_id.localeCompare(b.event_id),
    )
    .map((event) => {
      const diagnoses = event.diagnoses.filter((diagnosis) => diagnosis.probability > 0);
      const evidence = diagnoses
        .filter((diagnosis) => diagnosis.family === event.family)
        .flatMap((diagnosis) => diagnosis.evidence);
      const anchors = evidence.map(({ signal }) => channelMap[signal as Channel]?.[2]);
      const cylinders = [...new Set(anchors.filter((cylinder) => cylinder !== undefined))];
      return {
        event,
        diagnoses,
        cylinders,
        group: !anchors.length || anchors.includes(undefined),
        part: faultPart[event.family],
        active: !["normal", "resolved"].includes(event.lifecycle),
      };
    });
}

export function timelineReset(previous: TwinSnapshot | undefined, next: TwinSnapshot) {
  return (
    previous === undefined ||
    previous.mission_id !== next.mission_id ||
    previous.metadata.source !== next.metadata.source ||
    previous.mission_time_us > next.mission_time_us
  );
}

export const vibrationChannels = [
  "vibration_rms",
  "vibration_order_1",
  "vibration_order_2",
  "vibration_broadband",
  "vibration_bearing",
] as const satisfies readonly Channel[];

/** Project reported state without applying profile- or schedule-specific effects. */
export function projectScene(
  config: { profile: string; fault_schedule_version?: string } | undefined,
  twin: TwinSnapshot | undefined,
  health: HealthSnapshot | undefined,
  events: readonly FaultEvent[],
) {
  return {
    label: config?.profile,
    visual: {
      channels: mapChannels(twin),
      scores: Object.fromEntries(healthFields.map((field) => [field, health?.[field]])),
      overall: health?.overall,
      alerts: mapEvents(events),
    },
  };
}
