# django-validation-lifecycle

**Declarative validation rules for Django models.**

Stop scattering `clean()` methods and `full_clean()` calls across your
codebase. Describe rules on the model, get validation in `save()`,
system checks, and an audit command — for free.

## What it looks like

```python
from django.db import models
from django.core.exceptions import ValidationError
from validation_lifecycle import AutoValidateModelMixin, validate


class CustomUser(AutoValidateModelMixin):
    username = models.CharField(max_length=100)
    email = models.EmailField()

    @validate("username", has_changed=True, skip_if_blank=True)
    def username_validate(self) -> None:
        if self.username.lower() in {"admin", "root"}:
            raise ValidationError("Reserved username.")

    @validate("email")
    def email_validate(self) -> None:
        if not self.email.endswith("@example.com"):
            raise ValidationError("Must be an @example.com address.")
```

That's it. `CustomUser.objects.create(...)` now validates before writing;
`python manage.py vl_check` audits existing rows; system checks catch
misconfigurations at startup.

## Highlights

- **Declarative** — rules live next to the fields they check.
- **Change-aware** — `has_changed=True` skips unchanged fields on save.
- **Async-ready** — `async def` rules run under `afull_clean()` / `asave()`.
- **Inheritance-friendly** — `@no_validate` removes an inherited rule.
- **Auditable** — `vl_check` scans existing rows against current rules.
- **Safe by default** — system checks catch missing mixins, bad field
  references, and async `clean()` traps.

## Install

```bash
pip install django-validation-lifecycle
```

Then read the [Quickstart](quickstart.md).