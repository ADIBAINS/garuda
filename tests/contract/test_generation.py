"""Deterministic schema generation tests."""

import importlib.util
from pathlib import Path

from garuda_contracts.registry import PUBLIC_MODELS

GENERATOR_PATH = Path("packages/contracts/generate_schema.py")
SPEC = importlib.util.spec_from_file_location("garuda_generate_schema", GENERATOR_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
generate = MODULE.generate


def test_registry_is_sorted_and_unique() -> None:
    """Public model registry names are stable, sorted, and unique."""
    names = [model.__name__ for model in PUBLIC_MODELS]
    assert names == sorted(set(names))


def test_repeat_generation_is_byte_stable(tmp_path: Path) -> None:
    """Repeated schema generation produces byte-identical output."""
    generate(tmp_path)
    first = {path.name: path.read_bytes() for path in tmp_path.glob("*.json")}
    generate(tmp_path)
    second = {path.name: path.read_bytes() for path in tmp_path.glob("*.json")}
    assert first == second and len(first) == len(PUBLIC_MODELS)
