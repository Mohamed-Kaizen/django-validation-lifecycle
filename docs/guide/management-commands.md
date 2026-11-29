# Management commands

## `vl_check`

Audit existing rows against current `@validate` rules.

```bash
python manage.py vl_check                       # all models
python manage.py vl_check accounts.CustomUser   # one model
python manage.py vl_check --limit=10            # stop after 10 failures
```

Output:

```
→ accounts.CustomUser
  ✗ pk=42: {'phone_number': ['Not recognized.']}
  ✓ accounts.CustomUser done
2 rows checked, 1 failures
```

`vl_check` first runs system checks and refuses to proceed if any
`validation_lifecycle.*` error is present. Fix those, then re-run.

## `createsuperuser` (optional)

Wrap Django's `createsuperuser` to convert `ValidationError` into a clean
`CommandError`:

```python
# accounts/management/commands/createsuperuser.py
from validation_lifecycle.contrib.createsuperuser import Command  # noqa: F401
```