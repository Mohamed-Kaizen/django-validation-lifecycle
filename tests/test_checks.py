from django.test import override_settings
from django.core.management import call_command
from io import StringIO
import pytest

from validation_lifecycle.checks import (
    check_async_clean,
    check_mixin_order,
    check_settings,
    check_validate_rules,
)


def _ids(errors):
    return {e.id for e in errors}


# ---------------------------------------------------------------------------
# Bug #6 — abstract-base rules
# ---------------------------------------------------------------------------
def test_abstract_rule_without_mixin_is_flagged():
    assert "validation_lifecycle.E001" in _ids(check_validate_rules())


def test_abstract_rule_with_mixin_is_fine():
    errors = [
        e
        for e in check_validate_rules()
        if "ConcreteWithMixin" in str(e)
    ]
    assert errors == []


# ---------------------------------------------------------------------------
# Bug #7 — MRO order
# ---------------------------------------------------------------------------
def test_mixin_after_model_is_flagged():
    ids = _ids(check_mixin_order())
    assert "validation_lifecycle.E003" in ids or "validation_lifecycle.E004" in ids


def test_correct_order_is_fine():
    errors = [e for e in check_mixin_order() if "GoodOrderSave" in str(e)]
    assert errors == []


# ---------------------------------------------------------------------------
# Bug #8 — settings validation
# ---------------------------------------------------------------------------
@override_settings(
    VALIDATION_LIFECYCLE={
        "ASYNC_RULES_BEHAVIOR": "warning",  # typo
    }
)
def test_bad_async_behaviour_is_flagged():
    ids = _ids(check_settings())
    assert "validation_lifecycle.E005" in ids


@override_settings(
    VALIDATION_LIFECYCLE={
        "AUTO_VALIDATE_ON_SAVE": "yes",  # string, not bool
    }
)
def test_bad_bool_setting_is_flagged():
    ids = _ids(check_settings())
    assert "validation_lifecycle.E006" in ids


@override_settings(
    VALIDATION_LIFECYCLE={
        "UNKNOWN_KEY": 1,
    }
)
def test_unknown_key_is_warned():
    ids = _ids(check_settings())
    assert "validation_lifecycle.W001" in ids


@override_settings(VALIDATION_LIFECYCLE=["not", "a", "dict"])
def test_non_dict_settings_is_flagged():
    ids = _ids(check_settings())
    assert "validation_lifecycle.E009" in ids


# ---------------------------------------------------------------------------
# Bug #9 — async clean()
# ---------------------------------------------------------------------------
def test_async_clean_is_flagged():
    ids = _ids(check_async_clean())
    assert "validation_lifecycle.E007" in ids
    assert "validation_lifecycle.E008" in ids


def test_bad_field_reference_is_flagged():
    """E002 triggers when @validate references a non-existent field."""
    ids = _ids(check_validate_rules())
    assert "validation_lifecycle.E002" in ids


@pytest.mark.django_db
def test_django_check_command_picks_up_errors():
    """Verify Django actually runs our checks and outputs them."""
    out = StringIO()
    err = StringIO()

    with pytest.raises(Exception) as exc:
        call_command("check", stdout=out, stderr=err)

    assert "SystemCheckError" in str(type(exc.value))

    # The formatted error list is passed into the exception message
    assert "validation_lifecycle.E002" in str(exc.value)