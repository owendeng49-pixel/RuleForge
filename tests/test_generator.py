from __future__ import annotations

from app.core.generator import candidate_values, generate_tests, run_tests


def test_number_candidates_include_rule_boundaries():
    definition = {"name": "amount", "type": "number", "default": 0}
    rules = [{"when": {"mode": "all", "conditions": [{"field": "amount", "operator": "gte", "value": 50}]}}]
    values = candidate_values(definition, rules)
    assert 49 in values and 50 in values and 51 in values


def test_date_candidates_include_adjacent_days():
    definition = {"name": "purchase_date", "type": "date", "default": "2026-01-01"}
    rules = [{"when": {"mode": "all", "conditions": [{"field": "purchase_date", "operator": "after", "value": "2026-05-10"}]}}]
    values = candidate_values(definition, rules)
    assert "2026-05-09" in values
    assert "2026-05-10" in values
    assert "2026-05-11" in values


def test_generator_respects_limit_and_deduplicates():
    inputs = [
        {"name": "a", "type": "number", "default": 0},
        {"name": "b", "type": "boolean", "default": False},
    ]
    tests = generate_tests(inputs, [], limit=8)
    assert len(tests) <= 8
    fingerprints = {repr(sorted(test["inputs"].items())) for test in tests}
    assert len(fingerprints) == len(tests)


def test_run_tests_supports_observed_pass_and_fail():
    inputs = [{"name": "active", "type": "boolean", "required": True}]
    rules = [{"id": "r", "name": "R", "priority": 1, "enabled": True, "when": {"mode": "all", "conditions": [{"field": "active", "operator": "is_true", "value": None}]}, "then": [{"target": "result", "operation": "set", "value": "yes"}]}]
    tests = [
        {"id": "observed", "name": "Observed", "inputs": {"active": False}, "expected": {}},
        {"id": "pass", "name": "Pass", "inputs": {"active": True}, "expected": {"result": "yes"}},
        {"id": "fail", "name": "Fail", "inputs": {"active": True}, "expected": {"result": "no"}},
    ]
    result = run_tests(tests, inputs, rules)
    assert result["counts"] == {"passed": 1, "failed": 1, "observed": 1, "invalid": 0}
    assert result["rule_coverage"] == 100
