"""Verify committed registry hashes and feature compatibility."""

from pathlib import Path

from garuda_analytics import ArtifactRuntime, FeatureExtractor
from garuda_can_gateway import default_catalog

schema = FeatureExtractor(
    tuple(c.name for g in default_catalog().groups for c in g.channels)
).schema
model = ArtifactRuntime(Path("training/registry/phase3-v1"), schema)
print(f"verified {model.version}: {len(schema)} features")
