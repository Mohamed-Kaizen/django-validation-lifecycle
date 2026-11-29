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


class DecoratorModel(ValidationModelMixin, models.Model):
    """Used to test every @validate parameter independently."""

    name = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)

    # Transition tracking
    status = models.CharField(max_length=20, default="draft")
    published_at = models.DateTimeField(blank=True, null=True)

    # For testing order
    order_tracker = models.IntegerField(default=0)

    @validate("email")
    def email_must_be_company(self) -> None:
        # Changed from checking for "@" to checking for a domain
        if self.email and not self.email.endswith("@company.com"):
            raise ValidationError("Must be a @company.com email")

    @validate()  # No fields -> __all__
    def global_check(self) -> None:
        if self.name == "forbidden":
            raise ValidationError("Name cannot be forbidden")

    @validate("name", skip_if_blank=True)
    def name_no_spaces(self) -> None:
        if " " in self.name:
            raise ValidationError("No spaces allowed")

    @validate("status", when="status", is_now="published")
    def check_published(self) -> None:
        if not self.email:
            raise ValidationError("Need email to publish")

    @validate("status", when="status", was="draft")
    def check_left_draft(self) -> None:
        if self.status == "archived" and not self.name:
            raise ValidationError("Need name to archive")

    @validate("published_at", when="status", was="draft", is_now="published")
    def set_publish_date(self) -> None:
        import datetime
        from django.utils import timezone
        self.published_at = timezone.now()

    @validate("order_tracker", order=20)
    def order_second(self) -> None:
        if self.order_tracker > 0:
            raise ValidationError("Second")

    @validate("order_tracker", order=10)
    def order_first(self) -> None:
        if self.order_tracker > 0:
            raise ValidationError("First")

    @validate("name", "email")
    def check_combo(self) -> None:
        if self.name == "combo" and self.email:
            raise ValidationError("Cannot have both combo name and email")


class ManualMixinModel(ValidationModelMixin, models.Model):
    """Uses ValidationModelMixin — should NOT validate on save."""
    email = models.EmailField()

    @validate("email")
    def check_email(self) -> None:
        if not self.email.endswith("@company.com"):
            raise ValidationError("Must be @company.com")


class AutoMixinModel(AutoValidateModelMixin, models.Model):
    """Uses AutoValidateModelMixin — SHOULD validate on save."""
    email = models.EmailField()

    @validate("email")
    def check_email(self) -> None:
        if not self.email.endswith("@company.com"):
            raise ValidationError("Must be @company.com")


class BadFieldRefModel(ValidationModelMixin, models.Model):
    """Used to test E002 - references a field that doesn't exist."""
    name = models.CharField(max_length=10)

    @validate("does_not_exist")
    def check_field(self) -> None:
        pass


# Used to test the createsuperuser wrapper
# We use a normal user model so we don't mess with Django's auth models
class CustomUser(AutoValidateModelMixin, models.Model):
    username = models.CharField(max_length=100)
    email = models.EmailField()

    @validate("username")
    def check_username(self) -> None:
        if self.username == "admin":
            raise ValidationError("Username 'admin' is not allowed.")