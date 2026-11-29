"""Friendly createsuperuser wrapper.

To use, create ``accounts/management/commands/createsuperuser.py``::

    from validation_lifecycle.contrib.createsuperuser import Command
"""

from django.contrib.auth.management.commands import createsuperuser
from django.core.exceptions import ValidationError
from django.core.management.base import CommandError


class Command(createsuperuser.Command):
    """Wraps Django's createsuperuser to convert ValidationError to CommandError."""

    def handle(self, *args, **options):
        try:
            return super().handle(*args, **options)
        except ValidationError as exc:
            messages = exc.message_dict or {"__all__": exc.messages}
            raise CommandError(f"Invalid user data: {messages}") from exc
