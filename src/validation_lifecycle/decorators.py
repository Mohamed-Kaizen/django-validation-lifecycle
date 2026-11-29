"""Decorators for declarative validation rules."""

import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

_VALIDATE_ATTR = "_vl_validate_rule"

_VALIDATE_REMOVED = object()

_UNSET = object()


@dataclass(frozen=True)
class ValidateRule:
    """Metadata attached to a validation method."""

    method_name: str
    fields: tuple[str, ...] = ()
    order: int = 0
    has_changed: bool = False
    when: str | None = None
    was: Any = _UNSET
    is_now: Any = _UNSET
    skip_if_blank: bool = False
    is_async: bool = False


def validate(
    *fields: str,
    order: int = 0,
    has_changed: bool = False,
    when: str | None = None,
    was: Any = _UNSET,
    is_now: Any = _UNSET,
    skip_if_blank: bool = False,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Mark a method as a validation rule.

    If the decorated function is ``async def``, the rule is automatically
    treated as async. Async rules run only in ``afull_clean()`` / ``asave()``;
    sync ``full_clean()`` skips them per ``VALIDATION_LIFECYCLE["ASYNC_RULES_BEHAVIOR"]``.

    Args:
        *fields: Fields to attach errors to.
        order: Lower runs first.
        has_changed: Run only when at least one of ``fields`` changed
            (new instances always run).
        when: Watch this field for a transition.
        was: Run only if the ``when`` field's previous value equals this.
        is_now: Run only if the ``when`` field's current value equals this.
        skip_if_blank: Skip when any of ``fields`` is ``None`` or ``""``.
    """
    if has_changed and not fields:
        raise TypeError("@validate(has_changed=True) requires at least one field.")
    if when is None and (was is not _UNSET or is_now is not _UNSET):
        raise TypeError("`was` and `is_now` require `when=`.")
    if when is not None and has_changed:
        raise TypeError(
            "@validate: `has_changed` and `when` are mutually exclusive. "
            "`when` already implies the field changed.",
        )
    if when is not None and not fields:
        fields = (when,)
    if skip_if_blank and not fields:
        raise TypeError(
            "@validate(skip_if_blank=True) requires at least one field.",
        )

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        setattr(
            func,
            _VALIDATE_ATTR,
            ValidateRule(
                method_name=func.__name__,
                fields=fields,
                order=order,
                has_changed=has_changed,
                when=when,
                was=was,
                is_now=is_now,
                skip_if_blank=skip_if_blank,
                is_async=inspect.iscoroutinefunction(func),
            ),
        )
        return func

    return decorator



def no_validate(func):
    """Remove any ``@validate`` rule inherited from a parent class.

    Apply to a method that overrides a parent's decorated rule to remove
    the rule entirely from the subclass (and its descendants, unless they
    re-decorate with ``@validate``).

    Example::

        class Tenant(CustomUser):
            @no_validate
            def username_validate(self):
                return
    """
    setattr(func, _VALIDATE_ATTR, _VALIDATE_REMOVED)
    return func