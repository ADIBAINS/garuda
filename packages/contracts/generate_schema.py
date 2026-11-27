"""Generate deterministic one-file-per-model JSON Schemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from garuda_contracts.registry import PUBLIC_MODELS

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "schema"


def normalize(value: Any) -> Any:
    """Recursively sort mapping keys and definitions for stable serialization."""
    if isinstance(value, dict):
        return {key: normalize(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [normalize(item) for item in value]
    return value


def generate(output: Path = OUTPUT) -> None:
    """Write exactly one stable JSON Schema file for every registered model."""
    output.mkdir(parents=True, exist_ok=True)
    expected: set[Path] = set()
    for model in PUBLIC_MODELS:
        target = output / f"{model.__name__}.json"
        expected.add(target)
        schema = model.model_json_schema(ref_template="#/$defs/{model}", mode="serialization")
        target.write_text(
            json.dumps(normalize(schema), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    for stale in output.glob("*.json"):
        if stale not in expected:
            stale.unlink()


if __name__ == "__main__":
    generate()
