from __future__ import annotations

from app.core.analyzer import analyze_project


def codes(result):
    return [finding["code"] for finding in result["findings"]]


def test_detects_impossible_numeric_rule():
    inputs = [{"name": "age", "type": "number"}]
    rules = [{"id": "r", "name": "Impossible", "priority": 1, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "age", "operator": "gt", "value": 20}, {"field": "age", "operator": "lt", "value": 10}]}, "then": []}]
    result = analyze_project(inputs, rules)
    assert "UNREACHABLE_RULE" in codes(result)
    assert result["summary"]["error"] == 1


def test_detects_duplicate_rule():
    rule = {"id": "a", "name": "A", "priority": 1, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "x", "operator": "eq", "value": 1}]}, "then": [{"target": "y", "operation": "set", "value": 2}]}
    duplicate = {**rule, "id": "b", "name": "B"}
    assert "DUPLICATE_RULE" in codes(analyze_project([{"name": "x", "type": "number"}], [rule, duplicate]))


def test_detects_unknown_field_and_unused_input():
    inputs = [{"name": "known", "type": "number"}]
    rules = [{"id": "r", "name": "Unknown", "priority": 1, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "missing", "operator": "eq", "value": 1}]}, "then": []}]
    result = analyze_project(inputs, rules)
    assert "UNKNOWN_FIELD" in codes(result)
    assert "UNUSED_INPUT" in codes(result)


def test_detects_equal_priority_conflict():
    inputs = [{"name": "total", "type": "number"}]
    rules = [
        {"id": "a", "name": "A", "priority": 10, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "total", "operator": "gte", "value": 10}]}, "then": [{"target": "result", "operation": "set", "value": "A"}]},
        {"id": "b", "name": "B", "priority": 10, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "total", "operator": "lte", "value": 20}]}, "then": [{"target": "result", "operation": "set", "value": "B"}]},
    ]
    conflict = next(f for f in analyze_project(inputs, rules)["findings"] if f["code"] == "CONFLICTING_RULES")
    assert conflict["severity"] == "error"


def test_non_overlapping_rules_do_not_conflict():
    inputs = [{"name": "total", "type": "number"}]
    rules = [
        {"id": "a", "name": "A", "priority": 10, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "total", "operator": "lt", "value": 10}]}, "then": [{"target": "result", "operation": "set", "value": "A"}]},
        {"id": "b", "name": "B", "priority": 10, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "total", "operator": "gte", "value": 10}]}, "then": [{"target": "result", "operation": "set", "value": "B"}]},
    ]
    assert "CONFLICTING_RULES" not in codes(analyze_project(inputs, rules))


def test_detects_dependency_cycle():
    inputs = [{"name": "start", "type": "boolean"}]
    rules = [
        {"id": "a", "name": "A", "priority": 1, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "b_value", "operator": "eq", "value": 1}]}, "then": [{"target": "a_value", "operation": "set", "value": 1}]},
        {"id": "b", "name": "B", "priority": 2, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "a_value", "operator": "eq", "value": 1}]}, "then": [{"target": "b_value", "operation": "set", "value": 1}]},
    ]
    assert "DEPENDENCY_CYCLE" in codes(analyze_project(inputs, rules))


def test_clean_project_has_full_health():
    inputs = [{"name": "active", "type": "boolean"}]
    rules = [{"id": "r", "name": "R", "priority": 1, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "active", "operator": "is_true", "value": None}]}, "then": [{"target": "result", "operation": "set", "value": "yes"}]}]
    result = analyze_project(inputs, rules)
    assert result["health_score"] == 100
    assert result["findings"] == []
