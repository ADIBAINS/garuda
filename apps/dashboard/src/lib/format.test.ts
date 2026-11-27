import { describe, expect, it } from "vitest";
import { formatDurationUs, formatLabel, formatNumber, formatPercent, formatSeconds, formatValue } from "./format";

describe("dashboard number formatting", () => {
  it("formats general values to exactly two decimals", () => {
    expect(formatNumber(12)).toBe("12.00");
    expect(formatNumber(12.345)).toBe("12.35");
    expect(formatValue(1_234.5, "Pa")).toBe("1,234.50 Pa");
  });

  it("uses a quiet unavailable marker and normalizes negative zero", () => {
    expect(formatNumber(null)).toBe("—");
    expect(formatNumber(undefined)).toBe("—");
    expect(formatNumber(-0)).toBe("0.00");
    expect(formatNumber(-0.0001)).toBe("0.00");
  });

  it("converts fractional probabilities to percentages", () => {
    expect(formatPercent(0.7620488245, true)).toBe("76.20%");
    expect(formatPercent(null, true)).toBe("—");
  });

  it("formats mission time and seconds without raw precision", () => {
    expect(formatDurationUs(1_250_000)).toBe("1.25 s");
    expect(formatDurationUs(65_250_000)).toBe("1.00 min 5.25 s");
    expect(formatSeconds(90.125)).toBe("90.13 s");
  });

  it("makes API labels readable", () => {
    expect(formatLabel("injector_abnormality")).toBe("Injector Abnormality");
  });
});
