import pytest
from django.core.exceptions import ValidationError

from tests.test_app.models import DecoratorModel


@pytest.mark.django_db
class TestFields:
    def test_single_field_error_routing(self):
        """A bare ValidationError routes to the @validate field."""
        # "test@example.com" is valid for Django, but fails our custom domain rule
        obj = DecoratorModel(email="test@example.com")
        with pytest.raises(ValidationError) as exc:
            obj.full_clean()
        assert "email" in exc.value.message_dict
        assert "Must be a @company.com email" in exc.value.message_dict["email"]

    def test_no_fields_error_routing(self):
        """@validate() with no fields routes to __all__."""
        obj = DecoratorModel(name="forbidden")
        with pytest.raises(ValidationError) as exc:
            obj.full_clean()
        assert "__all__" in exc.value.message_dict


@pytest.mark.django_db
class TestSkipIfBlank:
    def test_skips_when_blank(self):
        # name is blank, so name_no_spaces should not run
        obj = DecoratorModel(name="")
        obj.full_clean()  # Should not raise

    def test_runs_when_not_blank(self):
        obj = DecoratorModel(name="has space")
        with pytest.raises(ValidationError) as exc:
            obj.full_clean()
        assert "No spaces allowed" in exc.value.message_dict["name"]


@pytest.mark.django_db
class TestOrder:
    def test_errors_are_presented_in_order(self):
        """Lower order numbers run first, appearing first in the list."""
        obj = DecoratorModel(order_tracker=1)
        with pytest.raises(ValidationError) as exc:
            obj.full_clean()

        messages = exc.value.message_dict["order_tracker"]
        # order=10 (First) should execute before order=20 (Second)
        assert messages[0] == "First"
        assert messages[1] == "Second"


@pytest.mark.django_db
class TestTransitions:
    def test_is_now_transition(self):
        """Runs only when status becomes 'published'."""
        # Creating fresh -> status is 'draft'. check_published shouldn't fire.
        obj = DecoratorModel(email="", status="draft")
        obj.full_clean()  # Safe

        # Transition to 'published'
        obj.status = "published"
        with pytest.raises(ValidationError) as exc:
            obj.full_clean()
        assert "Need email to publish" in exc.value.message_dict["status"]

    def test_was_transition(self):
        """Runs only when status leaves 'draft'."""
        obj = DecoratorModel.objects.create(name="", status="draft")

        # Attempting to archive with no name
        obj.status = "archived"
        with pytest.raises(ValidationError) as exc:
            obj.full_clean()
        assert "Need name to archive" in exc.value.message_dict["status"]

    def test_was_and_is_now_transition(self):
        """Runs ONLY on the exact draft -> published transition."""
        obj = DecoratorModel.objects.create(status="draft")

        # Bypass the is_now rule by setting email
        obj.email = "test@company.com"
        obj.status = "published"
        obj.full_clean()

        # Verify the transition rule mutated the field
        assert obj.published_at is not None

    def test_was_does_not_run_on_create(self):
        """New objects have no previous state, so `was` rules must not run."""
        # Create a new object already in 'archived' status.
        # The rule check_left_draft has `was="draft"` which should never match.
        obj = DecoratorModel(name="", status="archived")
        obj.full_clean()  # Should not raise, even though name is empty

    def test_multiple_fields_error_routing(self):
        """A bare ValidationError routes to ALL declared fields."""
        obj = DecoratorModel(name="combo", email="test@company.com")
        with pytest.raises(ValidationError) as exc:
            obj.full_clean()

        # The error must appear on BOTH fields
        assert "Cannot have both combo name and email" in exc.value.message_dict["name"]
        assert "Cannot have both combo name and email" in exc.value.message_dict["email"]