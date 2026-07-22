from __future__ import annotations

from datetime import date, datetime
from typing import Any

SUPPORTED_TYPES = {"number", "text", "boolean", "date", "select"}
SUPPORTED_OPERATORS = {
    "eq", "neq", "gt", "gte", "lt", "lte", "contains", "not_contains",
    "starts_with", "ends_with", "in", "not_in", "is_true", "is_false",
    "exists", "not_exists", "before", "after", "between", "regex",
}
SUPPORTED_ACTIONS = {"set", "append", "increment", "decrement", "multiply"}


def parse_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def coerce_value(value: Any, value_type: str) -> Any:
    if value is None:
        return None
    if value_type == "number":
        if isinstance(value, bool):
            raise ValueError("Boolean values are not valid numbers")
        try:
            number = float(value)
            return int(number) if number.is_integer() else number
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Expected a number, received {value!r}") from exc
    if value_type == "boolean":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"true", "1", "yes", "on"}:
                return True
            if normalized in {"false", "0", "no", "off"}:
                return False
        raise ValueError(f"Expected a boolean, received {value!r}")
    if value_type == "date":
        parsed = parse_date(value)
        if parsed is None:
            raise ValueError(f"Expected an ISO date, received {value!r}")
        return parsed.isoformat()
    if value_type in {"text", "select"}:
        return str(value)
    return value


def infer_type(value: Any) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return "number"
    if parse_date(value) is not None and isinstance(value, str) and len(value) >= 10:
        return "date"
    return "text"
