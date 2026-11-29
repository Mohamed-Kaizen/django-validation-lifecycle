"""System checks for common misconfigurations."""

from __future__ import annotations

import inspect

from django.apps import apps
from django.core import checks
from django.db import models

from .conf import DEFAULTS, vl_settings
from .decorators import _VALIDATE_ATTR, _VALIDATE_REMOVED, ValidateRule
from .mixins import AutoValidateModelMixin, ValidationModelMixin


# ---------------------------------------------------------------------------
# Error / Warning factories
#
# ``checks.Error`` and ``checks.Warning`` are plain dataclasses — they do not
# template their messages, so we construct a fresh instance at each use-site
# with the message already formatted.
# ---------------------------------------------------------------------------
def _e001(model: str) -> checks.Error:
    return checks.Error(
        f"Model {model} defines @validate rules (directly or via abstract/mixin "
        f"ancestors) but does not inherit from ValidationModelMixin or "
        f"AutoValidateModelMixin, so the rules will never run.",
        id="validation_lifecycle.E001",
    )


def _e002(model: str, method: str, field: str) -> checks.Error:
    return checks.Error(
        f"Validation rule {method} on {model} references field '{field}' "
        f"which does not exist on the model.",
        id="validation_lifecycle.E002",
    )


def _e003(model: str) -> checks.Error:
    return checks.Error(
        f"Model {model} inherits from ValidationModelMixin but places it "
        f"AFTER the model base class in its MRO (e.g. `class Foo(models.Model, "
        f"ValidationModelMixin)`). The mixin's full_clean() is bypassed; move "
        f"the mixin before the model base.",
        id="validation_lifecycle.E003",
    )


def _e004(model: str) -> checks.Error:
    return checks.Error(
        f"Model {model} inherits from AutoValidateModelMixin but places it "
        f"AFTER the model base class in its MRO. The mixin's save() is "
        f"bypassed; move the mixin before the model base.",
        id="validation_lifecycle.E004",
    )


def _e005(value) -> checks.Error:
    return checks.Error(
        f"VALIDATION_LIFECYCLE['ASYNC_RULES_BEHAVIOR'] must be one of "
        f"'skip', 'warn', or 'raise'; got {value!r}.",
        id="validation_lifecycle.E005",
    )


def _e006(key: str, expected: str, got_type: str) -> checks.Error:
    return checks.Error(
        f"VALIDATION_LIFECYCLE['{key}'] must be {expected}; got {got_type}.",
        id="validation_lifecycle.E006",
    )


def _e007(model: str) -> checks.Error:
    return checks.Error(
        f"Model {model} defines `async def clean()`. Django's full_clean() "
        f"calls clean() synchronously — the coroutine is never awaited and the "
        f"body never runs. Use a `@validate` rule (sync or async) instead.",
        id="validation_lifecycle.E007",
    )


def _e008(model: str, field: str) -> checks.Error:
    return checks.Error(
        f"Model {model} defines `async def clean_{field}()`. Django's "
        f"clean_fields() calls it synchronously — the coroutine is never "
        f"awaited. Use a sync clean_{field}() or a `@validate` rule instead.",
        id="validation_lifecycle.E008",
    )


def _e009(got_type: str) -> checks.Error:
    return checks.Error(
        f"VALIDATION_LIFECYCLE must be a dict; got {got_type}.",
        id="validation_lifecycle.E009",
    )


def _w001(key: str, valid: list[str]) -> checks.Warning:
    return checks.Warning(
        f"VALIDATION_LIFECYCLE contains unknown key {key!r}. "
        f"Valid keys: {valid}.",
        id="validation_lifecycle.W001",
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _iter_effective_rules(model):
    """Collect rules defined on ``model``, its plain mixins, and its abstract
    ancestors. Concrete parents are skipped — their rules get validated when
    ``apps.get_models()`` iterates them.

    Honors ``@no_validate`` (removal sentinel).
    """
    rules_by_name: dict[str, ValidateRule] = {}
    for base in reversed(model.__mro__):
        if base is not model:
            meta = getattr(base, "_meta", None)
            if meta is not None and not meta.abstract:
                # Concrete parent — its rules are checked on its own iteration.
                continue
        for name, attr in vars(base).items():
            rule = getattr(attr, _VALIDATE_ATTR, None)
            if rule is None:
                continue
            if rule is _VALIDATE_REMOVED:
                rules_by_name.pop(name, None)
            else:
                rules_by_name[name] = rule
    return rules_by_name


def _check_field_refs(model, method_name, rule):
    errors = []
    refs = list(rule.fields)
    if rule.when:
        refs.append(rule.when)
    for field_name in refs:
        try:
            model._meta.get_field(field_name)
        except Exception:
            errors.append(_e002(model._meta.label, method_name, field_name))
    return errors


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
@checks.register(checks.Tags.models)
def check_validate_rules(app_configs=None, **kwargs):
    """E001 (rules without mixin) and E002 (invalid field refs)."""
    if not vl_settings.SYSTEM_CHECKS:
        return []

    errors = []
    for model in apps.get_models():
        rules = _iter_effective_rules(model)
        if not rules:
            continue
        if not issubclass(model, ValidationModelMixin):
            errors.append(_e001(model._meta.label))
            continue
        for name, rule in rules.items():
            errors.extend(_check_field_refs(model, name, rule))
    return errors


@checks.register(checks.Tags.models)
def check_mixin_order(app_configs=None, **kwargs):
    """E003 / E004 — mixin placed after the model base in MRO."""
    if not vl_settings.SYSTEM_CHECKS:
        return []

    errors = []
    for model in apps.get_models():
        if not issubclass(model, ValidationModelMixin):
            continue

        # Identity comparison is precise: only flags the exact case where
        # Django's own implementation wins the MRO race. If the user overrides
        # full_clean/save themselves, they take responsibility and we don't
        # false-positive.
        if model.full_clean is models.Model.full_clean:
            errors.append(_e003(model._meta.label))
            continue

        if (
            issubclass(model, AutoValidateModelMixin)
            and model.save is models.Model.save
        ):
            errors.append(_e004(model._meta.label))
    return errors


@checks.register(checks.Tags.models)
def check_async_clean(app_configs=None, **kwargs):
    """E007 / E008 — async clean() / clean_<field>() silently no-op."""
    if not vl_settings.SYSTEM_CHECKS:
        return []

    errors = []
    for model in apps.get_models():
        if inspect.iscoroutinefunction(model.clean):
            errors.append(_e007(model._meta.label))

        seen = {"clean"}  # avoid double-checking the base name
        for base in reversed(model.__mro__):
            for name in vars(base):
                if not name.startswith("clean_") or name in seen:
                    continue
                seen.add(name)
                method = getattr(model, name, None)
                if method is not None and inspect.iscoroutinefunction(method):
                    errors.append(
                        _e008(model._meta.label, name[len("clean_"):]),
                    )
    return errors


@checks.register()  # no tags — settings check runs regardless of DB tag
def check_settings(app_configs=None, **kwargs):
    """E005 / E006 / E009 / W001 — VALIDATION_LIFECYCLE sanity.

    Deliberately not gated on SYSTEM_CHECKS — a typo'd setting is exactly the
    case where the user should still get feedback.
    """
    errors = []

    user_settings = vl_settings.user_settings
    if not isinstance(user_settings, dict):
        return [_e009(type(user_settings).__name__)]

    if not isinstance(vl_settings.AUTO_VALIDATE_ON_SAVE, bool):
        errors.append(
            _e006(
                "AUTO_VALIDATE_ON_SAVE",
                "a bool",
                type(vl_settings.AUTO_VALIDATE_ON_SAVE).__name__,
            ),
        )
    if not isinstance(vl_settings.SYSTEM_CHECKS, bool):
        errors.append(
            _e006(
                "SYSTEM_CHECKS",
                "a bool",
                type(vl_settings.SYSTEM_CHECKS).__name__,
            ),
        )

    behaviour = vl_settings.ASYNC_RULES_BEHAVIOR
    if behaviour not in ("skip", "warn", "raise"):
        errors.append(_e005(behaviour))

    for key in user_settings:
        if key not in DEFAULTS:
            errors.append(_w001(key, sorted(DEFAULTS.keys())))

    return errors