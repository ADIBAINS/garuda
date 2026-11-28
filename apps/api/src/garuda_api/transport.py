"""Paced CAN-FD loopback for the offline synthetic demo."""

import asyncio
import hashlib
import time
from collections.abc import AsyncGenerator
from pathlib import Path
from uuid import UUID

from garuda_can_gateway import MissionRegistry, RawCanFrame, decode, default_catalog
from garuda_can_gateway.adapters import SocketCanAdapter


async def socketcan_frames(
    frames: tuple[RawCanFrame, ...], mission_id: UUID, trace_dir: Path | None
) -> AsyncGenerator[RawCanFrame, None]:
    """Transmit synthetic frames and yield the bytes actually received from vcan0."""
    registry = MissionRegistry()
    registry.register(mission_id)
    catalog = default_catalog()
    with SocketCanAdapter("vcan0") as sender, SocketCanAdapter("vcan0") as receiver:
        trace = None
        if trace_dir:
            trace_dir.mkdir(parents=True, exist_ok=True)
            trace = (trace_dir / f"{mission_id}.csv").open("w", buffering=1)
        try:
            start = time.monotonic()
            for frame in frames:
                decoded = decode(catalog, registry, frame)
                await asyncio.sleep(
                    max(0, start + decoded.mission_time_us / 1e6 - time.monotonic())
                )
                sent_ns = time.time_ns()
                sender.send(frame)
                if trace:
                    trace.write(
                        f"{decoded.sequence},{frame.can_id},{sent_ns},{hashlib.sha256(frame.data).hexdigest()}\n"
                    )
                deadline = time.monotonic() + 0.5
                while (received := receiver.receive_one(0)) is None:
                    if time.monotonic() >= deadline:
                        raise RuntimeError("vcan0 receive timed out")
                    await asyncio.sleep(0.001)
                yield received
        finally:
            if trace:
                trace.close()


async def simulator_frames(frames: tuple[RawCanFrame, ...]) -> AsyncGenerator[RawCanFrame, None]:
    """Expose deterministic simulation through the same processing loop."""
    for frame in frames:
        yield frame
