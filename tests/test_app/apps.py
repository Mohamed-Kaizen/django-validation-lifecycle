from django.apps import AppConfig


class TestAppConfig(AppConfig):
    name = "tests.test_app"
    label = "vl_test_app"
    default_auto_field = "django.db.models.BigAutoField"