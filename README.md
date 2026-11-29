[![PyPI version](https://badge.fury.io/py/django-validation-lifecycle.svg)](https://badge.fury.io/py/django-validation-lifecycle)
[![Documentation Status](https://github.com/Mohamed-Kaizen/django-validation-lifecycle/actions/workflows/docs.yml/badge.svg)](https://github.com/Mohamed-Kaizen/django-validation-lifecycle/actions/workflows/docs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
# django-validation-lifecycle

**Declarative validation rules for Django models.**

Stop scattering `clean()` methods and `full_clean()` calls across your
codebase. Describe rules on the model, get validation in `save()`,
system checks, and an audit command — for free.

## Install

```bash
pip install django-validation-lifecycle
```

Requires Python 3.12+ and Django 6.0+.

## Quick example

```python
from django.core.exceptions import ValidationError
from django.db import models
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

Add `"validation_lifecycle"` to `INSTALLED_APPS`, and you get:

- **Save-time validation** — `CustomUser.objects.create(...)` runs `full_clean()` before writing.
- **Change-aware rules** — `has_changed=True` skips the rule when the field didn't change.
- **System checks** — `python manage.py check` catches missing mixins, bad field refs, and async `clean()` traps.
- **Audit command** — `python manage.py vl_check` scans existing rows against current rules.
- **Async support** — `async def` rules run under `afull_clean()` / `asave()`.

## Features

- **Declarative** — rules live next to the fields they check.
- **Change-aware** — `has_changed=True` only fires on real changes.
- **Async-ready** — first-class support for `async def` rules.
- **Inheritance-friendly** — `@no_validate` removes an inherited rule.
- **Auditable** — `vl_check` scans existing data against current rules.
- **Safe by default** — system checks catch the common traps.

## Documentation

Full docs at **https://Mohamed-Kaizen.github.io/django-validation-lifecycle/**

- [Quickstart](https://Mohamed-Kaizen.github.io/django-validation-lifecycle/quickstart/)
- [Decorators reference](https://Mohamed-Kaizen.github.io/django-validation-lifecycle/guide/decorators/)
- [System checks](https://Mohamed-Kaizen.github.io/django-validation-lifecycle/guide/checks/)

## License

MIT