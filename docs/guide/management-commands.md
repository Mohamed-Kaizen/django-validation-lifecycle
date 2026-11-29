# Management commands

`django-validation-lifecycle` provides two management commands to help you manage validation across your project.

---

## `vl_check` (Audit Database)

Over time, your validation rules might change (e.g., you add a new "reserved username" check). `vl_check` scans your **existing database rows** against your **current `@validate` rules** to find stale or invalid data.

### Usage

```bash
# Check all models that use the mixin
python manage.py vl_check

# Check a specific model (faster if you have a huge database)
python manage.py vl_check accounts.CustomUser

# Stop after finding 10 failures (useful for quick CI checks)
python manage.py vl_check --limit=10
```

### Output Example

```text
→ accounts.CustomUser
  ✗ pk=42: {'phone_number': ['Not recognized.']}
  ✗ pk=87: {'username': ['Reserved username.']}
  ✓ accounts.CustomUser done
→ shop.Product
  ✓ shop.Product done
1000 rows checked, 2 failures
```

### Key Features
* **Async-safe:** If a model has `async def` validation rules, `vl_check` automatically uses `afull_clean()` to ensure those rules actually run during the audit.
* **System Check Gate:** Before scanning rows, `vl_check` runs Django's system checks. If it finds a misconfigured model (e.g., `E001` or `E002`), it will refuse to run and tell you to fix the configuration first. This prevents you from auditing data against broken rules.

---

## `createsuperuser` (Wrapper)

Django's built-in `createsuperuser` command does not call `full_clean()` on the `User` model. If you added custom `@validate` rules to your user model (e.g., checking for disposable email domains), Django will happily save an invalid superuser and crash later.

We provide a drop-in wrapper that fixes this.

### How to use it

Create this exact file in your project:
`accounts/management/commands/createsuperuser.py`

```python
from validation_lifecycle.contrib.createsuperuser import Command  # noqa: F401
```

That's it. Now, when you run `python manage.py createsuperuser`, it will run your `@validate` rules. If they fail, it catches the `ValidationError` and prints a clean, friendly `CommandError` instead of a 50-line Python traceback.