"""Deterministic predictive analytics public API."""

from .engine import AnalyticsEngine, AnalyticsResult, degradation_indicator
from .features import FEATURE_VERSION, FeatureExtractor, FeatureVector
from .ml import ArtifactRuntime, CircuitBreaker, Inference, ModelArtifactError
from .rules import RuleHit, evaluate_rules

__all__ = [
    "AnalyticsEngine",
    "AnalyticsResult",
    "ArtifactRuntime",
    "CircuitBreaker",
    "FEATURE_VERSION",
    "FeatureExtractor",
    "FeatureVector",
    "Inference",
    "ModelArtifactError",
    "RuleHit",
    "degradation_indicator",
    "evaluate_rules",
]
__version__ = "0.3.0"
