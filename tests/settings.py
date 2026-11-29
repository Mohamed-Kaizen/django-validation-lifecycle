"""Minimal Django settings for running this package's test suite."""

SECRET_KEY = "django-validation-lifecycle-test-key"

DEBUG = False

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "validation_lifecycle",
    "tests.test_app",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    },
}

USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# test_app models have no migrations — pytest-django creates tables via schema_editor.
MIGRATION_MODULES = {"test_app": None}