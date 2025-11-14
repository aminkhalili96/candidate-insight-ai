"""Central configuration helpers for feature flags and environment access."""

from __future__ import annotations

import os
from functools import lru_cache


def _str_to_bool(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


@lru_cache(maxsize=None)
def use_mock_data() -> bool:
    """Return True when mock/test mode is enabled."""

    return _str_to_bool(os.getenv("USE_MOCK_DATA"))


@lru_cache(maxsize=None)
def use_mock_llm() -> bool:
    """Prefer explicit USE_MOCK_LLM but fall back to USE_MOCK_DATA."""

    if "USE_MOCK_LLM" in os.environ:
        return _str_to_bool(os.getenv("USE_MOCK_LLM"))
    return use_mock_data()


def require_env(key: str) -> str:
    """Return an environment variable or raise a helpful error."""

    value = os.getenv(key)
    if value:
        return value
    raise EnvironmentError(
        f"Missing required environment variable '{key}'. Please update your .env file."
    )


@lru_cache(maxsize=None)
def fallback_to_mock_on_error() -> bool:
    """Return True when we should silently fall back to mock data on failure."""

    if "FALLBACK_TO_MOCK_ON_ERROR" in os.environ:
        return _str_to_bool(os.getenv("FALLBACK_TO_MOCK_ON_ERROR"))
    return True


@lru_cache(maxsize=None)
def use_profile_photo_proxy() -> bool:
    """Return True when profile photos should be routed through /profile-photo."""

    if "USE_PROFILE_PHOTO_PROXY" in os.environ:
        return _str_to_bool(os.getenv("USE_PROFILE_PHOTO_PROXY"))
    return True
