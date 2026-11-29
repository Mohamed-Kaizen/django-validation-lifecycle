import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import override_settings
from io import StringIO

from tests.test_app.models import AsyncSafeModel


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_afull_clean_runs_sync_rule_that_hits_db():
    obj = AsyncSafeModel(name="unique")
    await obj.afull_clean()  # must not raise SynchronousOnlyOperation


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_afull_clean_runs_async_rule():
    obj = AsyncSafeModel(name="forbidden")
    with pytest.raises(ValidationError) as exc:
        await obj.afull_clean()
    assert "forbidden" in str(exc.value)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_asave_uses_afull_clean():
    obj = AsyncSafeModel(name="forbidden")
    with pytest.raises(ValidationError):
        await obj.asave()


@override_settings(VALIDATION_LIFECYCLE={"SYSTEM_CHECKS": False})
@pytest.mark.django_db(transaction=True)
def test_vl_check_reports_async_rule_failures():
    AsyncSafeModel.objects.create(name="forbidden")   # would fail async rule
    AsyncSafeModel.objects.create(name="unique")      # valid

    out = StringIO()
    call_command("vl_check", "vl_test_app.AsyncSafeModel", stdout=out)

    output = out.getvalue()
    assert "1 failures" in output
    assert "forbidden" in output