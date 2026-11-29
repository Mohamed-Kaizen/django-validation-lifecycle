"""Mixins that wire @validate rules into Django's validation lifecycle."""

from __future__ import annotations

import logging
from typing import Any

from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError

from .conf import vl_settings
from .decorators import _UNSET, ValidateRule
from .registry import collect_rules

logger = logging.getLogger("validation_lifecycle")


def _normalize(exc: ValidationError, fields: tuple[str, ...]) -> ValidationError:
    """Map a plain ValidationError to the rule's declared fields."""
    if hasattr(exc, "error_dict"):
        return exc
    if fields:
        return ValidationError(dict.fromkeys(fields, exc.messages))
    return exc


def _extract_exclude(args: tuple, kwargs: dict) -> set[str]:
    """Read ``exclude`` from full_clean's positional or keyword arguments."""
    exclude = kwargs.get("exclude")
    if exclude is None and args:
        exclude = args[0]
    return set(exclude or ())



class ValidationModelMixin:
    """Runs @validate methods inside full_clean() / afull_clean()."""

    _vl_rules_cache: list[ValidateRule] | None = None
    _vl_sync_rules_cache: list[ValidateRule] | None = None
    _vl_async_rules_cache: list[ValidateRule] | None = None
    _vl_initial: dict[str, Any] | None = None

    # ------------------------------------------------------------------
    # Rule discovery
    # ------------------------------------------------------------------
    @classmethod
    def _vl_get_rules(cls) -> list[ValidateRule]:
        if (
            "_vl_rules_cache" not in cls.__dict__
            or cls.__dict__["_vl_rules_cache"] is None
        ):
            cls._vl_rules_cache = collect_rules(cls)
        return cls._vl_rules_cache

    @classmethod
    def _vl_get_sync_rules(cls) -> list[ValidateRule]:
        if (
            "_vl_sync_rules_cache" not in cls.__dict__
            or cls.__dict__["_vl_sync_rules_cache"] is None
        ):
            cls._vl_sync_rules_cache = [
                r for r in cls._vl_get_rules() if not r.is_async
            ]
        return cls._vl_sync_rules_cache

    @classmethod
    def _vl_get_async_rules(cls) -> list[ValidateRule]:
        if (
            "_vl_async_rules_cache" not in cls.__dict__
            or cls.__dict__["_vl_async_rules_cache"] is None
        ):
            cls._vl_async_rules_cache = [r for r in cls._vl_get_rules() if r.is_async]
        return cls._vl_async_rules_cache

    def _vl_refresh_initial(self, update_fields: list[str] | None) -> None:
        """Advance the change-tracking snapshot after a successful save.

        If ``update_fields`` was given, only advance it for those fields —
        the rest of the instance may diverge from the DB and must keep their
        pre-save snapshot values so ``has_changed`` stays truthful.
        """
        if update_fields is None or self._vl_initial is None:
            self._vl_initial = self._vl_snapshot()
            return

        attname_to_name = {
            f.attname: f.name for f in self._meta.concrete_fields if f.attname != f.name
        }

        written = {attname_to_name.get(f, f) for f in update_fields}

        for f in self._meta.concrete_fields:
            if f.name in written:
                self._vl_initial[f.name] = getattr(self, f.attname)

    def _vl_presave_auto_fields(self) -> None:
        """Populate auto_now / auto_now_add on new instances before validation.

        Django sets these inside ``save_base`` (via ``Field.pre_save``), which
        runs *after* ``full_clean()``. Without this, rules on new instances see
        ``None`` for those fields.

        On updates we deliberately don't fire ``pre_save`` for ``auto_now``
        fields — doing so would make them look "changed" to ``has_changed``
        rules even though the user didn't modify anything.
        """
        if not self._state.adding:
            return

        for f in self._meta.concrete_fields:
            if getattr(f, "auto_now", False) or getattr(f, "auto_now_add", False):
                f.pre_save(self, add=True)

    # ------------------------------------------------------------------
    # Initial snapshot
    # ------------------------------------------------------------------
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._vl_initial = self._vl_snapshot()

    def _vl_snapshot(self) -> dict[str, Any]:
        # Skip deferred fields — accessing them would trigger a DB query.
        deferred = self.get_deferred_fields()
        return {
            f.name: getattr(self, f.attname)
            for f in self._meta.concrete_fields
            if f.attname not in deferred
        }

    def refresh_from_db(self, *args, **kwargs) -> None:
        super().refresh_from_db(*args, **kwargs)
        self._vl_initial = self._vl_snapshot()

    def _vl_has_changed(self, field_name: str) -> bool:
        if self._vl_initial is None or field_name not in self._vl_initial:
            return True
        return getattr(self, field_name) != self._vl_initial[field_name]

    def _vl_is_blank(self, field_name: str) -> bool:
        try:
            value = getattr(self, field_name)
        except AttributeError:
            return False
        return value is None or value == ""

    def _vl_exclude_from_update_fields(self, update_fields: list[str]) -> set[str]:
        """Compute full_clean's ``exclude`` from save()'s ``update_fields``.

        Translates FK attnames (``customer_id``) to field names (``customer``)
        so rules on the FK aren't silently skipped.
        """
        attname_to_name = {
            f.attname: f.name for f in self._meta.concrete_fields if f.attname != f.name
        }
        written = {attname_to_name.get(f, f) for f in update_fields}
        all_fields = {f.name for f in self._meta.concrete_fields}
        return all_fields - written

    # ------------------------------------------------------------------
    # Decision: should this rule run?
    # ------------------------------------------------------------------
    def _vl_should_run(self, rule: ValidateRule) -> bool:
        if rule.skip_if_blank and rule.fields:
            if any(self._vl_is_blank(f) for f in rule.fields):
                return False

        if rule.when is not None:
            return self._vl_check_when(rule)

        if not rule.has_changed:
            return True
        if self._state.adding:
            return True
        return any(self._vl_has_changed(f) for f in rule.fields)

    def _vl_check_when(self, rule: ValidateRule) -> bool:
        when_field = rule.when

        if rule.is_now is not _UNSET:
            if getattr(self, when_field) != rule.is_now:
                return False

        # Do we have a prior state to compare against?
        # False on create, OR when the field was deferred and never loaded.
        has_prior = (
            not self._state.adding
            and self._vl_initial is not None
            and when_field in self._vl_initial
        )

        if not has_prior:
            # `was` cannot match — no prior state to compare against.
            if rule.was is not _UNSET:
                return False
            return True

        if not self._vl_has_changed(when_field):
            return False

        if rule.was is not _UNSET:
            if self._vl_initial[when_field] != rule.was:
                return False

        return True

    # ------------------------------------------------------------------
    # Sync execution
    # ------------------------------------------------------------------
    def run_validations(self, exclude: set[str] | None = None) -> None:
        """Run sync rules and aggregate their errors."""
        exclude = exclude or set()
        errors: dict[str, list[str]] = {}
        for rule in self._vl_get_sync_rules():
            if exclude and rule.fields and any(f in exclude for f in rule.fields):
                continue
            if not self._vl_should_run(rule):
                continue
            method = getattr(self, rule.method_name)
            try:
                method()
            except ValidationError as exc:
                errors = _normalize(exc, rule.fields).update_error_dict(errors)
        if errors:
            raise ValidationError(errors)

    # ------------------------------------------------------------------
    # Async execution
    # ------------------------------------------------------------------
    async def arun_validations(self, exclude: set[str] | None = None) -> None:
        """Run async rules and aggregate their errors."""
        exclude = exclude or set()
        errors: dict[str, list[str]] = {}
        for rule in self._vl_get_async_rules():
            if exclude and rule.fields and any(f in exclude for f in rule.fields):
                continue
            if not self._vl_should_run(rule):
                continue
            method = getattr(self, rule.method_name)
            try:
                await method()
            except ValidationError as exc:
                errors = _normalize(exc, rule.fields).update_error_dict(errors)
        if errors:
            raise ValidationError(errors)

    # ------------------------------------------------------------------
    # Sync entry point
    # ------------------------------------------------------------------
    def full_clean(self, *args, **kwargs) -> None:
        self._vl_presave_auto_fields()
        exclude_set = _extract_exclude(args, kwargs)

        # If async rules exist, apply the configured behaviour.
        async_rules = self._vl_get_async_rules()
        if async_rules:
            behaviour = vl_settings.ASYNC_RULES_BEHAVIOR
            if behaviour == "raise":
                raise RuntimeError(
                    f"{self.__class__.__name__} has async validation rules "
                    f"but full_clean() is sync. Use `await instance.afull_clean()` "
                    f"instead, or set VALIDATION_LIFECYCLE['ASYNC_RULES_BEHAVIOR'] "
                    f"to 'warn' or 'skip'.",
                )
            if behaviour == "warn":
                logger.warning(
                    "%s.full_clean(): skipping async rule(s) %s — "
                    "call `await instance.afull_clean()` for full validation.",
                    self.__class__.__name__,
                    [r.method_name for r in async_rules],
                )
            # "skip" falls through silently.

        errors: dict[str, list[str]] = {}

        try:
            super().full_clean(*args, **kwargs)
        except ValidationError as exc:
            errors = exc.update_error_dict(errors)
            if hasattr(exc, "error_dict"):
                exclude_set |= set(exc.error_dict.keys())

        try:
            self.run_validations(exclude=exclude_set)
        except ValidationError as exc:
            errors = exc.update_error_dict(errors)

        if errors:
            raise ValidationError(errors)

    # ------------------------------------------------------------------
    # Async entry point
    # ------------------------------------------------------------------
    async def afull_clean(self, *args, **kwargs) -> None:
        """Async version of full_clean() — runs sync and async rules."""
        self._vl_presave_auto_fields()

        exclude_set = _extract_exclude(args, kwargs)

        errors: dict[str, list[str]] = {}

        # 1. Django's standard validation. `Model.full_clean` isn't async-safe
        # (validate_unique hits the DB), so run it through sync_to_async.
        # `super()` here skips our own sync override, so rules don't run
        # twice.
        try:
            await sync_to_async(super().full_clean)(*args, **kwargs)
        except ValidationError as exc:
            errors = exc.update_error_dict(errors)

            if hasattr(exc, "error_dict"):
                exclude_set |= set(exc.error_dict.keys())

        # 2. Sync @validate rules — via sync_to_async so rule bodies that
        # touch the ORM run in Django's sync-safe thread pool.
        try:
            await sync_to_async(self.run_validations)(exclude=exclude_set)
        except ValidationError as exc:
            errors = exc.update_error_dict(errors)


        # 3. Async @validate rules
        try:
            await self.arun_validations(exclude=exclude_set)
        except ValidationError as exc:
            errors = exc.update_error_dict(errors)

        if errors:
            raise ValidationError(errors)


class AutoValidateModelMixin(ValidationModelMixin):
    """Adds save()-time validation on top of ValidationModelMixin.

    Sync path: save() → full_clean() (async rules skipped per setting).
    Async path: await asave() → afull_clean() (all rules run).
    """

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if vl_settings.AUTO_VALIDATE_ON_SAVE:
            if update_fields is not None:
                exclude = self._vl_exclude_from_update_fields(update_fields)
                self.full_clean(exclude=exclude or None)
            else:
                self.full_clean()

        result = super().save(*args, **kwargs)

        self._vl_refresh_initial(update_fields)

        return result

    async def asave(self, *args, **kwargs):
        """Async save that runs async validation rules before writing."""
        update_fields = kwargs.get("update_fields")

        if vl_settings.AUTO_VALIDATE_ON_SAVE:
            if update_fields is not None:
                exclude = self._vl_exclude_from_update_fields(update_fields)
                await self.afull_clean(exclude=exclude or None)
            else:
                await self.afull_clean()

        result = await sync_to_async(super().save)(*args, **kwargs)

        self._vl_refresh_initial(update_fields)

        return result