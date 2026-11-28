import { QueryClient, QueryClientProvider, useQueryClient } from "@tanstack/react-query";
import { lazy, Suspense, useEffect, useState } from "react";
import type { StreamEnvelope } from "../types/generated/StreamEnvelope";
import { connectStream } from "../lib/stream";
import { MissionHeader } from "../components/MissionHeader";
import { StatusBadge } from "../components/ui";
import { useLiveStore } from "./store";
import { Engine, Insights, MissionControl, Overview, ReplayReports, SystemStatus } from "../views/dashboardViews";

import { ingestHologramStream } from "../hologram/streamStore";

const Hologram = lazy(() => import("../hologram/Hologram"));

const routes = [
  ["mission", "Mission control"],
  ["overview", "Live overview"],
  ["engine", "Engine"],
  ["hologram", "3D hologram"],
  ["insights", "Insights"],
  ["replay", "Replay and reports"],
] as const;

const views = { hologram: <Suspense fallback={<p role="status">Loading hologram…</p>}><Hologram /></Suspense>, mission: <MissionControl />, overview: <Overview />, engine: <Engine />, insights: <Insights />, replay: <ReplayReports />, system: <SystemStatus /> };
type Route = keyof typeof views;

function routeFromHash(): Route {
  const hash = location.hash.slice(1);
  if (hash === "operations") return "overview";
  return hash in views ? hash as Route : "overview";
}

function Shell(): React.JSX.Element {
  const [route, setRoute] = useState<Route>(routeFromHash); const connected = useLiveStore(state => state.connected);
  const { setConnected, setSequence } = useLiveStore.getState();
  const client = useQueryClient();
  useEffect(() => { const onHashChange = (): void => setRoute(routeFromHash()); window.addEventListener("hashchange", onHashChange); return () => window.removeEventListener("hashchange", onHashChange); }, []);
  useEffect(() => {
    let active = true;
    let cleanup = (): void => {};
    let retry: ReturnType<typeof setTimeout> | undefined;
    let flushTimer: ReturnType<typeof setTimeout> | undefined;
    const pending = new Map<string, StreamEnvelope>();
    const flush = (): void => {
      flushTimer = undefined;
      for (const { payload, mission_id } of pending.values()) {
        if (payload.type === "twin" || payload.type === "health") {
          client.setQueryData([payload.type, mission_id], { items: [payload.data], mission_id });
        } else if (payload.type === "replay") {
          client.setQueryData(["replay-progress", payload.data.replay_id], payload.data);
        } else if (payload.type === "event") {
          for (const key of ["events", "advisories", "rul"]) {
            void client.invalidateQueries({ queryKey: [key, mission_id] });
          }
        } else if (payload.type === "resync_required") {
          void client.invalidateQueries();
        }
      }
      pending.clear();
    };
    const connect = (): void => {
      cleanup = connectStream(useLiveStore.getState().lastSequence, (message) => {
        if (!active) return;
        ingestHologramStream(message);
        const { payload, mission_id } = message;
        setSequence(message.stream_sequence);
        if (payload.type === "resync_required") pending.clear();
        if (payload.type) {
          const identity = payload.type === "replay" ? payload.data.replay_id : mission_id;
          pending.set(`${payload.type}/${identity ?? ""}`, message);
        }
        flushTimer ??= setTimeout(flush, 100);
      }, (connected) => {
        if (!active) return;
        setConnected(connected);
        if (!connected && retry === undefined) {
          retry = setTimeout(() => { retry = undefined; connect(); }, 1_000);
        }
      });
    };
    connect();
    return () => { active = false; clearTimeout(retry); clearTimeout(flushTimer); cleanup(); };
  }, [client, setConnected, setSequence]);
  return <div className="app"><div className="simulation-badge" role="status"><strong>SIMULATED DATA</strong><span>Simulation-calibrated · not flight certified</span></div><aside><a className="brand" href="#overview">GARUDA <small>Aero-engine twin</small></a><nav aria-label="Primary navigation">{routes.map(([key, label]) => <a key={key} href={`#${key}`} aria-current={route === key ? "page" : undefined}>{label}</a>)}</nav><div className="secondary-nav"><span>Runtime</span><a href="#system" aria-current={route === "system" ? "page" : undefined}>System status</a></div><StatusBadge label={connected ? "Live stream" : "Disconnected"} tone={connected ? "ok" : "danger"} /></aside><main id="main-content">{route !== "hologram" && <MissionHeader />}{views[route]}</main></div>;
}

const queryClient = new QueryClient();
/** Render the focused mission monitoring dashboard. */
export function App(): React.JSX.Element { return <QueryClientProvider client={queryClient}><Shell /></QueryClientProvider>; }
