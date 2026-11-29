"""Audit existing rows against your current @validate rules.

Usage:
    python manage.py vl_check                       # all models
    python manage.py vl_check accounts.CustomUser   # one model
    python manage.py vl_check --limit=10            # stop after 10 failures
"""

from __future__ import annotations
import asyncio
from django.core.checks import run_checks
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from validation_lifecycle.mixins import ValidationModelMixin
from django.apps import apps

class Command(BaseCommand):
    help = "Run full_clean() over existing rows and report validation failures."

    def add_arguments(self, parser):
        parser.add_argument(
            "model",
            nargs="?",
            help="Specific model label (app_label.ModelName). Default: all.",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=0,
            help="Stop after N failures (0 = unlimited).",
        )

    def handle(self, *args, **options):
        # Run system checks first (if the app is installed).
        if "validation_lifecycle" in [c.name for c in apps.get_app_configs()]:
            check_errors = [
                e for e in run_checks() if e.id.startswith("validation_lifecycle.")
            ]
            if check_errors:
                for err in check_errors:
                    self.stderr.write(self.style.ERROR(f"[{err.id}] {err.msg}"))
                raise CommandError("Fix configuration errors first.")

        if options["model"]:
            try:
                model = apps.get_model(options["model"])
            except LookupError as exc:
                raise CommandError(str(exc)) from exc
            if not issubclass(model, ValidationModelMixin):
                raise CommandError(
                    f"{model._meta.label} does not inherit from ValidationModelMixin.",
                )
            models = [model]
        else:
            models = [
                m for m in apps.get_models() if issubclass(m, ValidationModelMixin)
            ]

        total, failures, limit = 0, 0, options["limit"]
        with asyncio.Runner() as runner:

            for model in models:
                self.stdout.write(self.style.MIGRATE_HEADING(f"→ {model._meta.label}"))
                has_async = bool(model._vl_get_async_rules())

                for instance in model.objects.all().iterator():
                    total += 1

                    try:
                        if has_async:
                            runner.run(instance.afull_clean())

                        else:
                            instance.full_clean()

                    except ValidationError as exc:
                        failures += 1

                        pk = instance.pk

                        self.stdout.write(

                        self.style.ERROR(f"  ✗ pk={pk}: {exc.message_dict}"))

                        if limit and failures >= limit:
                            self.stdout.write(self.style.WARNING("Reached --limit; stopping."))
                            summary = f"{total} rows checked, {failures} failures"
                            self.stdout.write(self.style.ERROR(summary))
                            return None

                self.stdout.write(self.style.SUCCESS(f"  ✓ {model._meta.label} done"))

        summary = f"{total} rows checked, {failures} failures"

        if failures:
            self.stdout.write(self.style.ERROR(summary))

        else:
            self.stdout.write(self.style.SUCCESS(summary))
