import type { ReactNode } from "react";
import { formatLabel, formatNumber, formatPercent, formatValue } from "../lib/format";

export type Tone = "ok" | "warn" | "danger" | "neutral";

export function StatusBadge({ label, tone = "neutral" }: { label: string; tone?: Tone }): React.JSX.Element {
  return <span className={`status-badge ${tone}`}><span aria-hidden="true">{tone === "ok" ? "●" : tone === "danger" ? "◆" : tone === "warn" ? "▲" : "○"}</span>{label}</span>;
}

export function NumberValue({ value, unit, className = "" }: { value: number | null | undefined; unit?: string; className?: string }): React.JSX.Element {
  return <span className={className}>{formatValue(value, unit)}</span>;
}

export function MetricTile({ label, value, detail, tone = "neutral" }: { label: string; value: ReactNode; detail?: ReactNode; tone?: Tone }): React.JSX.Element {
  return <article className={`metric-tile ${tone}`}><span className="metric-label">{label}</span><strong>{value}</strong>{detail && <small>{detail}</small>}</article>;
}

export function HealthGrid({ scores }: { scores: Array<{ label: string; value: number | null | undefined }> }): React.JSX.Element {
  return <div className="health-grid">{scores.map((score) => <article className="health-score" key={score.label}><span>{score.label}</span><strong>{formatNumber(score.value)}</strong><div className="score-bar"><i style={{ width: `${Math.max(0, Math.min(100, score.value ?? 0))}%` }} /></div></article>)}</div>;
}

export function EmptyState({ children }: { children: ReactNode }): React.JSX.Element {
  return <p className="empty-state">{children}</p>;
}

export function ActionButton({ children, tone = "primary", ...props }: React.ButtonHTMLAttributes<HTMLButtonElement> & { tone?: "primary" | "secondary" | "danger" }): React.JSX.Element {
  return <button className={`action-button ${tone}`} type="button" {...props}>{children}</button>;
}

export function Panel({ title, eyebrow, children, className = "" }: { title?: string; eyebrow?: string; children: ReactNode; className?: string }): React.JSX.Element {
  return <section className={`panel ${className}`}>{(eyebrow || title) && <header className="panel-heading">{eyebrow && <span className="section-eyebrow">{eyebrow}</span>}{title && <h2>{title}</h2>}</header>}{children}</section>;
}

export function EvidenceDetails({ evidence }: { evidence: Array<{ signal: string; measured?: number | null; expected?: number | null; residual?: number | null; confidence: number; direction: string; source: string; unit: string }> }): React.JSX.Element {
  return <details className="evidence-details"><summary>View {formatNumber(evidence.length)} evidence signals</summary><div className="evidence-list">{evidence.map((item) => <div className="evidence-row" key={`${item.signal}-${item.source}`}><strong>{formatLabel(item.signal)}</strong><span>Measured {formatValue(item.measured, item.unit)}</span><span>Expected {formatValue(item.expected, item.unit)}</span><span>Residual {formatValue(item.residual, item.unit)}</span><StatusBadge label={`${formatPercent(item.confidence, true)} confidence`} tone={item.direction.toLowerCase().includes("high") || item.direction.toLowerCase().includes("low") ? "warn" : "neutral"} /><small>{item.source} · {item.direction}</small></div>)}</div></details>;
}

