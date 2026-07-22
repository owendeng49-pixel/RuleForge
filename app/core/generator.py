from __future__ import annotations

import itertools
import uuid
from datetime import date, timedelta
from typing import Any

from .engine import execute_rules


def _leaf_conditions(node: dict[str, Any]) -> list[dict[str, Any]]:
    if "conditions" not in node:
        return [node]
    result: list[dict[str, Any]] = []
    for child in node.get("conditions", []):
        result.extend(_leaf_conditions(child))
    return result


def _unique(values: list[Any]) -> list[Any]:
    result: list[Any] = []
    seen: set[str] = set()
    for value in values:
        key = repr(value)
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def candidate_values(definition: dict[str, Any], rules: list[dict[str, Any]]) -> list[Any]:
    name = definition.get("name")
    kind = definition.get("type", "text")
    values: list[Any] = [definition.get("default")]
    if kind == "boolean":
        values.extend([False, True])
    elif kind == "select":
        values.extend(definition.get("options") or [])
    elif kind == "number":
        values.extend([0, 1, -1])
    elif kind == "text":
        values.extend(["", "example", "EXAMPLE"])
    elif kind == "date":
        today = date.today()
        values.extend([(today - timedelta(days=1)).isoformat(), today.isoformat(), (today + timedelta(days=1)).isoformat()])

    for rule in rules:
        for condition in _leaf_conditions(rule.get("when", {})):
            if condition.get("field") != name:
                continue
            value = condition.get("value")
            operator = condition.get("operator")
            if kind == "number" and isinstance(value, (int, float)):
                values.extend([value - 1, value, value + 1])
            elif kind == "date" and isinstance(value, str):
                try:
                    parsed = date.fromisoformat(value[:10])
                    values.extend([(parsed - timedelta(days=1)).isoformat(), parsed.isoformat(), (parsed + timedelta(days=1)).isoformat()])
                except ValueError:
                    values.append(value)
            elif operator in {"in", "not_in"} and isinstance(value, list):
                values.extend(value)
            else:
                values.append(value)
    return [value for value in _unique(values) if value is not None]


def generate_tests(inputs: list[dict[str, Any]], rules: list[dict[str, Any]], limit: int = 60) -> list[dict[str, Any]]:
    if not inputs:
        return []
    candidates = {item["name"]: candidate_values(item, rules)[:8] for item in inputs if item.get("name")}
    base = {item["name"]: item.get("default") for item in inputs if item.get("name")}
    tests: list[dict[str, Any]] = []

    def add_case(name: str, values: dict[str, Any], category: str) -> None:
        if len(tests) >= limit:
            return
        fingerprint = repr(sorted(values.items()))
        if any(test.get("fingerprint") == fingerprint for test in tests):
            return
        tests.append({
            "id": str(uuid.uuid4()),
            "name": name,
            "category": category,
            "inputs": values,
            "expected": {},
            "fingerprint": fingerprint,
        })

    add_case("Default values", dict(base), "baseline")
    for field, values in candidates.items():
        for value in values:
            case = dict(base)
            case[field] = value
            add_case(f"{field} = {value!r}", case, "boundary")

    important_fields = [name for name, values in candidates.items() if len(values) > 1][:5]
    for left, right in itertools.combinations(important_fields, 2):
        for left_value, right_value in itertools.product(candidates[left][:3], candidates[right][:3]):
            case = dict(base)
            case[left], case[right] = left_value, right_value
            add_case(f"{left}={left_value!r}, {right}={right_value!r}", case, "pairwise")
            if len(tests) >= limit:
                break
        if len(tests) >= limit:
            break

    for test in tests:
        test.pop("fingerprint", None)
    return tests


def run_tests(tests: list[dict[str, Any]], inputs: list[dict[str, Any]], rules: list[dict[str, Any]]) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    counts = {"passed": 0, "failed": 0, "observed": 0, "invalid": 0}
    fired_rule_ids: set[str] = set()
    for test in tests:
        execution = execute_rules(test.get("inputs", {}), inputs, rules)
        expected = test.get("expected") or {}
        if not execution.get("ok"):
            status = "invalid"
            differences = execution.get("errors", [])
        elif not expected:
            status = "observed"
            differences = []
        else:
            differences = []
            for key, expected_value in expected.items():
                actual = execution.get("outputs", {}).get(key)
                if actual != expected_value:
                    differences.append({"field": key, "expected": expected_value, "actual": actual})
            status = "passed" if not differences else "failed"
        counts[status] += 1
        fired_rule_ids.update(execution.get("fired_rules", []))
        results.append({
            "id": test.get("id"),
            "name": test.get("name"),
            "category": test.get("category"),
            "status": status,
            "inputs": test.get("inputs", {}),
            "expected": expected,
            "outputs": execution.get("outputs", {}),
            "differences": differences,
            "conflicts": execution.get("conflicts", []),
        })
    enabled_rule_ids = {str(rule.get("id")) for rule in rules if rule.get("enabled", True)}
    coverage = 100 if not enabled_rule_ids else round(len(fired_rule_ids & enabled_rule_ids) / len(enabled_rule_ids) * 100)
    return {"results": results, "counts": counts, "rule_coverage": coverage, "covered_rules": sorted(fired_rule_ids)}
