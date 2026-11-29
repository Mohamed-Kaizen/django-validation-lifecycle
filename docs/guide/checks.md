# System checks

`validation_lifecycle` registers custom Django system checks. They run automatically when you start your server or run:

```bash
python manage.py check
```

If any of these fail, your app will refuse to start (just like any standard Django error). Here is what they mean and how to fix them.

---

### `E001` — Missing Mixin
**Trigger:** You put `@validate` rules on a model, but forgot to inherit from the mixin.

❌ **Bad:**
```python
class Product(models.Model):
    @validate("price")
    def check_price(self): ...
```
✅ **Fix:**
```python
from validation_lifecycle import ValidationModelMixin

class Product(ValidationModelMixin, models.Model):
    @validate("price")
    def check_price(self): ...
```

---

### `E002` — Field Does Not Exist
**Trigger:** You referenced a field in `@validate("field_name")` that isn't on the model.

❌ **Bad:**
```python
class Product(models.Model):
    price = models.IntegerField()

    @validate("prce")  # Typo!
    def check_price(self): ...
```
✅ **Fix:** Correct the spelling. (The same applies if you typo the field name in `when="field_name"`).

---

### `E003` / `E004` — Incorrect MRO Order
**Trigger:** You put `models.Model` *before* the mixin. Python resolves this left-to-right, meaning Django's default methods will override the mixin.

❌ **Bad:**
```python
class Product(models.Model, ValidationModelMixin): ...
```
✅ **Fix:** Always put the mixin first.
```python
class Product(ValidationModelMixin, models.Model): ...
```

---

### `E005` / `E006` / `E009` — Invalid Settings
**Trigger:** You made a typo in your `VALIDATION_LIFECYCLE` settings dictionary.

❌ **Bad:**
```python
VALIDATION_LIFECYCLE = {
    "AUTO_VALIDATE_ON_SAVE": "yes",        # E006: Must be a boolean, not a string
    "ASYNC_RULES_BEHAVIOR": "warning",     # E005: Must be "skip", "warn", or "raise"
}
VALIDATION_LIFECYCLE = ["not", "a", "dict"] # E009: Must be a dictionary
```
✅ **Fix:** Fix the types and spelling. See [Configuration](configuration.md).

---

### `E007` / `E008` — Async `clean()` Trap
**Trigger:** You defined `async def clean()` or `async def clean_<field>()`. Django calls these synchronously, meaning the coroutine is created but **never awaited**. Your validation logic silently does nothing.

❌ **Bad:**
```python
class Product(models.Model):
    async def clean(self):
        await some_async_check() # Never runs!
```
✅ **Fix:** If you need async validation, use the `@validate` decorator instead. 
```python
from validation_lifecycle import validate

class Product(models.Model):
    @validate("name")
    async def check_name(self):
        await some_async_check() # This works!
```

---

### `W001` — Unknown Setting Key
**Trigger:** You have an unknown key in `VALIDATION_LIFECYCLE`. (This is a Warning, not an Error, so the app will still start).
❌ **Bad:** `VALIDATION_LIFECYCLE = {"AUTO_VALIDATE_ON_SAV": False}` (Missing the `E`).
✅ **Fix:** Correct the spelling.