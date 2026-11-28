import { useRef, useState } from "react";
import { PyramidScene } from "./EngineScene";
import type { SceneProps } from "./EngineScene";

export function Pyramid({ scene, close }: { scene: SceneProps; close: () => void }) {
  const surface = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(0.27);
  const [spacing, setSpacing] = useState(16);
  const [mirror, setMirror] = useState(true);
  const [error, setError] = useState("");
  const fullscreen = () => {
    if (!surface.current?.requestFullscreen) {
      setError("Fullscreen unavailable");
      return;
    }
    void surface.current.requestFullscreen().catch(() => setError("Fullscreen unavailable"));
  };
  return (
    <div className="holo-pyramid" ref={surface}>
      <div className="holo-reflections">
        <PyramidScene {...scene} scale={scale} spacing={spacing} mirror={mirror} />
        {[0, 90, 180, 270].map((angle) => (
          <div
            key={angle}
            className="holo-reflection-label"
            style={{
              transform: `translate(-50%, -50%) rotate(${angle + 180}deg) translateY(calc(-${spacing}px - ${scale * 48}cqmin))`,
            }}
          >
            <span style={{ transform: mirror ? "scaleX(-1)" : undefined }}>SIMULATED DATA</span>
          </div>
        ))}
      </div>
      <div className="holo-calibrate holo-actions">
        <button onClick={fullscreen}>Fullscreen</button>
        <button onClick={close}>Exit pyramid</button>
        <label>
          Size{" "}
          <input
            type="range"
            min=".15"
            max=".32"
            step=".01"
            value={scale}
            onChange={(e) => setScale(e.currentTarget.valueAsNumber)}
          />
        </label>
        <label>
          Spacing{" "}
          <input
            type="range"
            min="0"
            max="55"
            value={spacing}
            onChange={(e) => setSpacing(e.currentTarget.valueAsNumber)}
          />
        </label>
        <label>
          <input type="checkbox" checked={mirror} onChange={(e) => setMirror(e.currentTarget.checked)} />{" "}
          Mirror flip
        </label>
        <span>SIMULATED DATA · not flight certified</span>
        {error && <span role="status">{error}</span>}
      </div>
    </div>
  );
}
