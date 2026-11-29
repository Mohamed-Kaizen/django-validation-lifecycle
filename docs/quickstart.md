# Quickstart

## 1. Install

```bash
pip install django-validation-lifecycle
```

## 2. Add the app

```python
# settings.py
INSTALLED_APPS = [
    # ...
    "validation_lifecycle",
]
```

## 3. Subclass the mixin

```python
from django.core.exceptions import ValidationError
from django.db import models
from validation_lifecycle import AutoValidateModelMixin, validate


class Product(AutoValidateModelMixin, models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    @validate("price")
    def price_positive(self) -> None:
        if self.price <= 0:
            raise ValidationError("Price must be positive.")
```

`AutoValidateModelMixin` runs `full_clean()` on every `save()`.

If you only want validation inside `full_clean()` (no save-time hook),
use `ValidationModelMixin` instead.

## 4. Migrate and run

```bash
python manage.py makemigrations
python manage.py migrate
```

## 5. Audit existing rows (optional)

```bash
python manage.py vl_check
```

This walks every model that inherits `ValidationModelMixin` and reports
rows that fail their current rules.

## Next

- [Decorators](guide/decorators.md) — every `@validate(...)` option
- [Mixins](guide/mixins.md) — `ValidationModelMixin` vs `AutoValidateModelMixin`
- [Configuration](guide/configuration.md) — `VALIDATION_LIFECYCLE` settings
- [System checks](guide/checks.md) — error codes and fixes