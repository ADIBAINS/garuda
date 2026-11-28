"""Deterministic replay clock, frame source, and shared-pipeline orchestration."""
# ruff: noqa: D102, D107

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID

from garuda_can_gateway import MissionRegistry, RawCanFrame, decode, default_catalog
from garuda_contracts.common import SourceKind
from garuda_contracts.replay import ReplayProgress, ReplaySession, ReplaySpeed, ReplayState


class ReplayPipeline(Protocol):
    """The only processing boundary replay may invoke."""

    async def process_frame(
        self, frame: RawCanFrame, clock: ReplayClock, provenance: SourceKind
    ) -> int: ...

    async def flush(self, clock: ReplayClock, provenance: SourceKind) -> int: ...


Sleeper = Callable[[float], Awaitable[None]]
ProgressSink = Callable[[ReplayProgress], Awaitable[None]]
PipelineFactory = Callable[[], ReplayPipeline]


class ReplayClock:
    """Deterministic UTC clock derived exclusively from mission-relative time."""

    def __init__(self, epoch: datetime = datetime(2000, 1, 1, tzinfo=UTC)) -> None:
        if epoch.tzinfo is None or epoch.utcoffset() != timedelta(0):
            raise ValueError("replay epoch must be UTC-aware")
        self.epoch = epoch
        self.mission_time_us = 0

    def set(self, mission_time_us: int) -> None:
        """Advance or reset logical time without consulting wall time."""
        if mission_time_us < 0:
            raise ValueError("mission time must be non-negative")
        self.mission_time_us = mission_time_us

    def now(self) -> datetime:
        """Return deterministic logical UTC time."""
        return self.epoch + timedelta(microseconds=self.mission_time_us)


def ordered_frames(
    frames: Iterable[RawCanFrame], registry: MissionRegistry, mission_id: UUID
) -> tuple[RawCanFrame, ...]:
    """Validate and order a mission capture by timestamp then uint32 sequence."""
    catalog = default_catalog()
    decoded = [(decode(catalog, registry, raw), raw) for raw in frames]
    return tuple(
        raw
        for frame, raw in sorted(
            (item for item in decoded if item[0].mission_id == mission_id),
            key=lambda item: (item[0].mission_time_us, item[0].sequence & 0xFFFFFFFF),
        )
    )


class ReplayOrchestrator:
    """Replay controls that rebuild pipeline state on every seek."""

    def __init__(
        self,
        session: ReplaySession,
        frames: Iterable[RawCanFrame],
        registry: MissionRegistry,
        pipeline_factory: PipelineFactory,
        sleeper: Sleeper | None = None,
        progress_sink: ProgressSink | None = None,
        unthrottled: bool = False,
    ) -> None:
        self.session = session
        self.registry = registry
        self.frames = ordered_frames(frames, registry, session.mission_id)
        self.pipeline_factory = pipeline_factory
        self.pipeline = pipeline_factory()
        self.sleeper = sleeper
        self.progress_sink = progress_sink
        self.unthrottled = unthrottled
        self.clock = ReplayClock()
        self.lock = asyncio.Lock()
        self._ready = asyncio.Event()
        self._ready.set()
        self._revision = 0
        self.position = 0
        catalog = default_catalog()
        self._decoded = tuple(decode(catalog, registry, frame) for frame in self.frames)
        self.total_time_us = self._decoded[-1].mission_time_us if self._decoded else 0

    async def run(self) -> ReplayProgress:
        """Run until paused, stopped, or complete using an injected production sleeper."""
        if self.session.state is ReplayState.CREATED:
            self.session = self.session.model_copy(update={"state": ReplayState.RUNNING})
        while True:
            await self._ready.wait()
            if self.session.state is not ReplayState.RUNNING:
                break
            revision = self._revision
            if self.position < len(self.frames):
                decoded = self._decoded[self.position]
                delta_us = decoded.mission_time_us - self.clock.mission_time_us
                if not self.unthrottled and self.sleeper is not None and delta_us > 0:
                    await self.sleeper(delta_us / 1_000_000 / float(self.session.speed))
            async with self.lock:
                if revision != self._revision or self.session.state is not ReplayState.RUNNING:
                    continue
                if self.position == len(self.frames):
                    await self.pipeline.flush(self.clock, SourceKind.REPLAY)
                    self.session = self.session.model_copy(update={"state": ReplayState.COMPLETED})
                    await self._emit()
                    break
                self.clock.set(decoded.mission_time_us)
                await self.pipeline.process_frame(
                    self.frames[self.position], self.clock, SourceKind.REPLAY
                )
                self.position += 1
                await self._emit()
        return self.progress

    async def pause(self) -> ReplayProgress:
        """Pause only a running replay."""
        async with self.lock:
            if self.session.state is not ReplayState.RUNNING:
                raise ValueError("only running replay can be paused")
            self.session = self.session.model_copy(update={"state": ReplayState.PAUSED})
            self._revision += 1
            self._ready.clear()
            return await self._emit()

    async def resume(self) -> ReplayProgress:
        """Resume only a paused replay."""
        async with self.lock:
            if self.session.state is not ReplayState.PAUSED:
                raise ValueError("only paused replay can be resumed")
            self.session = self.session.model_copy(update={"state": ReplayState.RUNNING})
            self._revision += 1
            self._ready.set()
            return await self._emit()

    async def stop(self) -> ReplayProgress:
        """Stop a replay worker and publish its final position."""
        async with self.lock:
            if self.session.state not in {
                ReplayState.CREATED,
                ReplayState.RUNNING,
                ReplayState.PAUSED,
            }:
                raise ValueError(f"cannot stop replay in {self.session.state}")
            self.session = self.session.model_copy(update={"state": ReplayState.STOPPED})
            self._revision += 1
            self._ready.set()
            return await self._emit()

    async def seek(self, mission_time_us: int) -> ReplayProgress:
        """Rebuild all deterministic pipeline state up to the requested time."""
        async with self.lock:
            if not 0 <= mission_time_us <= self.total_time_us:
                raise ValueError("seek outside replay bounds")
            prior_state = self.session.state
            self.pipeline = self.pipeline_factory()
            self.clock = ReplayClock(self.clock.epoch)
            self.position = 0
            while self.position < len(self.frames):
                decoded = self._decoded[self.position]
                if decoded.mission_time_us > mission_time_us:
                    break
                self.clock.set(decoded.mission_time_us)
                await self.pipeline.process_frame(
                    self.frames[self.position], self.clock, SourceKind.REPLAY
                )
                self.position += 1
            await self.pipeline.flush(self.clock, SourceKind.REPLAY)
            self.clock.set(mission_time_us)
            self.session = self.session.model_copy(update={"state": prior_state})
            self._revision += 1

            return await self._emit()

    def set_speed(self, speed: ReplaySpeed) -> None:
        """Set one canonical replay speed."""
        self._revision += 1
        self.session = self.session.model_copy(update={"speed": speed})

    @property
    def progress(self) -> ReplayProgress:
        """Return canonical current progress."""
        return ReplayProgress(
            replay_id=self.session.replay_id,
            mission_id=self.session.mission_id,
            mission_time_us=self.clock.mission_time_us,
            total_time_us=max(1, self.total_time_us),
            frames_replayed=self.position,
            speed=self.session.speed,
            state=self.session.state,
        )

    async def _emit(self) -> ReplayProgress:
        progress = self.progress
        if self.progress_sink is not None:
            await self.progress_sink(progress)
        return progress
