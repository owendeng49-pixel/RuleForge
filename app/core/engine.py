from __future__ import annotations

import copy
import re
from dataclasses import dataclass, asdict
from datetime import date
from typing import Any

from .types import coerce_value, parse_date


@dataclass
class ConditionTrace:
    field: str
    operator: str
    expected: Any
    actual: Any
    passed: bool
    message: str


@dataclass
class RuleTrace:
    rule_id: str
    rule_name: str
    priority: int
    passed: bool
    conditions: list[dict[str, Any]]
    actions: list[dict[str, Any]]


def _resolve_action_value(action: dict[str, Any], context: dict[str, Any]) -> Any:
    source = action.get("source", "literal")
    if source == "field":
        return context.get(action.get("field"))
    return copy.deepcopy(action.get("value"))


def compare(actual: Any, operator: str, expected: Any) -> bool:
    if operator == "exists":
        return actual is not None and actual != ""
    if operator == "not_exists":
        return actual is None or actual == ""
    if operator == "is_true":
        return actual is True
    if operator == "is_false":
        return actual is False

    if operator in {"before", "after"}:
        left = parse_date(actual)
        right = parse_date(expected)
        if left is None or right is None:
            return False
        return left < right if operator == "before" else left > right

    if operator == "between":
        if not isinstance(expected, (list, tuple)) or len(expected) != 2:
            return False
        low, high = expected
        try:
            return low <= actual <= high
        except TypeError:
            left = parse_date(actual)
            low_date, high_date = parse_date(low), parse_date(high)
            return bool(left and low_date and high_date and low_date <= left <= high_date)

    if operator in {"gt", "gte", "lt", "lte"}:
        try:
            if operator == "gt":
                return actual > expected
            if operator == "gte":
                return actual >= expected
            if operator == "lt":
                return actual < expected
            return actual <= expected
        except TypeError:
            return False

    if operator == "eq":
        return actual == expected
    if operator == "neq":
        return actual != expected

    if operator in {"in", "not_in"}:
        container = expected if isinstance(expected, (list, tuple, set)) else [expected]
        result = actual in container
        return result if operator == "in" else not result

    actual_text = "" if actual is None else str(actual)
    expected_text = "" if expected is None else str(expected)
    if operator == "contains":
        return expected_text.lower() in actual_text.lower()
    if operator == "not_contains":
        return expected_text.lower() not in actual_text.lower()
    if operator == "starts_with":
        return actual_text.lower().startswith(expected_text.lower())
    if operator == "ends_with":
        return actual_text.lower().endswith(expected_text.lower())
    if operator == "regex":
        try:
            return re.search(expected_text, actual_text) is not None
        except re.error:
            return False
    return False


def evaluate_condition(node: dict[str, Any], context: dict[str, Any]) -> tuple[bool, list[dict[str, Any]]]:
    if "conditions" in node:
        mode = node.get("mode", "all")
        child_results: list[bool] = []
        traces: list[dict[str, Any]] = []
        for child in node.get("conditions", []):
            passed, child_traces = evaluate_condition(child, context)
            child_results.append(passed)
            traces.extend(child_traces)
        if not child_results:
            return True, traces
        return (all(child_results) if mode == "all" else any(child_results)), traces

    field = str(node.get("field", ""))
    operator = str(node.get("operator", "eq"))
    expected = node.get("value")
    actual = context.get(field)
    passed = compare(actual, operator, expected)
    message = f"{field} {operator} {expected!r} → {passed}"
    trace = ConditionTrace(field, operator, expected, actual, passed, message)
    return passed, [asdict(trace)]


def _apply_action(action: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    target = str(action.get("target", "")).strip()
    operation = action.get("operation", "set")
    value = _resolve_action_value(action, context)
    before = copy.deepcopy(context.get(target))

    if operation == "set":
        after = value
    elif operation == "append":
        base = before if isinstance(before, list) else ([] if before is None else [before])
        after = [*base, value]
    elif operation == "increment":
        after = (before or 0) + (value if value is not None else 1)
    elif operation == "decrement":
        after = (before or 0) - (value if value is not None else 1)
    elif operation == "multiply":
        after = (before or 0) * value
    else:
        raise ValueError(f"Unsupported action operation: {operation}")

    context[target] = after
    return {"target": target, "operation": operation, "before": before, "value": value, "after": after}


def validate_inputs(values: dict[str, Any], input_definitions: list[dict[str, Any]]) -> tuple[dict[str, Any], list[str]]:
    context: dict[str, Any] = {}
    errors: list[str] = []
    for definition in input_definitions:
        name = definition.get("name")
        if not name:
            continue
        raw = values.get(name, definition.get("default"))
        if definition.get("required") and raw in (None, ""):
            errors.append(f"{definition.get('label', name)} is required")
            continue
        if raw in (None, ""):
            context[name] = raw
            continue
        try:
            value = coerce_value(raw, definition.get("type", "text"))
            options = definition.get("options") or []
            if definition.get("type") == "select" and options and value not in options:
                errors.append(f"{definition.get('label', name)} must be one of: {', '.join(map(str, options))}")
            context[name] = value
        except ValueError as exc:
            errors.append(f"{definition.get('label', name)}: {exc}")
    for key, value in values.items():
        context.setdefault(key, value)
    return context, errors


def execute_rules(
    values: dict[str, Any],
    input_definitions: list[dict[str, Any]],
    rules: list[dict[str, Any]],
    initial_outputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    context, errors = validate_inputs(values, input_definitions)
    if errors:
        return {"ok": False, "errors": errors, "outputs": {}, "context": context, "trace": [], "conflicts": []}
    context.update(copy.deepcopy(initial_outputs or {}))
    original_input_names = {item.get("name") for item in input_definitions}
    trace: list[dict[str, Any]] = []
    writes: dict[tuple[int, str], list[dict[str, Any]]] = {}

    ordered = sorted(
        [rule for rule in rules if rule.get("enabled", True)],
        key=lambda rule: (int(rule.get("priority", 0)), str(rule.get("name", ""))),
    )
    for rule in ordered:
        passed, condition_traces = evaluate_condition(rule.get("when", {"mode": "all", "conditions": []}), context)
        action_traces: list[dict[str, Any]] = []
        selected_actions = rule.get("then", []) if passed else rule.get("else", [])
        for action in selected_actions:
            if not action.get("target"):
                continue
            action_trace = _apply_action(action, context)
            action_traces.append(action_trace)
            key = (int(rule.get("priority", 0)), action_trace["target"])
            writes.setdefault(key, []).append({
                "rule_id": rule.get("id"),
                "rule_name": rule.get("name"),
                "value": action_trace["after"],
            })
        trace.append(asdict(RuleTrace(
            rule_id=str(rule.get("id", "")),
            rule_name=str(rule.get("name", "Unnamed rule")),
            priority=int(rule.get("priority", 0)),
            passed=passed,
            conditions=condition_traces,
            actions=action_traces,
        )))

    conflicts: list[dict[str, Any]] = []
    for (priority, target), entries in writes.items():
        distinct = {repr(entry["value"]) for entry in entries}
        if len(distinct) > 1:
            conflicts.append({
                "priority": priority,
                "target": target,
                "writes": entries,
                "message": f"Rules at priority {priority} wrote conflicting values to {target}.",
            })

    outputs = {key: value for key, value in context.items() if key not in original_input_names}
    return {
        "ok": True,
        "errors": [],
        "outputs": outputs,
        "context": context,
        "trace": trace,
        "conflicts": conflicts,
        "fired_rules": [item["rule_id"] for item in trace if item["passed"]],
    }
