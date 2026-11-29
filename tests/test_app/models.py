from django.core.exceptions import ValidationError
from django.db import models

from validation_lifecycle import AutoValidateModelMixin, ValidationModelMixin, no_validate, validate

def _username_marker(value: str) -> None:
    """No-op. Patched in tests to count invocations."""


def _email_marker(value: str) -> None:
    """No-op. Patched in tests to count invocations."""

class AutoTimestamped(AutoValidateModelMixin, models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @validate("created_at")
    def created_at_sane(self) -> None:
        from django.core.exceptions import ValidationError
        if self.created_at is None:
            raise ValidationError("created_at not yet set")



class HasChangedModel(AutoValidateModelMixin, models.Model):
    """Replacement for accounts.CustomUser in has_changed tests."""

    username = models.CharField(max_length=100)
    email = models.EmailField()

    @validate("username", has_changed=True, skip_if_blank=True)
    def username_validate(self) -> None:
        _username_marker(self.username)

    @validate("email", has_changed=True, skip_if_blank=True)
    def email_validate(self) -> None:
        _email_marker(self.email)


class AsyncSafeModel(AutoValidateModelMixin, models.Model):
    """Sync rule that hits the DB + async rule — exercises afull_clean()."""

    name = models.CharField(max_length=100)

    @validate("name")
    def name_unique_validate(self) -> None:
        qs = AsyncSafeModel.objects.filter(name=self.name)
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        if qs.exists():
            raise ValidationError("name already exists")

    @validate("name")
    async def name_async_validate(self) -> None:
        if self.name == "forbidden":
            raise ValidationError("forbidden")


class Parent(AutoValidateModelMixin, models.Model):
    """Registry test base — one @validate rule."""

    name = models.CharField(max_length=100)

    @validate("name")
    def check_name(self) -> None:
        if not self.name:
            raise ValidationError("blank")


class ChildRemoved(Parent):
    """Inherits Parent's rule but removes it via @no_validate."""

    class Meta:
        proxy = True

    @no_validate
    def check_name(self) -> None:
        return


class ChildRestored(ChildRemoved):
    """Inherits ChildRemoved (removal) but re-decorates the rule."""

    class Meta:
        proxy = True

    @validate("name")
    def check_name(self) -> None:
        if self.name == "forbidden":
            raise ValidationError("forbidden")




class AbstractWithRule(models.Model):
    """Abstract base with a @validate rule — used to test E001."""

    class Meta:
        abstract = True

    @validate("name")
    def name_ok(self) -> None:
        return


class ConcreteForgetsMixin(AbstractWithRule):
    """Concrete model that inherits rules but not the mixin — triggers E001."""

    name = models.CharField(max_length=10)


class ConcreteWithMixin(ValidationModelMixin, AbstractWithRule):
    """Concrete model that inherits both — no error."""

    name = models.CharField(max_length=10)


class BadOrderSave(models.Model, AutoValidateModelMixin):
    """Mixin after Model in MRO — triggers E003 / E004."""

    name = models.CharField(max_length=10)


class GoodOrderSave(AutoValidateModelMixin, models.Model):
    """Mixin before Model in MRO — no error."""

    name = models.CharField(max_length=10)


class AsyncCleanModel(ValidationModelMixin, models.Model):
    """async clean() / clean_<field>() — triggers E007 / E008."""

    name = models.CharField(max_length=10)
    email = models.EmailField()

    async def clean(self) -> None:
        return

    async def clean_email(self) -> None:
        return