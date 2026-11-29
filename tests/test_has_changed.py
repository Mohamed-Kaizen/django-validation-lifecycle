import pytest

from tests.test_app.models import HasChangedModel


@pytest.mark.django_db
def test_has_changed_rule_does_not_rerun_after_unchanged_save(mocker):
    calls = mocker.patch(
        "tests.test_app.models._username_marker",
    )

    u = HasChangedModel.objects.create(
        username="alice", email="alice@example.com",
    )
    calls.reset_mock()          # ignore the create-time run

    # Unchanged save — rule must not run.
    u.save()
    assert calls.call_count == 0

    # Real change — rule must run exactly once.
    u.username = "bobby"
    u.save()
    assert calls.call_count == 1

    # Save again with no change — rule must not run.
    u.save()
    assert calls.call_count == 1

    # Same for full_clean() without save.
    u.full_clean()
    assert calls.call_count == 1


@pytest.mark.django_db
def test_update_fields_skips_untouched_field_validation(mocker):
    email_calls = mocker.patch(
        "tests.test_app.models._email_marker",
    )

    u = HasChangedModel.objects.create(
        username="alice", email="alice@example.com",
    )
    email_calls.reset_mock()

    u.email = "bob@example.com"   # in memory, not being written

    u.save(update_fields=["username"])

    assert email_calls.call_count == 0
    u.refresh_from_db()
    assert u.email == "alice@example.com"


@pytest.mark.django_db
def test_unchanged_field_is_still_validated_on_next_full_save(mocker):
    email_calls = mocker.patch(
        "tests.test_app.models._email_marker",
    )

    u = HasChangedModel.objects.create(
        username="alice", email="alice@example.com",
    )
    email_calls.reset_mock()

    # Change email in memory, save only username.
    u.email = "bob@example.com"
    u.save(update_fields=["username"])
    assert email_calls.call_count == 0

    # Full save: email IS being written now, so it MUST be validated.
    u.save()
    assert email_calls.call_count == 1

    u.refresh_from_db()
    assert u.email == "bob@example.com"