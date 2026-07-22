from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import Any

from .types import SUPPORTED_ACTIONS, SUPPORTED_OPERATORS, SUPPORTED_TYPES


@dataclass
class Finding:
    code: str
    severity: str
    title: str
    message: str
    rule_ids: list[str]
    field: str | None = None


def _leaf_conditions(node: dict[str, Any]) -> list[dict[str, Any]]:
    if "conditions" not in node:
        return [node]
    leaves: list[dict[str, Any]] = []
    for child in node.get("conditions", []):
        leaves.extend(_leaf_conditions(child))
    return leaves


def _normalized_condition(node: dict[str, Any]) -> Any:
    if "conditions" in node:
        return (
            node.get("mode", "all"),
            tuple(sorted((_normalized_condition(child) for child in node.get("conditions", [])), key=repr)),
        )
    return (node.get("field"), node.get("operator"), repr(node.get("value")))


def _normalized_actions(actions: list[dict[str, Any]]) -> tuple[Any, ...]:
    return tuple(sorted((a.get("target"), a.get("operation", "set"), repr(a.get("value")), a.get("source", "literal"), a.get("field")) for a in actions))


def _simple_constraints(node: dict[str, Any]) -> dict[str, dict[str, Any]] | None:
    if "conditions" in node and node.get("mode", "all") != "all":
        return None
    leaves = _leaf_conditions(node)
    constraints: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "lower": None, "lower_inclusive": True, "upper": None, "upper_inclusive": True,
        "equals": None, "not_equals": set(), "allowed": None,
    })
    for condition in leaves:
        field = condition.get("field")
        operator = condition.get("operator")
        value = condition.get("value")
        if not field:
            continue
        c = constraints[field]
        if operator == "eq":
            if c["equals"] is not None and c["equals"] != value:
                c["impossible"] = True
            c["equals"] = value
        elif operator == "neq":
            c["not_equals"].add(repr(value))
        elif operator in {"gt", "gte"}:
            inclusive = operator == "gte"
            if c["lower"] is None or value > c["lower"] or (value == c["lower"] and not inclusive):
                c["lower"], c["lower_inclusive"] = value, inclusive
        elif operator in {"lt", "lte"}:
            inclusive = operator == "lte"
            if c["upper"] is None or value < c["upper"] or (value == c["upper"] and not inclusive):
                c["upper"], c["upper_inclusive"] = value, inclusive
        elif operator == "in":
            values = set(value if isinstance(value, list) else [value])
            c["allowed"] = values if c["allowed"] is None else c["allowed"] & values
        elif operator == "is_true":
            if c["equals"] is not None and c["equals"] is not True:
                c["impossible"] = True
            c["equals"] = True
        elif operator == "is_false":
            if c["equals"] is not None and c["equals"] is not False:
                c["impossible"] = True
            c["equals"] = False
    return constraints


def _constraints_impossible(constraints: dict[str, dict[str, Any]] | None) -> tuple[bool, str | None]:
    if constraints is None:
        return False, None
    for field, c in constraints.items():
        if c.get("impossible"):
            return True, field
        eq = c.get("equals")
        if eq is not None:
            if repr(eq) in c.get("not_equals", set()):
                return True, field
            if c.get("allowed") is not None and eq not in c["allowed"]:
                return True, field
            lower, upper = c.get("lower"), c.get("upper")
            try:
                if lower is not None and (eq < lower or (eq == lower and not c["lower_inclusive"])):
                    return True, field
                if upper is not None and (eq > upper or (eq == upper and not c["upper_inclusive"])):
                    return True, field
            except TypeError:
                pass
        lower, upper = c.get("lower"), c.get("upper")
        if lower is not None and upper is not None:
            try:
                if lower > upper or (lower == upper and (not c["lower_inclusive"] or not c["upper_inclusive"])):
                    return True, field
            except TypeError:
                pass
        if c.get("allowed") is not None and len(c["allowed"]) == 0:
            return True, field
    return False, None


def _constraints_overlap(a: dict[str, dict[str, Any]] | None, b: dict[str, dict[str, Any]] | None) -> bool:
    if a is None or b is None:
        return True
    combined: dict[str, dict[str, Any]] = {}
    fields = set(a) | set(b)
    for field in fields:
        ca = a.get(field, {})
        cb = b.get(field, {})
        equals = ca.get("equals") if ca.get("equals") is not None else cb.get("equals")
        if ca.get("equals") is not None and cb.get("equals") is not None and ca["equals"] != cb["equals"]:
            return False
        lower_candidates = [(ca.get("lower"), ca.get("lower_inclusive", True)), (cb.get("lower"), cb.get("lower_inclusive", True))]
        lower_candidates = [item for item in lower_candidates if item[0] is not None]
        upper_candidates = [(ca.get("upper"), ca.get("upper_inclusive", True)), (cb.get("upper"), cb.get("upper_inclusive", True))]
        upper_candidates = [item for item in upper_candidates if item[0] is not None]
        try:
            lower = max(lower_candidates, key=lambda x: x[0]) if lower_candidates else (None, True)
            upper = min(upper_candidates, key=lambda x: x[0]) if upper_candidates else (None, True)
        except TypeError:
            lower, upper = (None, True), (None, True)
        allowed_a, allowed_b = ca.get("allowed"), cb.get("allowed")
        allowed = None
        if allowed_a is not None and allowed_b is not None:
            allowed = allowed_a & allowed_b
        else:
            allowed = allowed_a if allowed_a is not None else allowed_b
        combined[field] = {
            "equals": equals,
            "not_equals": set(ca.get("not_equals", set())) | set(cb.get("not_equals", set())),
            "lower": lower[0], "lower_inclusive": lower[1],
            "upper": upper[0], "upper_inclusive": upper[1],
            "allowed": allowed,
        }
    impossible, _ = _constraints_impossible(combined)
    return not impossible


def _find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    cycles: list[list[str]] = []
    visited: set[str] = set()
    stack: list[str] = []
    active: set[str] = set()

    def dfs(node: str) -> None:
        visited.add(node)
        active.add(node)
        stack.append(node)
        for neighbor in graph.get(node, set()):
            if neighbor not in visited:
                dfs(neighbor)
            elif neighbor in active:
                index = stack.index(neighbor)
                cycle = stack[index:] + [neighbor]
                if cycle not in cycles:
                    cycles.append(cycle)
        stack.pop()
        active.remove(node)

    for node in graph:
        if node not in visited:
            dfs(node)
    return cycles


def analyze_project(inputs: list[dict[str, Any]], rules: list[dict[str, Any]]) -> dict[str, Any]:
    findings: list[Finding] = []
    input_map = {item.get("name"): item for item in inputs if item.get("name")}
    action_targets = {action.get("target") for rule in rules for key in ("then", "else") for action in rule.get(key, []) if action.get("target")}
    known_fields = set(input_map) | action_targets
    read_fields: set[str] = set()

    if not rules:
        findings.append(Finding("NO_RULES", "warning", "No rules configured", "Add at least one rule before running the system.", []))

    normalized_seen: dict[Any, str] = {}
    rule_constraints: dict[str, dict[str, dict[str, Any]] | None] = {}
    rule_actions: dict[str, dict[str, Any]] = {}

    for rule in rules:
        rule_id = str(rule.get("id", ""))
        name = rule.get("name") or "Unnamed rule"
        if not rule.get("enabled", True):
            continue
        when = rule.get("when", {"mode": "all", "conditions": []})
        constraints = _simple_constraints(when)
        rule_constraints[rule_id] = constraints
        impossible, field = _constraints_impossible(constraints)
        if impossible:
            findings.append(Finding("UNREACHABLE_RULE", "error", "Unreachable rule", f"{name} contains conditions that cannot all be true.", [rule_id], field))

        signature = (_normalized_condition(when), _normalized_actions(rule.get("then", [])), int(rule.get("priority", 0)))
        if signature in normalized_seen:
            findings.append(Finding("DUPLICATE_RULE", "warning", "Duplicate rule", f"{name} duplicates another enabled rule.", [normalized_seen[signature], rule_id]))
        else:
            normalized_seen[signature] = rule_id

        for leaf in _leaf_conditions(when):
            field_name = leaf.get("field")
            operator = leaf.get("operator")
            if field_name:
                read_fields.add(field_name)
                if field_name not in known_fields:
                    findings.append(Finding("UNKNOWN_FIELD", "error", "Unknown field", f"{name} reads '{field_name}', which is not an input or produced value.", [rule_id], field_name))
            if operator not in SUPPORTED_OPERATORS:
                findings.append(Finding("UNKNOWN_OPERATOR", "error", "Unsupported operator", f"{name} uses unsupported operator '{operator}'.", [rule_id], field_name))

        for key in ("then", "else"):
            for action in rule.get(key, []):
                operation = action.get("operation", "set")
                if operation not in SUPPORTED_ACTIONS:
                    findings.append(Finding("UNKNOWN_ACTION", "error", "Unsupported action", f"{name} uses unsupported action '{operation}'.", [rule_id], action.get("target")))
                if not action.get("target"):
                    findings.append(Finding("MISSING_TARGET", "error", "Action has no target", f"{name} contains an action without a target field.", [rule_id]))

        actions = {}
        for action in rule.get("then", []):
            if action.get("operation", "set") == "set" and action.get("target"):
                actions[action["target"]] = action.get("value")
        rule_actions[rule_id] = actions

    for name, definition in input_map.items():
        if definition.get("type") not in SUPPORTED_TYPES:
            findings.append(Finding("UNKNOWN_TYPE", "error", "Unsupported input type", f"Input '{name}' uses unsupported type '{definition.get('type')}'.", [], name))
        if name not in read_fields:
            findings.append(Finding("UNUSED_INPUT", "info", "Unused input", f"Input '{name}' is not referenced by any enabled rule.", [], name))

    enabled_rules = [rule for rule in rules if rule.get("enabled", True)]
    for index, left in enumerate(enabled_rules):
        left_id = str(left.get("id", ""))
        for right in enabled_rules[index + 1:]:
            right_id = str(right.get("id", ""))
            shared_targets = set(rule_actions.get(left_id, {})) & set(rule_actions.get(right_id, {}))
            differing = [target for target in shared_targets if rule_actions[left_id][target] != rule_actions[right_id][target]]
            if not differing:
                continue
            if _constraints_overlap(rule_constraints.get(left_id), rule_constraints.get(right_id)):
                priority_equal = int(left.get("priority", 0)) == int(right.get("priority", 0))
                severity = "error" if priority_equal else "warning"
                findings.append(Finding(
                    "CONFLICTING_RULES",
                    severity,
                    "Conflicting rule outcomes",
                    f"'{left.get('name')}' and '{right.get('name')}' can both match but assign different values to {', '.join(differing)}."
                    + (" They also have the same priority." if priority_equal else " Higher priority executes later and wins, but the overlap should still be reviewed."),
                    [left_id, right_id],
                    differing[0],
                ))

    writers_by_field: dict[str, set[str]] = defaultdict(set)
    readers_by_rule: dict[str, set[str]] = defaultdict(set)
    for rule in enabled_rules:
        rid = str(rule.get("id", ""))
        for key in ("then", "else"):
            for action in rule.get(key, []):
                if action.get("target"):
                    writers_by_field[action["target"]].add(rid)
        for leaf in _leaf_conditions(rule.get("when", {})):
            if leaf.get("field"):
                readers_by_rule[rid].add(leaf["field"])

    graph: dict[str, set[str]] = defaultdict(set)
    for reader_rule, fields in readers_by_rule.items():
        for field in fields:
            for writer_rule in writers_by_field.get(field, set()):
                graph[writer_rule].add(reader_rule)
    for cycle in _find_cycles(graph):
        findings.append(Finding("DEPENDENCY_CYCLE", "error", "Rule dependency cycle", "Rules form a dependency cycle: " + " → ".join(cycle), cycle[:-1]))

    severity_order = {"error": 0, "warning": 1, "info": 2}
    findings.sort(key=lambda item: (severity_order[item.severity], item.code, item.title))
    summary = {severity: sum(1 for item in findings if item.severity == severity) for severity in ("error", "warning", "info")}
    score = max(0, 100 - summary["error"] * 20 - summary["warning"] * 8 - summary["info"] * 2)
    return {
        "findings": [asdict(item) for item in findings],
        "summary": summary,
        "health_score": score,
        "stats": {
            "inputs": len(inputs),
            "rules": len(rules),
            "enabled_rules": len(enabled_rules),
            "action_targets": len(action_targets),
            "dependency_edges": sum(len(v) for v in graph.values()),
        },
    }
