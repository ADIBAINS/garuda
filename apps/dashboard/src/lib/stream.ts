import type { StreamEnvelope } from "../types/generated";

/** Open the canonical reconnectable WebSocket stream. */
export function connectStream(lastSequence: number, onMessage: (message: StreamEnvelope) => void, onState: (connected: boolean) => void): () => void {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${protocol}://${location.host}/api/v1/stream?last_sequence=${lastSequence}`);
  socket.addEventListener("open", () => onState(true));
  socket.addEventListener("close", () => onState(false));
  socket.addEventListener("error", () => onState(false));
  socket.addEventListener("message", (event: MessageEvent<string>) => onMessage(JSON.parse(event.data) as StreamEnvelope));
  return () => socket.close();
}
