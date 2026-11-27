"""Simulator command-line entry point."""

from argparse import ArgumentParser
from pathlib import Path

from garuda_can_gateway import CaptureFile, default_catalog
from garuda_contracts.mission import MissionProfile

from .simulator import MissionRunner, load_simulation_config


def main() -> None:
    """Create deterministic capture/truth artifacts and optionally transmit."""
    parser = ArgumentParser()
    parser.add_argument("--profile", choices=[x.value for x in MissionProfile], default="endurance")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--duration-us", type=int)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--socketcan")
    args = parser.parse_args()
    root = Path(__file__).parents[4]
    config = load_simulation_config(
        root / "config/missions/profiles-v1.yaml",
        MissionProfile(args.profile),
        args.seed,
        args.duration_us,
    )
    frames, truth = MissionRunner(default_catalog(), config).run()
    CaptureFile.write(args.capture, frames)
    args.truth.write_bytes(truth)
    if args.socketcan:
        from garuda_can_gateway.adapters import SocketCanAdapter

        adapter = SocketCanAdapter(args.socketcan)
        for frame in frames:
            adapter.send(frame)


if __name__ == "__main__":
    main()
