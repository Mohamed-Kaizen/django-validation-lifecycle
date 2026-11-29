# Mixins

## `ValidationModelMixin`

Runs `@validate` rules inside `full_clean()` and `afull_clean()`.
Does **not** validate on `save()`.

```python
class Product(ValidationModelMixin, models.Model):
    ...
```

Use it when you want validation to happen only when *you* call
`full_clean()` — e.g. inside a form, serializer, or background job.

## `AutoValidateModelMixin`

Everything `ValidationModelMixin` does, plus `full_clean()` inside
`save()` / `asave()`.

```python
class Product(AutoValidateModelMixin, models.Model):
    ...
```

Disable save-time validation globally with:

```python
VALIDATION_LIFECYCLE = {"AUTO_VALIDATE_ON_SAVE": False}
```

## MRO order matters

Always put the mixin **before** the model base:

```python
# ✅ correct
class Product(AutoValidateModelMixin, models.Model): ...

# ❌ wrong — Django's full_clean wins the MRO race
class Product(models.Model, AutoValidateModelMixin): ...
```

The wrong form triggers system check `validation_lifecycle.E003` / `E004`.