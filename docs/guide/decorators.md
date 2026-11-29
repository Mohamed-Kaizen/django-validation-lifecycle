# Decorators

## `@validate(...)`

Attach a validation rule to a model method.

```python
@validate(
    *fields,
    order=0,
    has_changed=False,
    when=None,
    was=_UNSET,
    is_now=_UNSET,
    skip_if_blank=False,
)
```

### `fields`

Field names the error should be attached to.

```python
@validate("email")
def email_ok(self): ...
```

Rules with no `fields` attach errors to `__all__` (non-field errors).

### `order`

Controls **error presentation order** when a field has multiple failures.
Lower runs first.

```python
@validate("email", order=10)
def normalize_first(self): ...

@validate("email", order=20)
def uniqueness(self): ...
```

### `has_changed`

Run only when at least one of `fields` changed since the last save.

```python
@validate("email", has_changed=True)
def email_ok(self): ...
```

New instances always run. On updates, the snapshot is refreshed after
`save()` so unchanged fields are skipped on subsequent saves.

### `skip_if_blank`

Skip the rule when any of `fields` is `None` or `""`.

```python
@validate("phone", skip_if_blank=True)
def phone_ok(self): ...
```

Requires at least one field.

### `when` / `was` / `is_now`

Reserved for state-transition rules. Semantics are not yet stabilized;
prefer `has_changed` for now.

### Async rules

Decorate an `async def` and it becomes an async rule automatically.

```python
@validate("email")
async def email_blacklist(self): ...
```

Async rules run only under `afull_clean()` / `asave()`. Sync `full_clean()`
skips them according to `VALIDATION_LIFECYCLE["ASYNC_RULES_BEHAVIOR"]`.

## `@no_validate`

Remove an inherited rule.

```python
from validation_lifecycle import no_validate


class Tenant(CustomUser):
    @no_validate
    def username_validate(self): ...
```

Child classes of `Tenant` inherit the removal unless they re-decorate
with `@validate`.