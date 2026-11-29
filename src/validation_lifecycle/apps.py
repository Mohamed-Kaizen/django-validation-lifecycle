"""App configuration for validation_lifecycle."""

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class ValidationLifecycleConfig(AppConfig):
    """Django app config — optional but enables system checks and commands."""

    name = "validation_lifecycle"
    verbose_name = _("Validation Lifecycle")
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        """Import checks module so Django discovers system checks."""
        from . import checks  # noqa: F401, PLC0415
