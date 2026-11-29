from validation_lifecycle.registry import collect_rules
from tests.test_app.models import (
    ChildRemoved,
    ChildRestored,
    Parent,
)


def test_parent_has_rule():
    assert [r.method_name for r in collect_rules(Parent)] == ["check_name"]


def test_no_validate_removes_inherited_rule():
    assert collect_rules(ChildRemoved) == []


def test_redecorating_after_no_validate_restores_rule():
    assert [r.method_name for r in collect_rules(ChildRestored)] == ["check_name"]