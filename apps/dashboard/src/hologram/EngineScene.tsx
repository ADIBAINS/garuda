import { Canvas, useFrame } from "@react-three/fiber";
import { Edges, Html, OrbitControls } from "@react-three/drei";
import { Component, useLayoutEffect, useMemo, useRef } from "react";
import type { ReactNode } from "react";
import { Color, Matrix4, PerspectiveCamera, Vector3 } from "three";
import type {
  Group,
  InstancedMesh,
  LineSegments,
  Mesh,
  MeshStandardMaterial,
  WebGLProgramParametersWithUniforms,
} from "three";
import type { ChannelState, TwinSnapshot } from "../types/generated/TwinSnapshot";
import type { SystemStatus } from "../types/generated/SystemStatus";
import type { HealthSnapshot } from "../types/generated/HealthSnapshot";
import { cylinders, displayedValue, healthFields, scoreTone } from "./mapping";
import type { Channel, mapEvents, Part, Subsystem } from "./mapping";
import { channelCatalog } from "./catalog";
import { useHologramStream } from "./streamStore";

export type Cylinder = keyof typeof cylinders;
export type Selection = { part: Part; cylinder?: Cylinder };
type Vec = [number, number, number];
export type SceneProps = {
  mission: string;
  pipeline?: boolean;
  system?: SystemStatus | undefined;
  twin?: TwinSnapshot | undefined;
  health?: HealthSnapshot | undefined;
  selection: Selection;
  exploded: boolean;
  low: boolean;
  reduced: boolean;
  onSelect: (selection: Selection) => void;
  position?: Vec;
  alerts: ReturnType<typeof mapEvents>;
};

const cyan = new Color("#55d8e8");
const grey = new Color("#758692");
const violet = new Color("#ba9cff");
const healthColor = { missing: "#7b919e", danger: "#f16d6b", warning: "#e8ad60", healthy: "#73dbc3" };
const views: Record<Part, Vec> = {
  combustion: [0, 0.1, 0],
  cooling: [0, 0, 0],
  lubrication: [0, -0.85, 0.3],
  fuel_injection: [0, 1, 0],
  vibration: [0, 0, 0],
  electrical: [1, -0.6, 1.7],
  sensor_data_quality: [0, 0.8, 0],
  intake: [0, 0.8, 1.2],
  environment: [0, 0, 0],
};

export function SceneBoundaryFallback() {
  return (
    <div className="holo-fallback" role="status">
      WebGL unavailable. Channel values are available in the diagnostics table.
    </div>
  );
}

export class SceneBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? <SceneBoundaryFallback /> : this.props.children;
  }
}

function Fins() {
  const mesh = useRef<InstancedMesh>(null);
  useLayoutEffect(() => {
    const model = mesh.current;
    if (!model) return;
    const matrix = new Matrix4();
    for (let i = 0; i < 8; i += 1) model.setMatrixAt(i, matrix.makeTranslation(0, (i - 3.5) * 0.13, 0));
    model.instanceMatrix.needsUpdate = true;
  }, []);
  return (
    <instancedMesh ref={mesh} args={[undefined, undefined, 8]}>
      <cylinderGeometry args={[0.59, 0.59, 0.035, 28]} />
      <meshStandardMaterial color="#377d94" transparent opacity={0.46} roughness={0.38} />
    </instancedMesh>
  );
}

function reportedTwin(props: Pick<SceneProps, "mission" | "twin">) {
  const latest = useHologramStream.getState().frame?.twin;
  return latest?.mission_id === props.mission ? latest : props.twin;
}

function rimTransparency(shader: WebGLProgramParametersWithUniforms): void {
  shader.fragmentShader = shader.fragmentShader.replace(
    "#include <opaque_fragment>",
    "diffuseColor.a *= mix(0.46, 1.0, pow(1.0 - abs(dot(normal, normalize(vViewPosition))), 2.0));\n#include <opaque_fragment>",
  );
}

function Shell({
  children,
  state,
  field,
}: {
  children: ReactNode;
  state?: SceneProps;
  field?: Subsystem;
}) {
  const ref = useRef<MeshStandardMaterial>(null);
  const tint = useMemo(() => new Color(), []);
  const base = useMemo(() => new Color("#206274"), []);
  useFrame(() => {
    if (!ref.current || !state || !field) return;
    const latest = useHologramStream.getState().frame?.health;
    const score = latest?.mission_id === state.mission ? latest[field] : state.health?.[field];
    ref.current.color
      .copy(base)
      .lerp(tint.set(healthColor[scoreTone(score)]), score === undefined ? 0 : 0.28);
  });
  return (
    <mesh>
      {children}
      <meshStandardMaterial
        ref={ref}
        color="#206274"
        onBeforeCompile={rimTransparency}
        transparent
        opacity={0.5}
        metalness={0.4}
        roughness={0.34}
      />
      {!state?.low && <Edges color="#4bb7c9" threshold={24} />}
    </mesh>
  );
}

function Signal({
  channel,
  args,
  position,
  mission,
  twin,
}: {
  channel: Channel;
  args: Vec;
  position: Vec;
  mission: string;
  twin?: TwinSnapshot | undefined;
}) {
  const ref = useRef<MeshStandardMaterial>(null);
  const tone = useMemo(() => new Color(), []);
  const rendered = useRef<ChannelState | null | undefined>(null);
  const dashed = useRef<LineSegments>(null);
  const hatched = useRef<LineSegments>(null);
  const lines = useMemo(() => {
    const [width, height, depth] = args;
    const pattern = (diagonal: boolean) =>
      new Float32Array(
        Array.from({ length: 6 }, (_, i) => {
          const x = (i / 6 - 0.46) * width;
          const z = depth * 0.52;
          return diagonal
            ? [x, -height * 0.43, z, x + width * 0.13, height * 0.43, z]
            : [x, height * 0.43, z, x + width * 0.075, height * 0.43, z];
        }).flat(),
      );
    return [pattern(false), pattern(true)] as const;
  }, [args]);
  useFrame(() => {
    const material = ref.current;
    if (!material) return;
    const frame = useHologramStream.getState().frame;
    const snapshot = frame?.twin.mission_id === mission ? frame.twin : twin;
    const state = snapshot?.channels.find((item) => item.channel === channel);
    if (state === rendered.current) return;
    rendered.current = state;
    const value = displayedValue(state);
    const config = channelCatalog[channel];
    const range = channel.startsWith("cht")
      ? [360, 540]
      : channel.startsWith("egt")
        ? [650, 1250]
        : [config.minimum, config.maximum];
    const fraction =
      value === null ? 0 : Math.max(0, Math.min(1, (value - range[0]!) / (range[1]! - range[0]!)));
    material.color.copy(value === null ? grey : tone.copy(cyan).lerp(violet, fraction));
    material.emissive.copy(material.color);
    material.emissiveIntensity = value === null ? 0 : fraction * 0.4;
    material.wireframe = value === null;
    if (dashed.current) dashed.current.visible = state?.quality === "estimated";
    if (hatched.current) hatched.current.visible = state?.quality === "invalid";
    material.opacity = state?.quality === "stale" ? 0.22 : 0.76;
  });
  return (
    <group position={position}>
      <mesh>
        <boxGeometry args={args} />
        <meshStandardMaterial ref={ref} color="#758692" transparent wireframe />
      </mesh>
      <lineSegments ref={dashed} visible={false}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[lines[0], 3]} />
        </bufferGeometry>
        <lineBasicMaterial color="#c4f7ff" />
      </lineSegments>
      <lineSegments ref={hatched} visible={false}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[lines[1], 3]} />
        </bufferGeometry>
        <lineBasicMaterial color="#e2d1ff" />
      </lineSegments>
    </group>
  );
}

function CylinderBank({ number, props }: { number: Cylinder; props: SceneProps }) {
  const piston = useRef<Mesh>(null);
  const timing = useRef<Mesh>(null);
  useFrame(() => {
    const twin = reportedTwin(props);
    const rpm = displayedValue(twin?.channels.find((item) => item.channel === "rpm"));
    if (piston.current) {
      piston.current.visible = rpm !== null;
      piston.current.position.y =
        props.reduced || !twin || rpm === null
          ? 0
          : 0.3 *
            Math.sin(((twin.mission_time_us / 1e6) * rpm * Math.PI * 2) / 3600 + (number * Math.PI) / 2);
    }
    const value = displayedValue(
      twin?.channels.find((item) => item.channel === `injection_timing_${number}`),
    );
    if (timing.current) {
      timing.current.visible = value !== null;
      if (value !== null) timing.current.rotation.x = value;
    }
  });
  const [side, row] = cylinders[number];
  const selected = props.selection.cylinder === number;
  const x = side * (props.exploded ? 2.65 : 1.62);
  return (
    <group position={[x, 0, row * 0.83]} rotation={[0, 0, (-side * Math.PI) / 2]}>
      <group
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "cooling", cylinder: number });
        }}
      >
        <Shell state={props} field="cooling">
          <cylinderGeometry args={[0.42, 0.42, 1.16, 28]} />
        </Shell>
        {!props.low && <Fins />}
        <mesh ref={piston} visible={false}>
          <cylinderGeometry args={[0.36, 0.36, 0.17, 18]} />
          <meshStandardMaterial color="#85ecff" />
        </mesh>
        <Signal
          channel={`cht_${number}`}
          args={[0.29, 0.88, 0.06]}
          position={[0, 0, 0.57]}
          mission={props.mission}
          twin={props.twin}
        />
      </group>
      <group
        position={[0, 0.83, 0]}
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "combustion", cylinder: number });
        }}
      >
        <Shell state={props} field="combustion">
          <boxGeometry args={[1.03, 0.42, 1.02]} />
        </Shell>
        <Signal
          channel={`egt_${number}`}
          args={[0.24, 0.26, 0.7]}
          position={[0.25, 0, 0.6]}
          mission={props.mission}
          twin={props.twin}
        />
      </group>
      <group
        position={[-0.56, 0.62, 0.23]}
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "fuel_injection", cylinder: number });
        }}
      >
        <Shell state={props} field="fuel_injection">
          <cylinderGeometry args={[0.12, 0.16, 0.43, 12]} />
        </Shell>
        <Signal
          channel={`injection_pulse_width_${number}`}
          args={[0.12, 0.16, 0.2]}
          position={[0, 0.26, 0]}
          mission={props.mission}
          twin={props.twin}
        />
        <mesh ref={timing} position={[0, 0.37, 0]} visible={false}>
          <boxGeometry args={[0.045, 0.24, 0.045]} />
          <meshBasicMaterial color="#bda9ff" />
        </mesh>
      </group>
      {selected && (
        <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 1.1, 0]}>
          <ringGeometry args={[0.57, 0.61, 36]} />
          <meshBasicMaterial color="#a0f6ff" />
        </mesh>
      )}
    </group>
  );
}

function LoadArc({ props }: { props: SceneProps }) {
  const bar = useRef<Mesh>(null);
  useFrame(() => {
    const load = displayedValue(reportedTwin(props)?.channels.find((item) => item.channel === "load"));
    if (!bar.current) return;
    bar.current.visible = load !== null;
    if (load !== null) bar.current.rotation.z = (load / channelCatalog.load.maximum - 0.5) * Math.PI;
  });
  return (
    <group position={[0, 0.17, -0.08]}>
      <mesh rotation={[0, 0, Math.PI / 2]}>
        <torusGeometry args={[0.55, 0.016, 6, 24, Math.PI]} />
        <meshBasicMaterial color="#427385" />
      </mesh>
      <mesh ref={bar} visible={false}>
        <boxGeometry args={[0.045, 0.92, 0.04]} />
        <meshBasicMaterial color="#a5edff" />
      </mesh>
    </group>
  );
}

function EngineModel(props: SceneProps) {
  const crank = useRef<Group>(null);
  const root = useRef<Group>(null);
  const plate = useRef<Mesh>(null);
  const rotor = useRef({ time: 0, angle: 0, mission: "" });
  useFrame((_, delta) => {
    if (!crank.current || !root.current) return;
    const twin = reportedTwin(props);
    if (twin?.mission_id !== props.mission) return;
    const rpm = displayedValue(twin.channels.find((item: ChannelState) => item.channel === "rpm"));
    const timestamp = twin.mission_time_us;
    const state = rotor.current;
    if (state.mission !== twin.mission_id || timestamp < state.time) state.angle = 0;
    else if (rpm !== null && !props.reduced)
      state.angle += (((((timestamp - state.time) / 1e6) * rpm) / 60) * Math.PI * 2) / 60;
    state.time = timestamp;
    state.mission = twin.mission_id;
    crank.current.rotation.z +=
      (state.angle - crank.current.rotation.z) * (props.reduced ? 1 : Math.min(1, delta * 14));
    if (plate.current) {
      const throttle = displayedValue(twin.channels.find((item) => item.channel === "throttle"));
      plate.current.visible = throttle !== null;
      if (throttle !== null) plate.current.rotation.y = (throttle * Math.PI) / 2;
    }
    const vibration = displayedValue(twin.channels.find((item) => item.channel === "vibration_rms"));
    root.current.position.x =
      props.reduced || vibration === null
        ? 0
        : Math.sin(timestamp / 1e5) * Math.min(0.035, vibration * 0.001);
  });
  return (
    <group ref={root}>
      <group
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "vibration" });
        }}
      >
        <Shell state={props} field="vibration">
          <boxGeometry args={[1.75, 1.25, 3.0]} />
        </Shell>
        <group ref={crank}>
          <mesh rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.15, 0.15, 3.8, 18]} />
            <meshStandardMaterial color="#9eeafd" />
          </mesh>
          {[-1.25, -0.54, 0.54, 1.25].map((z) => (
            <mesh key={z} position={[0.16, 0.16, z]}>
              <boxGeometry args={[0.42, 0.42, 0.18]} />
              <meshStandardMaterial color="#4aabc1" />
            </mesh>
          ))}
        </group>
      </group>
      {([1, 2, 3, 4] as const).map((number) => (
        <CylinderBank key={number} number={number} props={props} />
      ))}
      <group
        position={[0, -1, 0]}
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "lubrication" });
        }}
      >
        <Shell state={props} field="lubrication">
          <boxGeometry args={[1.5, 0.54, 2]} />
        </Shell>
        <Signal
          channel="oil_temperature"
          args={[1.33, 0.18, 0.05]}
          position={[0, 0, 1.01]}
          mission={props.mission}
          twin={props.twin}
        />
        <group position={[0.8, 0.12, 0.55]}>
          <Shell>
            <sphereGeometry args={[0.27, 14, 12]} />
          </Shell>
        </group>
      </group>
      <group
        position={[0, 0.92, 0]}
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "fuel_injection" });
        }}
      >
        <Shell state={props} field="fuel_injection">
          <boxGeometry args={[3.85, 0.1, 0.26]} />
        </Shell>
        <Signal
          channel="fuel_flow"
          args={[3.7, 0.05, 0.1]}
          position={[0, 0.08, 0]}
          mission={props.mission}
          twin={props.twin}
        />
      </group>
      <group
        position={[0, 0.48, 1.65]}
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "intake" });
        }}
      >
        <Shell>
          <torusGeometry args={[0.42, 0.08, 10, 26]} />
        </Shell>
        <LoadArc props={props} />
        <mesh ref={plate} visible={false}>
          <circleGeometry args={[0.34, 24]} />
          <meshStandardMaterial color="#88c9df" side={2} />
        </mesh>
      </group>
      <group
        position={[1.14, -0.72, 1.48]}
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "electrical" });
        }}
      >
        <Shell state={props} field="electrical">
          <boxGeometry args={[0.62, 0.53, 0.6]} />
        </Shell>
        <Signal
          channel="battery_voltage"
          args={[0.46, 0.09, 0.04]}
          position={[0, 0, 0.31]}
          mission={props.mission}
          twin={props.twin}
        />
        <Signal
          channel="alternator_voltage"
          args={[0.25, 0.08, 0.06]}
          position={[0, 0.4, 0.17]}
          mission={props.mission}
          twin={props.twin}
        />
        <mesh position={[0, 0.34, 0]}>
          <cylinderGeometry args={[0.18, 0.18, 0.2, 12]} />
          <meshStandardMaterial color="#75d5ec" />
        </mesh>
      </group>
      <group
        onClick={(event) => {
          event.stopPropagation();
          props.onSelect({ part: "sensor_data_quality" });
        }}
      >
        {[-1, 1].map((side) => (
          <mesh key={side} position={[side * 0.65, 0.75, -0.95]}>
            <octahedronGeometry args={[0.14]} />
            <meshBasicMaterial color="#a0f6ff" />
          </mesh>
        ))}
      </group>
      <Flow
        props={props}
        channel="fuel_flow"
        path={[
          [-1.8, 1.05, 0],
          [1.8, 1.05, 0],
        ]}
      />
      <Flow
        props={props}
        channel="oil_pressure"
        path={[
          [0.8, -0.95, 0.6],
          [0.8, -0.1, 0.6],
        ]}
      />
      <Signal
        channel="alternator_current"
        args={[0.9, 0.05, 0.05]}
        position={[0.6, -0.42, 1.48]}
        mission={props.mission}
        twin={props.twin}
      />
      {props.alerts
        .filter((alert) => alert.active)
        .flatMap((alert) =>
          (alert.group ? [...alert.cylinders, undefined] : alert.cylinders).map((cylinder) => (
            <AlertOutline
              key={`${alert.event.event_id}-${cylinder ?? "group"}`}
              alert={alert}
              cylinder={cylinder}
              props={props}
            />
          )),
        )}
      {healthFields.map((field, index) => (
        <HealthRing
          key={field}
          field={field}
          index={index}
          mission={props.mission}
          fallback={props.health}
        />
      ))}
    </group>
  );
}

function Flow({
  props,
  channel,
  path,
}: {
  props: SceneProps;
  channel: "oil_pressure" | "fuel_flow";
  path: [Vec, Vec];
}) {
  const mesh = useRef<InstancedMesh>(null);
  const matrix = useMemo(() => new Matrix4(), []);
  const motion = useRef({ time: 0, phase: 0, mission: "" });
  useFrame(() => {
    const model = mesh.current;
    const twin = reportedTwin(props);
    if (!model || !twin) return;
    const value = displayedValue(twin.channels.find((item) => item.channel === channel));
    model.visible = value !== null && !props.reduced && !props.low;
    const state = motion.current;
    if (state.mission !== twin.mission_id || state.time > twin.mission_time_us) state.phase = 0;
    else if (value !== null)
      state.phase =
        (state.phase +
          ((((twin.mission_time_us - state.time) / 1e6) * value) / channelCatalog[channel].maximum) *
            1.7) %
        1;
    state.time = twin.mission_time_us;
    state.mission = twin.mission_id;
    if (!model.visible) return;
    const [start, end] = path;
    for (let i = 0; i < 6; i += 1) {
      const f = (state.phase + i / 6) % 1;
      model.setMatrixAt(
        i,
        matrix.makeTranslation(
          start[0] + (end[0] - start[0]) * f,
          start[1] + (end[1] - start[1]) * f,
          start[2] + (end[2] - start[2]) * f,
        ),
      );
    }
    model.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={mesh} visible={false} args={[undefined, undefined, 6]}>
      <sphereGeometry args={[0.045, 8, 6]} />
      <meshBasicMaterial color="#8cf4f7" />
    </instancedMesh>
  );
}

function AlertOutline({
  alert,
  cylinder,
  props,
}: {
  alert: SceneProps["alerts"][number];
  cylinder: Cylinder | undefined;
  props: SceneProps;
}) {
  const material = useRef<MeshStandardMaterial>(null);
  useFrame(() => {
    const time = useHologramStream.getState().frame?.twin.mission_time_us ?? 0;
    if (material.current)
      material.current.opacity = props.reduced ? 0.65 : 0.5 + 0.25 * Math.sin(time / 180_000);
  });
  const position: Vec = cylinder
    ? [cylinders[cylinder][0] * (props.exploded ? 2.65 : 1.62), 0, cylinders[cylinder][1] * 0.83]
    : views[alert.part];
  return (
    <mesh position={position}>
      <boxGeometry args={cylinder ? [1.75, 1.18, 1.18] : [2.1, 1.5, 2.7]} />
      <meshStandardMaterial
        ref={material}
        color={alert.event.severity === "critical" ? "#f16d6b" : "#e8ad60"}
        transparent
        opacity={0.65}
        wireframe
      />
    </mesh>
  );
}

function HealthRing({
  field,
  index,
  mission,
  fallback,
}: {
  field: (typeof healthFields)[number];
  index: number;
  mission: string;
  fallback?: HealthSnapshot | undefined;
}) {
  const material = useRef<MeshStandardMaterial>(null);
  useFrame(() => {
    const health = useHologramStream.getState().frame?.health;
    material.current?.color.set(
      healthColor[scoreTone(health?.mission_id === mission ? health[field] : fallback?.[field])],
    );
  });
  return (
    <mesh position={[(index - 3) * 0.42, -1.35, 2]} rotation={[-Math.PI / 2, 0, 0]}>
      <ringGeometry args={[0.105, 0.145, 24]} />
      <meshStandardMaterial ref={material} color="#7b919e" />
    </mesh>
  );
}

const pipelineNodes = [
  "Simulator / capture",
  "CAN-FD",
  "Gateway",
  "Processing pipeline",
  "Digital twin",
  "Analytics",
  "Persistence",
  "WebSocket",
  "FastAPI",
  "Dashboard",
];
function PipelineModel(props: SceneProps) {
  return (
    <group>
      <group position={[-4.4, 1.25, 0]} scale={0.25}>
        <EngineModel {...props} alerts={[]} />
      </group>
      {pipelineNodes.map((name, i) => {
        const x = (i < 5 ? 1 : -1) * ((i % 5) - 2) * 2.2;
        const z = i < 5 ? 0 : 2.4;
        const warning =
          name === "Analytics"
            ? props.system?.degraded.rule_only
            : name === "Persistence"
              ? props.system?.persistence && !props.system.persistence.database_available
              : false;
        return (
          <group key={name} position={[x, 0, z]}>
            <mesh>
              <boxGeometry args={[1.75, 0.32, 1.04]} />
              <meshStandardMaterial color={warning ? "#926039" : "#205267"} transparent opacity={0.7} />
              <Edges color={warning ? "#e8ad60" : "#55b7ca"} />
            </mesh>
            {!props.position && (
              <Html center position={[0, 0.25, 0]}>
                <span className="holo-node">
                  {name}
                  {warning ? " · degraded" : ""}
                </span>
              </Html>
            )}
            {i % 5 !== 4 && (
              <mesh position={[i < 5 ? 1.1 : -1.1, 0, 0]}>
                <boxGeometry args={[0.46, 0.028, 0.035]} />
                <meshBasicMaterial color="#55b7ca" />
              </mesh>
            )}
          </group>
        );
      })}
      <mesh position={[4.4, 0, 1.2]}>
        <boxGeometry args={[0.04, 0.025, 1.4]} />
        <meshBasicMaterial color="#426879" />
      </mesh>
    </group>
  );
}

function Reflections({ scale, spacing, mirror }: { scale: number; spacing: number; mirror: boolean }) {
  const camera = useMemo(() => new PerspectiveCamera(42, 1, 0.1, 100), []);
  const reflection = useMemo(() => new Vector3(-1, 1, 1), []);
  useFrame(({ gl, scene, size }) => {
    const edge = Math.max(1, Math.floor(Math.min(size.width, size.height) * scale));
    const half = edge / 2;
    const midX = size.width / 2;
    const midY = size.height / 2;
    const offset = half + spacing;
    gl.setScissorTest(false);
    gl.setViewport(0, 0, size.width, size.height);
    gl.setClearColor("#000000");
    gl.clear();
    gl.setScissorTest(true);
    for (let i = 0; i < 4; i += 1) {
      const yaw = (i * Math.PI) / 2;
      camera.position.set(7 * Math.sin(yaw + 0.45), 4.4, 7 * Math.cos(yaw + 0.45));
      camera.lookAt(0, 0, 0);
      camera.rotateZ(yaw + Math.PI);
      camera.updateProjectionMatrix();
      if (mirror) camera.projectionMatrix.scale(reflection);
      const x = Math.round(midX + offset * Math.sin(yaw) - half);
      const y = Math.round(midY + offset * Math.cos(yaw) - half);
      gl.setViewport(x, y, edge, edge);
      gl.setScissor(x, y, edge, edge);
      gl.render(scene, camera);
    }
    gl.setScissorTest(false);
    gl.setViewport(0, 0, size.width, size.height);
  }, 1);
  return null;
}

export function PyramidScene(props: SceneProps & { scale: number; spacing: number; mirror: boolean }) {
  return (
    <SceneBoundary>
      <Canvas dpr={0.8} fallback={<SceneBoundaryFallback />}>
        <color attach="background" args={["#000000"]} />
        <ambientLight intensity={1.5} />
        <directionalLight position={[2, 5, 4]} intensity={2} color="#bdefff" />
        <EngineModel {...props} low alerts={[]} />
        <Reflections scale={props.scale} spacing={props.spacing} mirror={props.mirror} />
      </Canvas>
    </SceneBoundary>
  );
}

export default function EngineScene(props: SceneProps) {
  const [side, row] = props.selection.cylinder ? cylinders[props.selection.cylinder] : [0, 0];
  const { part, cylinder } = props.selection;
  const target = useMemo(
    () => (cylinder ? new Vector3(side * 1.6, 0, row * 0.83) : new Vector3(...views[part])),
    [part, cylinder, side, row],
  );
  return (
    <SceneBoundary>
      <Canvas
        dpr={props.low ? 0.9 : [1, 1.25]}
        camera={{ position: props.position ?? (props.pipeline ? [7, 9, 13] : [6, 4.2, 7]), fov: 42 }}
        fallback={<SceneBoundaryFallback />}
      >
        <color attach="background" args={["#080e15"]} />
        <ambientLight intensity={1.2} />
        <directionalLight position={[3, 6, 4]} intensity={2.1} color="#bdefff" />
        <gridHelper position={[0, -1.45, 0]} args={[16, 32, "#254955", "#172c37"]} />
        {props.pipeline ? <PipelineModel {...props} /> : <EngineModel {...props} />}
        <OrbitControls
          makeDefault
          target={target}
          minDistance={2}
          maxDistance={23}
          enableDamping={!props.reduced}
        />
      </Canvas>
    </SceneBoundary>
  );
}
