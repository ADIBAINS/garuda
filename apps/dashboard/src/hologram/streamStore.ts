import { create } from "zustand";
import type {
  HealthSnapshot,
  ReplayProgress,
  StreamEnvelope,
  TwinSnapshot,
} from "../types/generated/StreamEnvelope";
import { timelineReset } from "./mapping";

type Trail = Pick<TwinSnapshot, "mission_time_us" | "channels">;
type Frame = { twin: TwinSnapshot; health?: HealthSnapshot; trail: readonly Trail[] };
interface StreamState {
  frame?: Frame;
  replay?: ReplayProgress;
  revision: number;
  resyncing: boolean;
}

export const useHologramStream = create<StreamState>(() => ({ revision: 0, resyncing: false }));
let frame: Frame | undefined;
let replay: ReplayProgress | undefined;
let latestHealth: HealthSnapshot | undefined;
let revision = 0;
let resyncing = false;
let scheduled = false;

export function ingestHologramStream({ payload }: StreamEnvelope): void {
  if (payload.type === "resync_required") {
    resyncing = true;
    revision += 1;
    if (frame) frame = { ...frame, trail: [] };
  } else if (payload.type === "twin") {
    const twin = payload.data;
    resyncing = false;
    const reset = timelineReset(frame?.twin, twin);
    if (reset) {
      latestHealth = undefined;
      revision += 1;
    }
    const trail = reset ? [] : (frame?.trail ?? []);
    frame = {
      twin,
      trail: [...trail.slice(-239), { mission_time_us: twin.mission_time_us, channels: twin.channels }],
    };
  } else if (payload.type === "replay") {
    replay = payload.data;
  } else if (payload.type === "health") {
    latestHealth = payload.data;
  } else {
    return;
  }
  if (scheduled) return;
  scheduled = true;
  requestAnimationFrame(() => {
    scheduled = false;
    if (
      frame &&
      latestHealth?.mission_id === frame.twin.mission_id &&
      latestHealth.mission_time_us === frame.twin.mission_time_us
    )
      frame = { ...frame, health: latestHealth };
    useHologramStream.setState({
      ...(frame ? { frame } : {}),
      ...(replay ? { replay } : {}),
      revision,
      resyncing,
    });
  });
}
