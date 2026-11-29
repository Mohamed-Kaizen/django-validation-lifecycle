import logging
import pytest
from django.test import override_settings

from tests.test_app.models import AsyncSafeModel


@pytest.mark.django_db
class TestAsyncRulesBehavior:
    def test_async_behavior_raise(self):
        """If setting is 'raise', sync full_clean() crashes on models with async rules."""
        obj = AsyncSafeModel(name="test")

        with override_settings(VALIDATION_LIFECYCLE={"ASYNC_RULES_BEHAVIOR": "raise"}):
            with pytest.raises(RuntimeError) as exc:
                obj.full_clean()

            assert "has async validation rules but full_clean() is sync" in str(exc.value)

    def test_async_behavior_warn(self, caplog):
        """If setting is 'warn', sync full_clean() logs a warning and skips."""
        obj = AsyncSafeModel(name="test")

        with override_settings(VALIDATION_LIFECYCLE={"ASYNC_RULES_BEHAVIOR": "warn"}):
            with caplog.at_level(logging.WARNING):
                obj.full_clean()  # Should not raise

            # Verify the warning was logged
            assert "skipping async rule(s)" in caplog.text
            assert "name_async_validate" in caplog.text

    def test_async_behavior_skip(self, caplog):
        """If setting is 'skip', sync full_clean() is silent."""
        obj = AsyncSafeModel(name="test")

        with override_settings(VALIDATION_LIFECYCLE={"ASYNC_RULES_BEHAVIOR": "skip"}):
            with caplog.at_level(logging.WARNING):
                obj.full_clean()  # Should not raise

            # Verify NO warning was logged
            assert "skipping async rule(s)" not in caplog.text


class TestSystemChecksSetting:
    def test_system_checks_can_be_disabled(self):
        """If SYSTEM_CHECKS is False, the checks should return an empty list."""
        from validation_lifecycle.checks import check_validate_rules

        # We need to create a broken model to test this properly
        from django.db import models
        from validation_lifecycle import validate

        class BrokenModel(models.Model):
            class Meta:
                app_label = "vl_test_app"

            @validate("name")
            def check_name(self): ...

        # With checks enabled (default), BrokenModel should trigger an error
        errors = check_validate_rules()
        assert any("BrokenModel" in str(e) for e in errors)

        # With checks disabled, it should be silent
        with override_settings(VALIDATION_LIFECYCLE={"SYSTEM_CHECKS": False}):
            errors = check_validate_rules()
            assert len(errors) == 0