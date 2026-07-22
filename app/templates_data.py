from __future__ import annotations

import uuid
from typing import Any


def _id() -> str:
    return str(uuid.uuid4())


def blank_template() -> dict[str, Any]:
    return {"inputs": [], "rules": [], "tests": [], "settings": {"theme": "system"}}


def shipping_template() -> dict[str, Any]:
    inputs = [
        {"name": "customer_type", "label": "Customer type", "type": "select", "required": True, "default": "regular", "options": ["regular", "premium", "employee"]},
        {"name": "order_total", "label": "Order total", "type": "number", "required": True, "default": 45, "options": []},
        {"name": "oversized", "label": "Oversized item", "type": "boolean", "required": True, "default": False, "options": []},
        {"name": "coupon", "label": "Coupon code", "type": "text", "required": False, "default": "", "options": []},
    ]
    rules = [
        {
            "id": _id(), "name": "Premium free shipping", "description": "Premium customers receive free shipping unless an item is oversized.",
            "priority": 100, "enabled": True,
            "when": {"mode": "all", "conditions": [
                {"field": "customer_type", "operator": "eq", "value": "premium"},
                {"field": "oversized", "operator": "is_false", "value": None},
            ]},
            "then": [{"target": "shipping_cost", "operation": "set", "value": 0}, {"target": "shipping_reason", "operation": "set", "value": "Premium benefit"}],
            "else": [],
        },
        {
            "id": _id(), "name": "Order threshold shipping", "description": "Orders at or above $50 receive free shipping.",
            "priority": 80, "enabled": True,
            "when": {"mode": "all", "conditions": [
                {"field": "order_total", "operator": "gte", "value": 50},
                {"field": "oversized", "operator": "is_false", "value": None},
            ]},
            "then": [{"target": "shipping_cost", "operation": "set", "value": 0}, {"target": "shipping_reason", "operation": "set", "value": "Order threshold"}],
            "else": [],
        },
        {
            "id": _id(), "name": "Oversized surcharge", "description": "Oversized items always cost $18 to ship.",
            "priority": 120, "enabled": True,
            "when": {"mode": "all", "conditions": [{"field": "oversized", "operator": "is_true", "value": None}]},
            "then": [{"target": "shipping_cost", "operation": "set", "value": 18}, {"target": "shipping_reason", "operation": "set", "value": "Oversized surcharge"}],
            "else": [],
        },
        {
            "id": _id(), "name": "Employee discount", "description": "Employees receive 20% off.",
            "priority": 70, "enabled": True,
            "when": {"mode": "all", "conditions": [{"field": "customer_type", "operator": "eq", "value": "employee"}]},
            "then": [{"target": "discount_percent", "operation": "set", "value": 20}],
            "else": [{"target": "discount_percent", "operation": "set", "value": 0}],
        },
        {
            "id": _id(), "name": "WELCOME10 coupon", "description": "A valid welcome coupon provides 10% off.",
            "priority": 70, "enabled": True,
            "when": {"mode": "all", "conditions": [{"field": "coupon", "operator": "eq", "value": "WELCOME10"}]},
            "then": [{"target": "discount_percent", "operation": "set", "value": 10}],
            "else": [],
        },
    ]
    return {"inputs": inputs, "rules": rules, "tests": [], "settings": {"theme": "system", "template": "shipping"}}


def refunds_template() -> dict[str, Any]:
    return {
        "inputs": [
            {"name": "days_since_purchase", "label": "Days since purchase", "type": "number", "required": True, "default": 14, "options": []},
            {"name": "item_condition", "label": "Item condition", "type": "select", "required": True, "default": "unopened", "options": ["unopened", "opened", "damaged"]},
            {"name": "final_sale", "label": "Final sale item", "type": "boolean", "required": True, "default": False, "options": []},
            {"name": "receipt_present", "label": "Receipt present", "type": "boolean", "required": True, "default": True, "options": []},
        ],
        "rules": [
            {"id": _id(), "name": "Final sale rejection", "description": "Final sale items are not refundable.", "priority": 200, "enabled": True,
             "when": {"mode": "all", "conditions": [{"field": "final_sale", "operator": "is_true", "value": None}]},
             "then": [{"target": "refund_status", "operation": "set", "value": "denied"}, {"target": "reason", "operation": "set", "value": "Final sale"}], "else": []},
            {"id": _id(), "name": "Standard refund", "description": "Unopened items with a receipt can be returned within 30 days.", "priority": 100, "enabled": True,
             "when": {"mode": "all", "conditions": [
                 {"field": "days_since_purchase", "operator": "lte", "value": 30},
                 {"field": "days_since_purchase", "operator": "gte", "value": 0},
                 {"field": "item_condition", "operator": "eq", "value": "unopened"},
                 {"field": "receipt_present", "operator": "is_true", "value": None},
                 {"field": "final_sale", "operator": "is_false", "value": None},
             ]},
             "then": [{"target": "refund_status", "operation": "set", "value": "approved"}, {"target": "reason", "operation": "set", "value": "Standard policy"}],
             "else": [{"target": "refund_status", "operation": "set", "value": "manual_review"}]},
        ],
        "tests": [], "settings": {"theme": "system", "template": "refunds"},
    }


def access_template() -> dict[str, Any]:
    return {
        "inputs": [
            {"name": "role", "label": "Employee role", "type": "select", "required": True, "default": "staff", "options": ["staff", "manager", "admin"]},
            {"name": "resource", "label": "Resource", "type": "select", "required": True, "default": "customer_records", "options": ["customer_records", "payroll", "system_settings"]},
            {"name": "after_hours", "label": "After hours", "type": "boolean", "required": True, "default": False, "options": []},
            {"name": "mfa_verified", "label": "MFA verified", "type": "boolean", "required": True, "default": True, "options": []},
        ],
        "rules": [
            {"id": _id(), "name": "Require MFA", "description": "All access requires MFA.", "priority": 300, "enabled": True,
             "when": {"mode": "all", "conditions": [{"field": "mfa_verified", "operator": "is_false", "value": None}]},
             "then": [{"target": "access", "operation": "set", "value": "denied"}, {"target": "reason", "operation": "set", "value": "MFA required"}], "else": []},
            {"id": _id(), "name": "Admin access", "description": "Admins can access all resources.", "priority": 200, "enabled": True,
             "when": {"mode": "all", "conditions": [{"field": "role", "operator": "eq", "value": "admin"}, {"field": "mfa_verified", "operator": "is_true", "value": None}]},
             "then": [{"target": "access", "operation": "set", "value": "allowed"}, {"target": "reason", "operation": "set", "value": "Administrator"}], "else": []},
            {"id": _id(), "name": "Manager payroll", "description": "Managers can access payroll during business hours.", "priority": 150, "enabled": True,
             "when": {"mode": "all", "conditions": [{"field": "role", "operator": "eq", "value": "manager"}, {"field": "resource", "operator": "eq", "value": "payroll"}, {"field": "after_hours", "operator": "is_false", "value": None}]},
             "then": [{"target": "access", "operation": "set", "value": "allowed"}, {"target": "reason", "operation": "set", "value": "Manager payroll access"}], "else": []},
        ],
        "tests": [], "settings": {"theme": "system", "template": "access"},
    }


TEMPLATES = {
    "blank": blank_template,
    "shipping": shipping_template,
    "refunds": refunds_template,
    "access": access_template,
}


def get_template(name: str | None) -> dict[str, Any]:
    return TEMPLATES.get(name or "blank", blank_template)()
