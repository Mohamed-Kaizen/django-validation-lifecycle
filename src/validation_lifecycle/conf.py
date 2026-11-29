"""Settings for validation_lifecycle.

Users configure via ``settings.VALIDATION_LIFECYCLE``::

    VALIDATION_LIFECYCLE = {
        "AUTO_VALIDATE_ON_SAVE": True,
        "SYSTEM_CHECKS": True,
        "ASYNC_RULES_BEHAVIOR": "warn",
    }
"""

from __future__ import annotations

from typing import Any

from django.conf import settings

DEFAULTS: dict[str, Any] = {
    # Whether AutoValidateModelMixin calls full_clean() in save().
    "AUTO_VALIDATE_ON_SAVE": True,
    # Whether to run system checks at startup.
    "SYSTEM_CHECKS": True,
    # What full_clean() (sync) does when async rules exist on the model:
    #   "skip"  — silently skip async rules
    #   "warn"  — log a warning and skip (default)
    #   "raise" — raise RuntimeError (strict mode)
    "ASYNC_RULES_BEHAVIOR": "warn",
}


class ValidationLifecycleSettings:
    """Lazy settings reader — respects ``override_settings`` in tests."""

    def __init__(self, defaults: dict[str, Any] | None = None) -> None:
        self.defaults = {**DEFAULTS, **(defaults or {})}

    @property
    def user_settings(self) -> dict[str, Any]:
        return getattr(settings, "VALIDATION_LIFECYCLE", {}) or {}

    def __getattr__(self, attr: str) -> Any:
        if attr not in self.defaults:
            raise AttributeError(f"Invalid ValidationLifecycle setting: {attr!r}")
        return self.user_settings.get(attr, self.defaults[attr])


vl_settings = ValidationLifecycleSettings()
