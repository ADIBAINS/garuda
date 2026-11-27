"""Typed bounded WebSocket stream endpoint."""

import asyncio

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

router = APIRouter()


@router.websocket("/stream")
async def stream(websocket: WebSocket, last_sequence: int = Query(0, ge=0)) -> None:
    """Send bounded reconnect backfill and handle abrupt clients without publisher impact."""
    await websocket.accept()
    try:
        sequence = last_sequence
        while True:
            for envelope in websocket.app.state.runtime.journal.since(sequence):
                await websocket.send_text(envelope.model_dump_json())
                sequence = max(sequence, envelope.stream_sequence)
            try:
                # Polling lets publishers deliver new journal entries without a
                # second in-process consumer or an unbounded per-client queue.
                message = await asyncio.wait_for(websocket.receive_text(), timeout=0.25)
            except TimeoutError:
                continue
            if len(message) > 1024:
                await websocket.close(code=1009, reason="message too large")
                return
    except (WebSocketDisconnect, RuntimeError):
        return
