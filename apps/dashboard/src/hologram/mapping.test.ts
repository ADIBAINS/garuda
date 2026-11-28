import { describe, expect, it } from "vitest";
import {
  channelMap,
  channels,
  displayedValue,
  faultPart,
  healthFields,
  mapChannels,
  qualityLabel,
  rulReason,
  scoreTone,
} from "./mapping";

describe("hologram mapping", () => {
  it("covers all 33 catalog channels with null readouts until measured", () => {
    expect(channels).toHaveLength(33);
    expect(Object.keys(channelMap).sort()).toEqual([...channels].sort());
    expect(mapChannels(undefined).map((item) => displayedValue(item.state))).toEqual(
      Array.from({ length: 33 }, () => null),
    );
  });

  it("keeps the contract's subsystems, fault families, quality and RUL vocabulary", () => {
    expect(healthFields).toHaveLength(7);
    expect(Object.keys(faultPart)).toHaveLength(7);
    expect(qualityLabel).toEqual({
      good: "Solid",
      estimated: "EST · Dashed",
      stale: "Stale · Dimmed",
      unavailable: "Unavailable · Wireframe",
      invalid: "Invalid · Hatched",
    });
    expect(Object.keys(rulReason)).toHaveLength(6);
    expect([undefined, 0, 49.9, 50, 74.9, 75].map(scoreTone)).toEqual([
      "missing",
      "danger",
      "danger",
      "warning",
      "warning",
      "healthy",
    ]);
  });
});
