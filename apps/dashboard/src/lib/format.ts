const numberFormat = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  useGrouping: true,
});

/** Format dashboard numbers consistently and keep unavailable values quiet. */
export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  const rounded = Math.round((value + Number.EPSILON) * 100) / 100;
  return numberFormat.format(Object.is(rounded, -0) || rounded === 0 ? 0 : rounded);
}

export function formatPercent(value: number | null | undefined, fraction = false): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  return `${formatNumber(fraction ? value * 100 : value)}%`;
}

export function formatValue(value: number | null | undefined, unit?: string): string {
  const formatted = formatNumber(value);
  return formatted === "—" ? formatted : `${formatted}${unit ? ` ${unit}` : ""}`;
}

export function formatDurationUs(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  const seconds = value / 1_000_000;
  if (Math.abs(seconds) < 60) return `${formatNumber(seconds)} s`;
  const minutes = Math.floor(Math.abs(seconds) / 60);
  const remaining = Math.abs(seconds) % 60;
  return `${seconds < 0 ? "−" : ""}${formatNumber(minutes)} min ${formatNumber(remaining)} s`;
}

export function formatSeconds(value: number | null | undefined): string {
  return formatValue(value, "s");
}

export function formatLabel(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}
