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

Field names the error should be attached to. If a rule fails, the error message will appear on these fields in your form or serializer.

**Single field:**
```python
@validate("email")
def email_must_be_company_domain(self):
    if not self.email.endswith("@mycompany.com"):
        raise ValidationError("Must use a company email.")
```

**Multiple fields:**
If you pass multiple fields, the error will be attached to *all* of them.
```python
@validate("start_date", "end_date")
def dates_make_sense(self):
    if self.start_date > self.end_date:
        raise ValidationError("Start date must be before end date.")
```

**No fields:**
If you pass no fields, the error is attached to non-field errors (`__all__`).
```python
@validate()
def model_is_globally_valid(self):
    if self.type == "admin" and not self.is_superuser:
        raise ValidationError("Admin type requires superuser status.")
```

### `order`

Controls **execution order** and **error presentation order** when a field has multiple failures. Lower numbers run first. Default is `0`.

```python
@validate("email", order=10)
def normalize_email(self):
    # Runs first
    if self.email:
        self.email = self.email.strip().lower()

@validate("email", order=20)
def check_email_domain(self):
    # Runs second, sees the normalized email
    if self.email.endswith("@bad-domain.com"):
        raise ValidationError("This domain is blocked.")
```

### `has_changed`

Run only when at least one of the declared `fields` has changed since the last time the object was loaded from or saved to the database. **New instances always run.**

This is critical for expensive checks (network calls, heavy database queries) so you don't run them on every save.

```python
@validate("email", has_changed=True)
def check_email_against_blocklist(self):
    # If the user just updates their username, we don't want to 
    # hit the blocklist API again.
    if api.blocklist.check(self.email):
        raise ValidationError("This email is blocked.")
```

### `skip_if_blank`

Skip the rule entirely if any of the declared `fields` are `None` or `""`. This is perfect for optional profile fields.

```python
@validate("phone_number", skip_if_blank=True)
def validate_phone_format(self):
    # If phone_number is None or "", this rule never runs.
    if not self.phone_number.startswith("+"):
        raise ValidationError("Phone number must include country code (e.g. +123456789).")
```

### State transitions: `when`, `was`, `is_now`

These three parameters let you write rules that only fire during **specific state changes** (e.g., moving an order from "pending" to "shipped").

* `when`: The field you are watching.
* `was`: The value it *used to have* (before this save).
* `is_now`: The value it *has right now* (in memory).

*(Note: `when` is mutually exclusive with `has_changed=True`, because `when` already implies you are looking for a change).*

#### Example 1: Trigger only when entering a state (`is_now`)

Runs when the status changes **to** `"published"`. 

```python
@validate("status", when="status", is_now="published")
def check_ready_to_publish(self):
    # If status is "published", make sure we have a title.
    # This won't run if status is "draft".
    if not self.title:
        raise ValidationError("Cannot publish an article without a title.")
```

#### Example 2: Trigger only when leaving a state (`was`)

Runs when the status changes **away from** `"pending"`. 

```python
@validate("status", when="status", was="pending")
def check_cancellation_reason(self):
    # Status is no longer "pending". If they cancelled it, we need a reason.
    if self.status == "cancelled" and not self.cancellation_reason:
        raise ValidationError("You must provide a reason when cancelling.")
```

#### Example 3: Trigger on a specific transition (`was` + `is_now`)

Runs **only** when the status changes from `"draft"` directly to `"published"`. If it goes from "draft" to "archived", this does not run.

```python
@validate("published_at", when="status", was="draft", is_now="published")
def set_publish_date(self):
    # This rule fires at the exact moment of publishing.
    from django.utils import timezone
    if self.published_at is None:
        self.published_at = timezone.now()
```

*(Heads up: Because `was` requires a previous state, rules with `was=` will **never** run on brand-new objects. New objects don't have a "was" state).*

### Async rules

Decorate an `async def` method and it automatically becomes an async rule. 

```python
@validate("email")
async def check_email_deliverability(self):
    is_valid = await external_service.verify_email(self.email)
    if not is_valid:
        raise ValidationError("This email address is undeliverable.")
```

Async rules run only under `afull_clean()` / `asave()`. Sync `full_clean()` skips them based on your `VALIDATION_LIFECYCLE["ASYNC_RULES_BEHAVIOR"]` setting (default: `"warn"`).

---

## `@no_validate`

Remove an inherited `@validate` rule from a parent class.

```python
from validation_lifecycle import no_validate

class Tenant(CustomUser):
    # CustomUser has a username blocklist. Tenants use a different system,
    # so we remove the rule.
    @no_validate
    def username_validate(self):
        return
```

**Re-enabling it later:**
If a child class of `Tenant` needs the rule back, they can just re-decorate the method normally:

```python
class SpecialTenant(Tenant):
    @validate("username", has_changed=True)
    def username_validate(self):
        # Brand new logic for this specific subclass
        if self.username == "admin":
            raise ValidationError("Reserved.")
```