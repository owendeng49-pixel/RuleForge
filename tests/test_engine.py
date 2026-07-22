from __future__ import annotations

from app.core.engine import compare, execute_rules


def test_required_input_validation():
    result = execute_rules({}, [{"name": "age", "label": "Age", "type": "number", "required": True}], [])
    assert result["ok"] is False
    assert "Age is required" in result["errors"]


def test_input_coercion_and_select_validation():
    definitions = [
        {"name": "amount", "label": "Amount", "type": "number", "required": True},
        {"name": "tier", "label": "Tier", "type": "select", "required": True, "options": ["basic", "pro"]},
    ]
    valid = execute_rules({"amount": "12.5", "tier": "pro"}, definitions, [])
    invalid = execute_rules({"amount": "12", "tier": "enterprise"}, definitions, [])
    assert valid["context"]["amount"] == 12.5
    assert invalid["ok"] is False
    assert "must be one of" in invalid["errors"][0]


def test_high_priority_rule_wins():
    inputs = [{"name": "premium", "label": "Premium", "type": "boolean", "required": True}]
    rules = [
        {"id": "default", "name": "Default", "priority": 10, "enabled": True, "when": {"mode": "all", "conditions": []}, "then": [{"target": "price", "operation": "set", "value": 100}]},
        {"id": "premium", "name": "Premium", "priority": 100, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "premium", "operator": "is_true", "value": None}]}, "then": [{"target": "price", "operation": "set", "value": 80}]},
    ]
    result = execute_rules({"premium": True}, inputs, rules)
    assert result["outputs"]["price"] == 80
    assert [item["rule_id"] for item in result["trace"]] == ["default", "premium"]


def test_nested_boolean_conditions():
    inputs = [
        {"name": "tier", "type": "text", "required": True},
        {"name": "total", "type": "number", "required": True},
        {"name": "override", "type": "boolean", "required": True},
    ]
    rules = [{
        "id": "r1", "name": "Approval", "priority": 1, "enabled": True,
        "when": {"mode": "any", "conditions": [
            {"mode": "all", "conditions": [{"field": "tier", "operator": "eq", "value": "pro"}, {"field": "total", "operator": "gte", "value": 50}]},
            {"field": "override", "operator": "is_true", "value": None},
        ]},
        "then": [{"target": "approved", "operation": "set", "value": True}],
    }]
    assert execute_rules({"tier": "pro", "total": 60, "override": False}, inputs, rules)["outputs"]["approved"] is True
    assert execute_rules({"tier": "basic", "total": 10, "override": True}, inputs, rules)["outputs"]["approved"] is True
    assert "approved" not in execute_rules({"tier": "basic", "total": 10, "override": False}, inputs, rules)["outputs"]


def test_all_action_operations():
    rules = [{
        "id": "ops", "name": "Operations", "priority": 1, "enabled": True,
        "when": {"mode": "all", "conditions": []},
        "then": [
            {"target": "count", "operation": "set", "value": 2},
            {"target": "count", "operation": "increment", "value": 3},
            {"target": "count", "operation": "decrement", "value": 1},
            {"target": "count", "operation": "multiply", "value": 4},
            {"target": "labels", "operation": "append", "value": "checked"},
        ],
    }]
    result = execute_rules({}, [], rules)
    assert result["outputs"]["count"] == 16
    assert result["outputs"]["labels"] == ["checked"]


def test_action_can_copy_another_field():
    inputs = [{"name": "source", "type": "text", "required": True}]
    rules = [{
        "id": "copy", "name": "Copy", "priority": 1, "enabled": True,
        "when": {"mode": "all", "conditions": []},
        "then": [{"target": "destination", "operation": "set", "source": "field", "field": "source"}],
    }]
    assert execute_rules({"source": "hello"}, inputs, rules)["outputs"]["destination"] == "hello"


def test_runtime_conflict_for_equal_priority_writes():
    rules = [
        {"id": "a", "name": "A", "priority": 50, "enabled": True, "when": {"mode": "all", "conditions": []}, "then": [{"target": "status", "operation": "set", "value": "approved"}]},
        {"id": "b", "name": "B", "priority": 50, "enabled": True, "when": {"mode": "all", "conditions": []}, "then": [{"target": "status", "operation": "set", "value": "denied"}]},
    ]
    result = execute_rules({}, [], rules)
    assert len(result["conflicts"]) == 1
    assert result["conflicts"][0]["target"] == "status"


def test_comparison_operators():
    assert compare("Hello World", "contains", "world")
    assert compare("ABC-123", "regex", r"^[A-Z]+-\d+$")
    assert compare("2026-01-01", "before", "2026-01-02")
    assert compare(5, "between", [1, 5])
    assert compare("pro", "in", ["basic", "pro"])
    assert compare(None, "not_exists", None)
