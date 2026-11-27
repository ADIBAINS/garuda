import { QueryClient, QueryClientProvider, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { connectStream } from "../lib/stream";
import { MissionHeader } from "../components/MissionHeader";
import { StatusBadge } from "../components/ui";
import { useLiveStore } from "./store";
import { Engine, Insights, MissionControl, Overview, ReplayReports, SystemStatus } from "../views/dashboardViews";

const routes = [
  ["mission", "Mission control"],
  ["overview", "Live overview"],
  ["engine", "Engine"],
  ["insights", "Insights"],
  ["replay", "Replay and reports"],
] as const;

const views = { mission: <MissionControl />, overview: <Overview />, engine: <Engine />, insights: <Insights />, replay: <ReplayReports />, system: <SystemStatus /> };
type Route = keyof typeof views;

function routeFromHash(): Route {
  const hash = location.hash.slice(1);
  if (hash === "operations") return "overview";
  return hash in views ? hash as Route : "overview";
}

function Shell(): React.JSX.Element {
  const [route, setRoute] = useState<Route>(routeFromHash); const { connected, setConnected, setSequence } = useLiveStore();
  const client = useQueryClient();
  useEffect(() => { const onHashChange = (): void => setRoute(routeFromHash()); window.addEventListener("hashchange", onHashChange); return () => window.removeEventListener("hashchange", onHashChange); }, []);
  useEffect(() => { let active = true; let cleanup: () => void = () => undefined; let retryTimer: ReturnType<typeof setTimeout> | undefined; const connect = (): void => { if (!active) return; cleanup = connectStream(useLiveStore.getState().lastSequence, (message) => { setSequence(message.stream_sequence); void Promise.all(["missions", "mission-status", "health", "twin", "events", "advisories", "rul", "replays", "replay-progress", "reports", "system"].map((queryKey) => client.invalidateQueries({ queryKey: [queryKey] }))); }, (state) => { setConnected(state); if (!state) { if (retryTimer !== undefined) clearTimeout(retryTimer); retryTimer = setTimeout(connect, 1_000); } }); }; connect(); return () => { active = false; if (retryTimer !== undefined) clearTimeout(retryTimer); cleanup(); }; }, [client, setConnected, setSequence]);
  return <div className="app"><div className="simulation-badge" role="status"><strong>SIMULATED DATA</strong><span>Simulation-calibrated · not flight certified</span></div><aside><a className="brand" href="#overview">GARUDA <small>Aero-engine twin</small></a><nav aria-label="Primary navigation">{routes.map(([key, label]) => <a key={key} href={`#${key}`} aria-current={route === key ? "page" : undefined}>{label}</a>)}</nav><div className="secondary-nav"><span>Runtime</span><a href="#system" aria-current={route === "system" ? "page" : undefined}>System status</a></div><StatusBadge label={connected ? "Live stream" : "Disconnected"} tone={connected ? "ok" : "danger"} /></aside><main id="main-content"><MissionHeader />{views[route]}</main></div>;
}

const queryClient = new QueryClient();
/** Render the focused mission monitoring dashboard. */
export function App(): React.JSX.Element { return <QueryClientProvider client={queryClient}><Shell /></QueryClientProvider>; }
