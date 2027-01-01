"""Idempotent installation & migration hooks for fwp_simple_ui."""

from __future__ import annotations

from fwp_simple_ui.starter_data import (
    COMMON_INDIAN_UOMS,
    EXPENSE_CLAIM_TYPES,
    INDIAN_PAYMENT_MODES,
    INDIAN_PAYMENT_TERMS,
)


def after_install() -> None:
    """Install only per-user UI toggle fields; keep ERPNext's pure default masters untouched."""
    ensure_user_ui_fields()


def after_migrate() -> None:
    """Preserve per-user UI toggle fields; never auto-insert extra custom master data."""
    ensure_user_ui_fields()


def ensure_user_ui_fields() -> None:
    """Add per-user Simple Business Mode (default OFF) & Menu Level fields."""
    import frappe
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

    custom_fields = {
        "User": [
            {
                "fieldname": "fwp_ui_section",
                "label": "Simple Business Mode",
                "fieldtype": "Section Break",
                "insert_after": "desk_theme",
            },
            {
                "fieldname": "fwp_simple_mode",
                "label": "Enable Simple Business Mode",
                "fieldtype": "Check",
                "default": "0",
                "description": "Clean simplified menus, All Masters, Day Book, All Reports Hub, and collapsible form sections. Turn OFF anytime for Standard ERPNext View.",
                "insert_after": "fwp_ui_section",
            },
            {
                "fieldname": "fwp_menu_level",
                "label": "Simple Menu Level",
                "fieldtype": "Select",
                "options": "Basic\nRegular\nAdvance",
                "default": "Basic",
                "depends_on": "eval:doc.fwp_simple_mode",
                "description": "Controls how many menus, masters, and reports appear in Simple Business Mode.",
                "insert_after": "fwp_simple_mode",
            },
        ]
    }
    create_custom_fields(custom_fields, update=True)
    frappe.clear_cache(doctype="User")


def seed_indian_starters() -> None:
    """Idempotently seed common Indian UOMs, Payment Modes, Terms, and Expense Claim Types."""
    import frappe

    # 1. UOMs
    if frappe.db.exists("DocType", "UOM"):
        for uom_name in COMMON_INDIAN_UOMS:
            if not frappe.db.exists("UOM", uom_name):
                frappe.get_doc({"doctype": "UOM", "uom_name": uom_name, "enabled": 1}).insert(ignore_permissions=True)

    # 2. Payment Modes
    if frappe.db.exists("DocType", "Mode of Payment"):
        for pm in INDIAN_PAYMENT_MODES:
            name = pm["mode_of_payment"]
            if not frappe.db.exists("Mode of Payment", name):
                frappe.get_doc({"doctype": "Mode of Payment", "mode_of_payment": name, "type": pm["type"], "enabled": 1}).insert(ignore_permissions=True)

    # 3. Payment Terms Templates
    if frappe.db.exists("DocType", "Payment Terms Template"):
        for pt in INDIAN_PAYMENT_TERMS:
            name = pt["template_name"]
            if not frappe.db.exists("Payment Terms Template", name):
                frappe.get_doc(
                    {
                        "doctype": "Payment Terms Template",
                        "template_name": name,
                        "terms": [
                            {
                                "invoice_portion": 100.0,
                                "credit_days": pt["credit_days"],
                                "due_date_based_on": "Day(s) after invoice date",
                            }
                        ],
                    }
                ).insert(ignore_permissions=True)

    # 4. Expense Claim Types (only if HRMS is installed)
    if frappe.db.exists("DocType", "Expense Claim Type"):
        for ec in EXPENSE_CLAIM_TYPES:
            if not frappe.db.exists("Expense Claim Type", ec["name"]):
                frappe.get_doc(
                    {
                        "doctype": "Expense Claim Type",
                        "expense_type": ec["name"],
                        "description": ec["description"],
                    }
                ).insert(ignore_permissions=True)

