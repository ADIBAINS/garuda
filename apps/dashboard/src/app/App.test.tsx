import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { App } from "./App";

describe("mission-focused dashboard shell", () => {
  it("keeps the simulation label, active mission context, and focused navigation", () => {
    const markup = renderToStaticMarkup(<App />);
    expect(markup).toContain("SIMULATED DATA");
    expect(markup).toContain("ACTIVE MISSION");
    for (const route of ["Mission control", "Live overview", "Engine", "Insights", "Replay and reports", "System status"]) expect(markup).toContain(route);
  });

  it("communicates disconnected state without relying on color alone", () => {
    const markup = renderToStaticMarkup(<App />);
    expect(markup).toContain("◆");
    expect(markup).toContain("Disconnected");
    expect(markup).toContain("No active fault detected");
  });
});

