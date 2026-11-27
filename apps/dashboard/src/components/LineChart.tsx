import * as echarts from "echarts";
import { useEffect, useRef } from "react";
import { formatNumber } from "../lib/format";

interface Props { title: string; values: number[] }

/** Render an accessible reduced-motion telemetry trend. */
export function LineChart({ title, values }: Props): React.JSX.Element {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (ref.current === null) return;
    const chart = echarts.init(ref.current);
    chart.setOption({ animation: !matchMedia("(prefers-reduced-motion: reduce)").matches, backgroundColor: "transparent", title: { text: title, textStyle: { color: "#1d2923", fontSize: 14 } }, tooltip: { trigger: "axis", valueFormatter: (value: unknown) => formatNumber(Number(value)) }, grid: { left: 48, right: 18, top: 42, bottom: 28 }, xAxis: { type: "category", data: values.map((_, i) => formatNumber(i + 1)), axisLabel: { color: "#68766d" } }, yAxis: { type: "value", axisLabel: { color: "#68766d", formatter: (value: number) => formatNumber(value) }, splitLine: { lineStyle: { color: "#d9e1da" } } }, series: [{ type: "line", data: values, showSymbol: false, lineStyle: { color: "#187552", width: 3 }, areaStyle: { color: "#e1f1e9" } }] });
    const resize = (): void => chart.resize();
    window.addEventListener("resize", resize);
    return () => { window.removeEventListener("resize", resize); chart.dispose(); };
  }, [title, values]);
  return <div className="chart" ref={ref} role="img" aria-label={`${title} line chart`} />;
}
