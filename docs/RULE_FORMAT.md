# Rule Format

## Project structure

```json
{
  "inputs": [],
  "rules": [],
  "tests": [],
  "settings": {}
}
```

## Input definition

```json
{
  "name": "order_total",
  "label": "Order total",
  "type": "number",
  "required": true,
  "default": 0,
  "options": []
}
```

Supported types:

- `number`
- `text`
- `boolean`
- `date`
- `select`

`select` inputs may define an `options` array.

## Rule

```json
{
  "id": "unique-id",
  "name": "Premium free shipping",
  "description": "Premium customers receive free shipping.",
  "priority": 100,
  "enabled": true,
  "when": {
    "mode": "all",
    "conditions": [
      {"field": "customer_type", "operator": "eq", "value": "premium"},
      {"field": "oversized", "operator": "is_false", "value": null}
    ]
  },
  "then": [
    {"target": "shipping_cost", "operation": "set", "value": 0}
  ],
  "else": []
}
```

## Condition groups

A group uses `mode: "all"` or `mode: "any"` and a `conditions` array. The engine supports nested groups through the API and project JSON.

```json
{
  "mode": "any",
  "conditions": [
    {
      "mode": "all",
      "conditions": [
        {"field": "tier", "operator": "eq", "value": "pro"},
        {"field": "order_total", "operator": "gte", "value": 50}
      ]
    },
    {"field": "manual_override", "operator": "is_true", "value": null}
  ]
}
```

The visual editor currently creates one top-level all/any group. Imported nested groups execute correctly; editing them through the current form normalizes them to one flat group.

## Operators

| Operator | Meaning |
|---|---|
| `eq` / `neq` | equality / inequality |
| `gt` / `gte` | greater than / at least |
| `lt` / `lte` | less than / at most |
| `contains` / `not_contains` | case-insensitive substring |
| `starts_with` / `ends_with` | case-insensitive prefix/suffix |
| `in` / `not_in` | membership in an array |
| `is_true` / `is_false` | strict boolean test |
| `exists` / `not_exists` | nonempty / empty |
| `before` / `after` | ISO-date comparison |
| `between` | inclusive two-value range |
| `regex` | regular-expression search |

## Actions

```json
{"target": "discount_percent", "operation": "set", "value": 20}
```

Operations:

- `set`
- `append`
- `increment`
- `decrement`
- `multiply`

An action can copy another field:

```json
{
  "target": "approved_limit",
  "operation": "set",
  "source": "field",
  "field": "requested_limit"
}
```

## Priority

Lower priorities run first. Higher priorities run later and can override earlier values. This makes low-priority rules useful as defaults and high-priority rules useful as exceptions.

Same-priority contradictory assignments are treated as conflicts.
