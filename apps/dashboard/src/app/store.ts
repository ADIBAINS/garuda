import { create } from "zustand";

interface LiveState { connected: boolean; lastSequence: number; setConnected: (connected: boolean) => void; setSequence: (sequence: number) => void }

/** Shared live transport state. */
export const useLiveStore = create<LiveState>((set) => ({
  connected: false,
  lastSequence: 0,
  setConnected: (connected) => set({ connected }),
  setSequence: (lastSequence) => set({ lastSequence }),
}));
