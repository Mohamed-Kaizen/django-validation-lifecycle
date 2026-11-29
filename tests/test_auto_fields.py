import pytest

from tests.test_app.models import AutoTimestamped


@pytest.mark.django_db
def test_create_populates_auto_now_add_before_validation():
    obj = AutoTimestamped.objects.create(name="x")
    assert obj.created_at is not None


@pytest.mark.django_db
def test_manual_full_clean_sees_auto_now_add():
    obj = AutoTimestamped(name="x")
    obj.full_clean()
    assert obj.created_at is not None


@pytest.mark.django_db
def test_auto_now_not_fired_during_validation_on_update():
    obj = AutoTimestamped.objects.create(name="x")
    original = obj.updated_at
    obj.full_clean()
    assert obj.updated_at == original