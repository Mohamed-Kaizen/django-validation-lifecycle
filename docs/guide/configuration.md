# Configuration

All settings live under `settings.VALIDATION_LIFECYCLE`:

```python
VALIDATION_LIFECYCLE = {
    "AUTO_VALIDATE_ON_SAVE": True,
    "SYSTEM_CHECKS": True,
    "ASYNC_RULES_BEHAVIOR": "warn",
}
```

| Key | Type | Default | Meaning |
|---|---|---|---|
| `AUTO_VALIDATE_ON_SAVE` | bool | `True` | Call `full_clean()` inside `save()`. |
| `SYSTEM_CHECKS` | bool | `True` | Enable `validation_lifecycle.*` system checks. |
| `ASYNC_RULES_BEHAVIOR` | `"skip"` / `"warn"` / `"raise"` | `"warn"` | What sync `full_clean()` does when async rules exist. |

## Validation errors

Unknown keys trigger system warning `W001`. Bad types trigger `E005` /
`E006` / `E009` — see [System checks](checks.md).