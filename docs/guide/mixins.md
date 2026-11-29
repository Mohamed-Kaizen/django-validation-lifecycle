# Mixins

The library provides two mixins. Which one you choose depends on **where** your data is coming from.

## `ValidationModelMixin` (For Forms & Serializers)

Runs `@validate` rules inside `full_clean()` and `afull_clean()`.
**Does NOT validate on `save()`.**

```python
from validation_lifecycle import ValidationModelMixin

class Product(ValidationModelMixin, models.Model):
    ...
```

### When to use it
Use this when you are using **Django Forms**, **DRF Serializers**, or **Django Admin**. 
These tools already call `instance.full_clean()` internally before saving. If you used `AutoValidateModelMixin` here, your rules would run *twice* (once by the form, once by `save()`). 

```python
# Because Product uses ValidationModelMixin, this does NOT validate:
product = Product(price=-5)
product.save() 

# But a Django Form will validate it automatically:
form = ProductForm(data={"price": -5})
form.is_valid()  # -> False (Form calls full_clean() under the hood)
```

## `AutoValidateModelMixin` (For APIs, Scripts, & Background Jobs)

Everything `ValidationModelMixin` does, **plus** it runs `full_clean()` inside `save()` and `asave()`.

```python
from validation_lifecycle import AutoValidateModelMixin

class Product(AutoValidateModelMixin, models.Model):
    ...
```

### When to use it
Use this for **REST APIs** (like FastAPI or Django Ninja), **management commands**, or **background tasks** (Celery) where there is no form layer. It guarantees that data can *never* be saved to the database if it breaks your rules.

```python
# This raises a ValidationError immediately!
product = Product(price=-5)
product.save() 
```

### How it handles `update_fields`
If you only save specific fields, `AutoValidateModelMixin` is smart enough to only validate those fields. 
```python
product.name = "New Name"
product.price = -5      # Invalid, but not being saved right now
product.save(update_fields=["name"]) # ✅ Passes! Price rule is skipped.
```

## Async behavior

If your model has `async def` rules:
* Sync `save()` / `full_clean()` will skip the async rules (or warn/raise depending on your settings).
* `await instance.asave()` / `afull_clean()` will run **both** sync and async rules.

## Disabling save-time validation

If you need to temporarily bypass save-time validation (e.g., during a data migration), you can disable it globally in settings:

```python
VALIDATION_LIFECYCLE = {
    "AUTO_VALIDATE_ON_SAVE": False
}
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