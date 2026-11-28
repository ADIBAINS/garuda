import { useQueryClient } from "@tanstack/react-query";
import { create } from "zustand";
import type { ControlResult } from "../types/generated";

const useActions = create<{ pending: boolean; error?: string }>(() => ({ pending: false }));

/** Use a single mission command and error state across both sets of controls. */
export function useMissionActions() {
  const client = useQueryClient();
  const state = useActions();
  const act = async (operation: () => Promise<ControlResult>): Promise<void> => {
    if (useActions.getState().pending) return;
    useActions.setState({ pending: true }, true);
    try {
      const response = await operation();
      if (response.status) client.setQueryData(["mission-status", response.status.mission_id], response.status);
      await client.invalidateQueries({ queryKey: ["missions"] });
    } catch (error) {
      useActions.setState({ error: error instanceof Error ? error.message : "Mission command failed" });
    } finally {
      useActions.setState({ pending: false });
    }
  };
  return { ...state, act };
}
