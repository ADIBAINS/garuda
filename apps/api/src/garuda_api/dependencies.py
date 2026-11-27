"""Shared API dependency declarations."""

from garuda_api.settings import Settings, get_settings


def settings_dependency() -> Settings:
    """Provide validated settings to request handlers."""
    return get_settings()
