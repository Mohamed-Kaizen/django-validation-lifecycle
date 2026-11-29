import pytest
from io import StringIO
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.core.exceptions import ValidationError

# Import your models
from tests.test_app.models import AsyncSafeModel, CustomUser
from validation_lifecycle.contrib.createsuperuser import Command as WrapperCommand
from django.contrib.auth.management.commands.createsuperuser import Command as DjangoCommand


@pytest.mark.django_db(transaction=True)
class TestVlCheckCommand:

    def test_vl_check_respects_limit(self):
        """vl_check --limit stops after N failures."""
        # Use bulk_create to bypass save() validation and force bad data into DB
        AsyncSafeModel.objects.bulk_create([
            AsyncSafeModel(name="forbidden"),
            AsyncSafeModel(name="forbidden"),
            AsyncSafeModel(name="forbidden"),
        ])

        out = StringIO()
        # Run with --limit=2
        with override_settings(VALIDATION_LIFECYCLE={"SYSTEM_CHECKS": False}):
            call_command("vl_check", "vl_test_app.AsyncSafeModel", "--limit=2", stdout=out)

        output = out.getvalue()
        # It should find 2, then stop.
        assert "Reached --limit; stopping." in output
        assert "2 failures" in output

    def test_vl_check_blocks_on_system_check_errors(self):
        """vl_check refuses to run if system checks fail."""
        out = StringIO()
        err = StringIO()

        # We intentionally do NOT override SYSTEM_CHECKS, so the broken models
        # in test_app will trigger an E001/E002 error.
        with pytest.raises(CommandError) as exc:
            call_command("vl_check", stdout=out, stderr=err)

        assert "Fix configuration errors first." in str(exc.value)
        assert "validation_lifecycle.E" in err.getvalue()


class TestCreateSuperuserWrapper:

    def test_wrapper_catches_validation_error(self, monkeypatch):
        """The wrapper turns a ValidationError into a CommandError."""

        # 1. Create a fake user that will fail validation
        user = CustomUser(username="admin", email="admin@example.com")

        # 2. We mock Django's actual handle() to raise a ValidationError
        # instead of trying to prompt for input.
        def mock_handle(*args, **kwargs):
            user.full_clean()  # This will raise ValidationError("Username 'admin'...")

        monkeypatch.setattr(DjangoCommand, "handle", mock_handle)

        # 3. Run our wrapper
        wrapper = WrapperCommand()
        with pytest.raises(CommandError) as exc:
            wrapper.handle()

        # 4. Assert it caught the error and formatted it nicely
        assert "Invalid user data" in str(exc.value)
        assert "Username 'admin' is not allowed." in str(exc.value)