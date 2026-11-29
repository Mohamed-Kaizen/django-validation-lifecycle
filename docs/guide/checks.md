# System checks

`validation_lifecycle` registers Django system checks. Run them with:

```bash
python manage.py check
```

| ID | Severity | Trigger |
|---|---|---|
| `E001` | Error | `@validate` rule on a model that doesn't inherit the mixin. |
| `E002` | Error | Rule references a field that doesn't exist. |
| `E003` | Error | `ValidationModelMixin` placed *after* `models.Model` in MRO. |
| `E004` | Error | `AutoValidateModelMixin` placed *after* `models.Model` in MRO. |
| `E005` | Error | `ASYNC_RULES_BEHAVIOR` is not `"skip"` / `"warn"` / `"raise"`. |
| `E006` | Error | A boolean setting is not a `bool`. |
| `E007` | Error | `async def clean()` — never awaited by Django. |
| `E008` | Error | `async def clean_<field>()` — never awaited. |
| `E009` | Error | `VALIDATION_LIFECYCLE` is not a dict. |
| `W001` | Warning | Unknown key inside `VALIDATION_LIFECYCLE`. |

## See also

- [Configuration](configuration.md) — the settings these checks validate
- [Decorators](decorators.md) — what triggers `E001` / `E002`
- [Mixins](mixins.md) — what triggers `E003` / `E004`