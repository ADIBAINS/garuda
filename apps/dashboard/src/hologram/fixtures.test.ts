/// <reference types="vite/client" />
import { describe, expect, it } from "vitest";
import type { FaultEvent, Lifecycle, RankedDiagnosis, Severity } from "../types/generated/FaultEvent";
import type { HealthSnapshot } from "../types/generated/HealthSnapshot";
import type { TwinSnapshot } from "../types/generated/TwinSnapshot";
import { displayedValue, healthFields, mapEvents, projectScene, timelineReset } from "./mapping";

type Fixture = {
  config: { profile: string; fault_schedule_version: string; seed: number; duration_us: number };
  twin: TwinSnapshot;
  health: HealthSnapshot;
  events: FaultEvent[];
};
const datasets = import.meta.glob<{ default: Fixture[] }>(["./fixtures.json", "./fixtures-smoke.json"], {
  eager: true,
});
const complete = datasets["./fixtures.json"]?.default;
const cases = complete ?? datasets["./fixtures-smoke.json"]?.default ?? [];
const duration = complete ? 180_000_000 : 20_000_000;

describe("recorded pipeline fixtures", () => {
  it("contains all four profiles and eight schedules at seed 42", () => {
    expect(cases).toHaveLength(32);
    expect(new Set(cases.map((item) => item.config.profile)).size).toBe(4);
    expect(new Set(cases.map((item) => item.config.fault_schedule_version)).size).toBe(8);
    expect(
      new Set(cases.map((item) => [item.config.profile, item.config.fault_schedule_version].join("/")))
        .size,
    ).toBe(32);
  });

  it.each(cases.map((item) => [item.config.profile, item.config.fault_schedule_version, item] as const))(
    "%s / %s",
    (_profile, _schedule, item) => {
      expect(item.config.seed).toBe(42);
      expect(item.config.duration_us).toBe(duration);
      expect(item.twin.mission_time_us).toBeGreaterThan(duration - 1_000_000);
      const projected = projectScene(item.config, item.twin, item.health, item.events);
      expect(projected.visual.channels).toHaveLength(33);
      for (const channel of projected.visual.channels) {
        expect(channel.state).toBe(item.twin.channels.find((value) => value.channel === channel.name));
      }
      for (const field of healthFields) expect(projected.visual.scores[field]).toBe(item.health[field]);
      expect(projected.visual.overall).toBe(item.health.overall);
      expect(new Set(projected.visual.alerts.map((alert) => alert.event))).toEqual(new Set(item.events));
      const changed = projectScene(
        { profile: "future profile", fault_schedule_version: "different input" },
        item.twin,
        item.health,
        item.events,
      );
      expect(changed.label).toBe("future profile");
      expect(changed.visual).toEqual(projected.visual);
    },
  );

  it("resets on mission change, source change or backward time", () => {
    const twin = cases[0]!.twin;
    expect(timelineReset(twin, twin)).toBe(false);
    expect(timelineReset(twin, { ...twin, mission_id: "next" })).toBe(true);
    expect(timelineReset(twin, { ...twin, mission_time_us: 0 })).toBe(true);
    expect(timelineReset(twin, { ...twin, metadata: { ...twin.metadata, source: "replay" } })).toBe(
      true,
    );
    const state = twin.channels[0]!;
    expect(displayedValue({ ...state, measured: 0 })).toBe(0);
    expect(displayedValue({ ...state, measured: null })).toBeNull();
    expect(displayedValue({ ...state, quality: "unavailable", measured: 42 })).toBeNull();
  });

  it("orders every severity and stops outlines for resolved events", () => {
    const event = cases.flatMap((item) => item.events)[0]!;
    const severities: Severity[] = ["info", "watch", "critical", "warning"];
    expect(
      mapEvents(severities.map((severity) => ({ ...event, severity }))).map(
        (alert) => alert.event.severity,
      ),
    ).toEqual(["critical", "warning", "watch", "info"]);
    const lifecycles: Lifecycle[] = ["normal", "watch", "warning", "critical", "recovering", "resolved"];
    expect(lifecycles.map((lifecycle) => mapEvents([{ ...event, lifecycle }])[0]?.active)).toEqual([
      false,
      true,
      true,
      true,
      true,
      false,
    ]);
  });
  it("uses explicit cylinder evidence and filters zero-probability diagnoses", () => {
    const event = cases.flatMap((item) => item.events)[0]!;
    const base = { direction: "high", confidence: 1, source: "rule", unit: "K" as const };
    const diagnosis: RankedDiagnosis = {
      family: event.family,
      probability: 0.8,
      rank: 1,
      evidence: [
        { ...base, signal: "cht_2" },
        { ...base, signal: "cht_group" },
      ],
    };
    const [visual] = mapEvents([
      { ...event, diagnoses: [diagnosis, { ...diagnosis, probability: 0, rank: 2 }] },
    ]);
    expect(visual?.cylinders).toEqual([2]);
    expect(visual?.group).toBe(true);
    expect(visual?.diagnoses).toEqual([diagnosis]);
    const [group] = mapEvents([
      { ...event, diagnoses: [{ ...diagnosis, evidence: [{ ...base, signal: "cht_group" }] }] },
    ]);
    expect(group?.cylinders).toEqual([]);
    expect(group?.group).toBe(true);
  });
});
