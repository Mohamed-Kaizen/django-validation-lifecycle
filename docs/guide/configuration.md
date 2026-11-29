# Configuration

You can customize the behavior of `django-validation-lifecycle` by adding the `VALIDATION_LIFECYCLE` dictionary to your Django `settings.py`.

```python
# settings.py
VALIDATION_LIFECYCLE = {
    "AUTO_VALIDATE_ON_SAVE": True,
    "SYSTEM_CHECKS": True,
    "ASYNC_RULES_BEHAVIOR": "warn",
}
```

You only need to include the keys you want to change. The library merges your settings with the defaults.

## The Settings

### `AUTO_VALIDATE_ON_SAVE`
* **Type:** `bool`
* **Default:** `True`
* **What it does:** Controls whether `AutoValidateModelMixin` calls `full_clean()` inside `save()`.

**When to change it:** 
If you are running a large data migration or a bulk update script, running full validation on every single save can be slow. You can temporarily disable it to speed up the operation.

```python
# settings.py during a migration
VALIDATION_LIFECYCLE = {"AUTO_VALIDATE_ON_SAVE": False}
```

### `SYSTEM_CHECKS`
* **Type:** `bool`
* **Default:** `True`
* **What it does:** Enables or disables the custom Django system checks (`E001` through `E009`).

**When to change it:**
You should almost always leave this `True`. However, if you inherit a legacy codebase with hundreds of missing mixins and you need to boot the server before you can fix them, you can temporarily disable the checks so `manage.py runserver` doesn't crash.

### `ASYNC_RULES_BEHAVIOR`
* **Type:** `str` (`"skip"`, `"warn"`, or `"raise"`)
* **Default:** `"warn"`
* **What it does:** Determines what happens when you call **sync** `full_clean()` on a model that has **async** `@validate` rules. (Async rules can only run inside `afull_clean()` or `asave()`).

**When to change it:**
* Use `"warn"` (default) during development to remind you that a sync save is skipping async validation.
* Use `"raise"` in strict production environments where skipping async validation is a critical failure. (This will raise a `RuntimeError`).
* Use `"skip"` if you intentionally mix sync and async rules and want the sync path to silently ignore the async ones without spamming your logs.

```python
# settings.py (Strict Production Mode)
VALIDATION_LIFECYCLE = {"ASYNC_RULES_BEHAVIOR": "raise"}
```

## Configuration Errors

The library validates your configuration automatically. If you make a typo, Django's system checks will catch it:

* **`E005`**: `ASYNC_RULES_BEHAVIOR` is not set to a valid string.
* **`E006`**: A boolean setting was passed a string (e.g., `"True"` instead of `True`).
* **`E009`**: `VALIDATION_LIFECYCLE` is not a dictionary.
* **`W001`**: You included a key that doesn't exist (e.g., `AUTO_VALIDATE_ON_SAV` with a missing `E`).

See [System checks](checks.md) for the full list.