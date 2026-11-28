"""Focused Phase 1 deterministic protocol tests."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from garuda_can_gateway import (
    CaptureFile,
    FrameError,
    MissionRegistry,
    RawCanFrame,
    ReorderGateway,
    decode,
    default_catalog,
    encode,
    sequence_after,
    telemetry,
)
from garuda_contracts.mission import MissionProfile
from garuda_simulator import FaultSpec, MissionRunner, SimulationConfig


def test_catalog_schedule_and_all_channels_round_trip() -> None:
    """Verify the named Phase 1 behavior."""
    catalog = default_catalog()
    config = SimulationConfig(MissionProfile.ENDURANCE, 1, 1_000_000)
    frames, _ = MissionRunner(catalog, config).run()
    registry = MissionRegistry()
    registry.register(config.mission_id)
    decoded = [decode(catalog, registry, frame) for frame in frames]
    assert len(frames) == 200 and {
        channel.name for item in decoded for channel in item.group.channels
    } == {channel.name for group in catalog.groups for channel in group.channels}


def test_determinism_profiles_faults_and_truth_isolation() -> None:
    """Verify the named Phase 1 behavior."""
    catalog = default_catalog()
    for profile in MissionProfile:
        for fault in [
            None,
            *[
                FaultSpec(name, onset_us=0, behavior="intermittent")
                for name in [
                    "misfire",
                    "injector_abnormality",
                    "cooling_degradation",
                    "lubrication_issue",
                    "sensor_failure",
                    "combustion_instability",
                    "abnormal_vibration",
                ]
            ],
        ]:
            config = SimulationConfig(profile, 3, 50_000, () if fault is None else (fault,))
            first = MissionRunner(catalog, config).run()
            second = MissionRunner(catalog, config).run()
            assert first == second
            assert b"faults" not in b"".join(frame.data for frame in first[0])
            assert first[1]


def test_crc_flags_unknown_duplicate_reorder_late_and_wrap() -> None:
    """Verify the named Phase 1 behavior."""
    catalog = default_catalog()
    config = SimulationConfig(MissionProfile.ENDURANCE, 2, 50_000)
    registry = MissionRegistry()
    registry.register(config.mission_id)
    values = tuple(1000 if c.name == "rpm" else 0.5 for c in catalog.by_name("core").channels)
    frame = encode(catalog, registry, config.mission_id, 1_000_000, 0, "core", values)
    bad = RawCanFrame(frame.can_id, frame.data[:-1] + bytes([frame.data[-1] ^ 1]))
    with pytest.raises(FrameError, match="crc"):
        decode(catalog, registry, bad)
    with pytest.raises(FrameError, match="can_flags"):
        decode(catalog, registry, RawCanFrame(frame.can_id, frame.data, False, True))
    with pytest.raises(FrameError, match="unknown_mission_key"):
        decode(catalog, MissionRegistry(), frame)
    gateway = ReorderGateway(catalog, registry)
    assert not gateway.ingest(frame).quarantined
    gateway.ingest(frame)
    newer = encode(catalog, registry, config.mission_id, 1_400_000, 2, "core", values)
    gateway.ingest(newer)
    middle = encode(catalog, registry, config.mission_id, 1_200_000, 1, "core", values)
    gateway.ingest(middle)
    late = encode(catalog, registry, config.mission_id, 1_000_000, 3, "core", values)
    assert gateway.ingest(late).quarantined
    assert (
        gateway.counters.duplicate == 1
        and gateway.counters.reordered == 1
        and gateway.counters.late == 1
    )
    assert sequence_after(0, 0xFFFFFFFF) and not sequence_after(0xFFFFFFFF, 0)


def test_capture_and_ingest_timestamp(tmp_path: Path) -> None:
    """Verify the named Phase 1 behavior."""
    catalog = default_catalog()
    config = SimulationConfig(MissionProfile.ENDURANCE, 1, 50_000)
    frames, _ = MissionRunner(catalog, config).run()
    path = tmp_path / "x.gcap"
    CaptureFile.write(path, frames)
    assert CaptureFile.read(path) == frames
    registry = MissionRegistry()
    registry.register(config.mission_id)
    now = datetime.now(UTC)
    sample = telemetry(decode(catalog, registry, frames[0]), now)[0]
    assert sample.mission_time_us == 0 and sample.metadata.ingest_timestamp == now
    assert sample.metadata.source_timestamp != sample.metadata.ingest_timestamp


def test_load_mode_is_exactly_one_thousand_fps() -> None:
    """Verify deterministic load schedule rate."""
    catalog = default_catalog()
    config = SimulationConfig(MissionProfile.ENDURANCE, 5, 1_000_000)
    frames, _ = MissionRunner(catalog, config, load_mode=True).run()
    assert len(frames) == 1_000


def test_socketcan_receive_keeps_garuda_crc_before_fd_padding() -> None:
    """Linux rounds FD payloads to a wire DLC, so remove only the wire padding."""
    from unittest.mock import Mock

    from garuda_can_gateway import CaptureFile
    from garuda_can_gateway.adapters import SocketCanAdapter

    path = Path("tests/fixtures/phase1/healthy_endurance.gcap")
    frame = next(raw for raw in CaptureFile.read(path) if len(raw.data) == 44)
    message = Mock(
        data=frame.data.ljust(48, b"\x00"),
        arbitration_id=frame.can_id,
        is_extended_id=True,
        is_fd=True,
    )
    adapter = SocketCanAdapter.__new__(SocketCanAdapter)
    adapter._bus = Mock()
    adapter._bus.recv.return_value = message
    assert adapter.receive_one(0) == frame
    message.data = frame.data + b"\x01\x00\x00\x00"
    received = adapter.receive_one(0)
    assert received is not None and received.data == message.data
