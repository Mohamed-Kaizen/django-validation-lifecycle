import pytest
from django.core.exceptions import ValidationError
from django.test import override_settings

from tests.test_app.models import ManualMixinModel, AutoMixinModel


@pytest.mark.django_db
class TestMixinDifferences:
    def test_manual_mixin_does_not_validate_on_save(self):
        """ValidationModelMixin lets invalid data hit the database."""
        obj = ManualMixinModel(email="bad-email@gmail.com")

        # This should NOT raise a ValidationError
        obj.save()

        assert ManualMixinModel.objects.count() == 1
        assert ManualMixinModel.objects.first().email == "bad-email@gmail.com"

    def test_auto_mixin_validates_on_save(self):
        """AutoValidateModelMixin blocks invalid data from hitting the DB."""
        obj = AutoMixinModel(email="bad-email@gmail.com")

        with pytest.raises(ValidationError) as exc:
            obj.save()

        assert "Must be @company.com" in exc.value.message_dict["email"]
        assert AutoMixinModel.objects.count() == 0

    def test_auto_mixin_valid_save(self):
        """AutoValidateModelMixin allows valid data."""
        obj = AutoMixinModel(email="valid@company.com")
        obj.save()

        assert AutoMixinModel.objects.count() == 1


@pytest.mark.django_db
class TestDisableAutoValidate:

    @override_settings(VALIDATION_LIFECYCLE={"AUTO_VALIDATE_ON_SAVE": False})
    def test_auto_mixin_respects_setting(self):
        """Turning off the setting allows invalid data to save."""
        obj = AutoMixinModel(email="bad-email@gmail.com")

        # This should NOT raise because the setting is False
        obj.save()

        assert AutoMixinModel.objects.count() == 1
        assert AutoMixinModel.objects.first().email == "bad-email@gmail.com"