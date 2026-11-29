"""Rule discovery and caching."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .decorators import _VALIDATE_ATTR, _VALIDATE_REMOVED, ValidateRule

if TYPE_CHECKING:
    from django.db.models import Model


def collect_rules(cls: type[Model]) -> list[ValidateRule]:
    """Collect @validate rules from a model class and its bases.

    Walks MRO base→derived so subclasses override parents, then sorts by
    ``(order, method_name)`` for deterministic execution. A method decorated
    with ``@no_validate`` removes any inherited rule of the same name.
    """
    rules_by_name: dict[str, ValidateRule] = {}

    for base in reversed(cls.__mro__):

        for name, attr in base.__dict__.items():

            rule = getattr(attr, _VALIDATE_ATTR, None)

            if rule is None:
                continue

            if rule is _VALIDATE_REMOVED:
                rules_by_name.pop(name, None)

            else:
                rules_by_name[name] = rule

    return sorted(rules_by_name.values(), key=lambda r: (r.order, r.method_name))