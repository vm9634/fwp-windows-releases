"""Authoritative catalogs for Simple Business Mode (pure Python, CI-testable).

Cleanly separates:
- DASHBOARDS (overview & insights)
- DAILY WORK (Basic / Regular / Advance transactional modules)
- ALL MASTERS (dedicated master directory — 8 horizontal sub-tabs)
- ALL REPORTS (dedicated Category -> Sub-Menu report hub)
- SETUP & ADMIN (isolated from daily work — zero confusion!)

Zero edits to upstream Frappe/ERPNext; zero third-party brand names.
"""

from __future__ import annotations

LEVELS = ("basic", "regular", "advance")
LEVEL_RANK = {"basic": 1, "regular": 2, "advance": 3}


def is_visible_at_level(item_level: str, user_level: str) -> bool:
    item_l = (item_level or "basic").lower()
    user_l = (user_level or "basic").lower()
    return LEVEL_RANK.get(item_l, 1) <= LEVEL_RANK.get(user_l, 1)


# ---------------------------------------------------------------------------
# 1. Left Sidebar Groups & Clean Tabbed Modules (Zero Long Scrolling!)
# ---------------------------------------------------------------------------
SIDEBAR_GROUPS: list[dict] = [
    {"id": "basic", "label": "Basic"},
    {"id": "regular", "label": "Regular"},
    {"id": "advance", "label": "Advance"},
    {"id": "setup", "label": "Setup & Admin"},
    {"id": "extra", "label": "Extra"},
]

MODULES_CATALOG: list[dict] = [
    # --- BASIC (OPEN BY DEFAULT: Day Book ABOVE All Masters, Sales..Cash&Bank clustered!) ---
    {
        "id": "home",
        "group": "basic",
        "label": "Home Dashboard",
        "icon": "home",
        "level": "basic",
        "route": "/app/fwp-home",
        "sub_tabs": [
            {"id": "overview", "label": "Overview", "level": "basic"},
            {"id": "quick_entry", "label": "Quick Entry", "level": "basic"},
            {"id": "alerts", "label": "Alerts", "level": "regular"},
        ],
    },
    {
        "id": "day_book",
        "group": "basic",
        "label": "Day Book",
        "icon": "book-open",
        "level": "basic",
        "route": "/app/fwp-day-book",
        "sub_tabs": [
            {"id": "all_entries", "label": "All Entries", "level": "basic"},
            {"id": "by_date", "label": "By Date", "level": "basic"},
            {"id": "by_module", "label": "By Module", "level": "regular"},
            {"id": "by_status", "label": "By Status", "level": "regular"},
        ],
    },
    {
        "id": "all_masters",
        "group": "basic",
        "label": "All Masters",
        "icon": "grid",
        "level": "basic",
        "route": "/app/fwp-all-masters",
        "sub_tabs": [
            {"id": "all", "label": "All", "level": "basic"},
            {"id": "parties", "label": "Parties", "level": "basic"},
            {"id": "items", "label": "Items & UOM", "level": "basic"},
            {"id": "accounts", "label": "Accounts (COA)", "level": "basic"},
            {"id": "tax", "label": "Tax & HSN", "level": "basic"},
            {"id": "pricing", "label": "Pricing & Terms", "level": "regular"},
            {"id": "hr_org", "label": "HR & Org", "level": "regular"},
            {"id": "mfg_assets", "label": "Mfg & Assets", "level": "advance"},
            {"id": "system", "label": "Templates & System", "level": "advance"},
        ],
    },
    {
        "id": "sales",
        "group": "basic",
        "cluster": "core_txn",
        "label": "Sales",
        "icon": "trending-up",
        "level": "basic",
        "route": "/app/fwp-module?module=sales",
        "sub_tabs": [
            {
                "id": "orders",
                "label": "1. Orders & Quotes",
                "level": "regular",
                "links": [
                    {"label": "Quotation", "doctype": "Quotation", "level": "regular"},
                    {"label": "Sales Order", "doctype": "Sales Order", "level": "regular"},
                    {"label": "Blanket Order", "doctype": "Blanket Order", "level": "advance"},
                    {"label": "Subscription", "doctype": "Subscription", "level": "advance"},
                ],
            },
            {
                "id": "delivery",
                "label": "2. Delivery",
                "level": "regular",
                "links": [
                    {"label": "Delivery Note", "doctype": "Delivery Note", "level": "regular"},
                    {"label": "Packing Slip", "doctype": "Packing Slip", "level": "regular"},
                ],
            },
            {
                "id": "invoices",
                "label": "3. Invoices",
                "level": "basic",
                "links": [
                    {"label": "Sales Invoice", "doctype": "Sales Invoice", "level": "basic", "shortcut": "F8"},
                    {"label": "POS Invoice", "doctype": "POS Invoice", "level": "advance"},
                ],
            },
            {
                "id": "returns",
                "label": "4. Returns & Dues",
                "level": "basic",
                "links": [
                    {"label": "Credit Note", "doctype": "Sales Invoice", "level": "basic", "filter": {"is_return": 1}},
                    {"label": "Payment Request", "doctype": "Payment Request", "level": "regular"},
                    {"label": "Dunning", "doctype": "Dunning", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "basic", "route": "/app/fwp-all-reports?category=Sales"},
        ],
    },
    {
        "id": "purchase",
        "group": "basic",
        "cluster": "core_txn",
        "label": "Purchase",
        "icon": "shopping-cart",
        "level": "basic",
        "route": "/app/fwp-module?module=purchase",
        "sub_tabs": [
            {
                "id": "rfq",
                "label": "1. Requisition & RFQ",
                "level": "advance",
                "links": [
                    {"label": "Purchase Requisition", "doctype": "Material Request", "level": "regular"},
                    {"label": "Request for Quotation", "doctype": "Request for Quotation", "level": "advance"},
                    {"label": "Supplier Quotation", "doctype": "Supplier Quotation", "level": "advance"},
                ],
            },
            {
                "id": "orders",
                "label": "2. Orders & GRN",
                "level": "regular",
                "links": [
                    {"label": "Purchase Order", "doctype": "Purchase Order", "level": "regular"},
                    {"label": "Purchase Receipt (GRN)", "doctype": "Purchase Receipt", "level": "regular"},
                    {"label": "Blanket Order", "doctype": "Blanket Order", "level": "advance"},
                    {"label": "Supplier Scorecard", "doctype": "Supplier Scorecard", "level": "advance"},
                ],
            },
            {
                "id": "bills",
                "label": "3. Bills",
                "level": "basic",
                "links": [
                    {"label": "Purchase Invoice", "doctype": "Purchase Invoice", "level": "basic", "shortcut": "F9"},
                ],
            },
            {
                "id": "returns",
                "label": "4. Returns",
                "level": "basic",
                "links": [
                    {"label": "Debit Note", "doctype": "Purchase Invoice", "level": "basic", "filter": {"is_return": 1}},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "basic", "route": "/app/fwp-all-reports?category=Purchase"},
        ],
    },
    {
        "id": "cash_bank",
        "group": "basic",
        "cluster": "core_txn",
        "label": "Cash & Bank",
        "icon": "credit-card",
        "level": "basic",
        "route": "/app/fwp-module?module=cash_bank",
        "sub_tabs": [
            {
                "id": "daily",
                "label": "Receipts & Payments",
                "level": "basic",
                "links": [
                    {"label": "Receipt", "doctype": "Payment Entry", "level": "basic", "shortcut": "F6", "defaults": {"payment_type": "Receive"}},
                    {"label": "Payment", "doctype": "Payment Entry", "level": "basic", "shortcut": "F5", "defaults": {"payment_type": "Pay"}},
                    {"label": "Journal / Contra", "doctype": "Journal Entry", "level": "basic", "shortcut": "F4"},
                ],
            },
            {
                "id": "reco",
                "label": "Bank Reco",
                "level": "regular",
                "links": [
                    {"label": "Bank Reconciliation", "doctype": "Bank Reconciliation Tool", "level": "regular", "single": True},
                    {"label": "Bank Transaction", "doctype": "Bank Transaction", "level": "regular"},
                    {"label": "Bank Statement Import", "doctype": "Bank Statement Import", "level": "regular"},
                    {"label": "Payment Order", "doctype": "Payment Order", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "basic", "route": "/app/fwp-all-reports?category=Accounts"},
        ],
    },
    {
        "id": "journal_direct",
        "group": "basic",
        "label": "Journal Entry",
        "icon": "edit-3",
        "level": "basic",
        "route": "/app/journal-entry",
        "sub_tabs": [
            {
                "id": "jv_main",
                "label": "Journal Entries",
                "level": "basic",
                "links": [
                    {"label": "Journal Entry", "doctype": "Journal Entry", "level": "basic", "shortcut": "F4"},
                ],
            },
            {
                "id": "jv_templates_reports",
                "label": "Templates & Reports",
                "level": "regular",
                "links": [
                    {"label": "Journal Entry Template", "doctype": "Journal Entry Template", "level": "regular"},
                    {"label": "General Ledger", "route": "/app/query-report/General Ledger", "level": "basic"},
                    {"label": "Day Book", "route": "/app/fwp-day-book", "level": "basic"},
                ],
            },
        ],
    },
    {
        "id": "gst_tax",
        "group": "basic",
        "label": "GST & Tax",
        "icon": "percent",
        "level": "basic",
        "route": "/app/fwp-module?module=gst_tax",
        "sub_tabs": [
            {
                "id": "returns",
                "label": "GST Returns",
                "level": "basic",
                "links": [
                    {"label": "GSTR-1", "report": "GSTR-1", "level": "basic"},
                    {"label": "GSTR-3B Details", "report": "GSTR-3B Details", "level": "regular"},
                    {"label": "GST Sales Register", "report": "GST Sales Register", "level": "basic"},
                    {"label": "GST Purchase Register", "report": "GST Purchase Register", "level": "basic"},
                    {"label": "HSN Summary", "report": "HSN-wise-summary of outward supplies", "level": "basic"},
                ],
            },
            {
                "id": "edocs",
                "label": "e-Invoice & e-Way",
                "level": "regular",
                "links": [
                    {"label": "e-Waybill Log", "doctype": "e-Waybill Log", "level": "regular"},
                    {"label": "e-Invoice Log", "doctype": "e-Invoice Log", "level": "advance"},
                    {"label": "Purchase Recon Tool", "doctype": "Purchase Reconciliation Tool", "level": "advance", "single": True},
                ],
            },
            {
                "id": "tds",
                "label": "TDS / TCS",
                "level": "regular",
                "links": [
                    {"label": "TDS Computation (India)", "report": "TDS Computation Summary-India", "level": "regular"},
                    {"label": "Tax Withholding Details", "report": "Tax Withholding Details-India", "level": "regular"},
                    {"label": "TDS Computation Summary", "report": "TDS Computation Summary", "level": "advance"},
                    {"label": "Tax Withholding Category", "doctype": "Tax Withholding Category", "level": "regular"},
                    {"label": "Tax Rule", "doctype": "Tax Rule", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "basic", "route": "/app/fwp-all-reports?category=GST+%26+Tax"},
        ],
    },
    # --- REGULAR (COLLAPSED BY DEFAULT) ---
    {
        "id": "stock",
        "group": "regular",
        "label": "Stock & Inventory",
        "icon": "box",
        "level": "regular",
        "route": "/app/fwp-module?module=stock",
        "sub_tabs": [
            {
                "id": "entries",
                "label": "Movements",
                "level": "regular",
                "links": [
                    {"label": "Stock Entry", "doctype": "Stock Entry", "level": "regular"},
                    {"label": "Stock Reconciliation", "doctype": "Stock Reconciliation", "level": "regular"},
                    {"label": "Pick List", "doctype": "Pick List", "level": "advance"},
                ],
            },
            {
                "id": "quality",
                "label": "Inspection",
                "level": "advance",
                "links": [
                    {"label": "Quality Inspection", "doctype": "Quality Inspection", "level": "advance"},
                    {"label": "Quality Inspection Template", "doctype": "Quality Inspection Template", "level": "advance"},
                    {"label": "Item Manufacturer", "doctype": "Item Manufacturer", "level": "advance"},
                    {"label": "Shipment", "doctype": "Shipment", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "basic", "route": "/app/fwp-all-reports?category=Stock"},
        ],
    },
    {
        "id": "expenses",
        "group": "regular",
        "label": "Expenses",
        "icon": "file-text",
        "level": "regular",
        "route": "/app/fwp-module?module=expenses",
        "sub_tabs": [
            {
                "id": "claims",
                "label": "Expense Claims",
                "level": "regular",
                "links": [
                    {"label": "Expense Claim", "doctype": "Expense Claim", "level": "regular"},
                    {"label": "Employee Advance", "doctype": "Employee Advance", "level": "regular"},
                ],
            },
            {
                "id": "office",
                "label": "Direct Expenses",
                "level": "basic",
                "links": [
                    {"label": "Journal Entry", "doctype": "Journal Entry", "level": "basic"},
                    {"label": "Purchase Invoice", "doctype": "Purchase Invoice", "level": "basic"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "regular", "route": "/app/fwp-all-reports?category=HR+%26+Expenses"},
        ],
    },
    {
        "id": "landed_cost",
        "group": "regular",
        "label": "Landed Cost",
        "icon": "truck",
        "level": "regular",
        "route": "/app/fwp-module?module=landed_cost",
        "sub_tabs": [
            {
                "id": "vouchers",
                "label": "Vouchers",
                "level": "regular",
                "links": [
                    {"label": "Landed Cost Voucher", "doctype": "Landed Cost Voucher", "level": "regular"},
                    {"label": "Purchase Receipt (GRN)", "doctype": "Purchase Receipt", "level": "regular"},
                    {"label": "Purchase Invoice", "doctype": "Purchase Invoice", "level": "basic"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "regular", "route": "/app/fwp-all-reports?category=Stock"},
        ],
    },
    {
        "id": "crm",
        "group": "regular",
        "label": "CRM",
        "icon": "users",
        "level": "regular",
        "route": "/app/fwp-module?module=crm",
        "sub_tabs": [
            {
                "id": "pipeline",
                "label": "Leads & Deals",
                "level": "regular",
                "links": [
                    {"label": "Lead", "doctype": "Lead", "level": "regular"},
                    {"label": "Prospect", "doctype": "Prospect", "level": "regular"},
                    {"label": "Opportunity", "doctype": "Opportunity", "level": "regular"},
                    {"label": "Sales Stage", "doctype": "Sales Stage", "level": "regular"},
                    {"label": "Quotation", "doctype": "Quotation", "level": "regular"},
                ],
            },
            {
                "id": "campaigns",
                "label": "Campaigns",
                "level": "advance",
                "links": [
                    {"label": "Campaign", "doctype": "Campaign", "level": "advance"},
                    {"label": "Appointment", "doctype": "Appointment", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "regular", "route": "/app/fwp-all-reports?category=CRM"},
        ],
    },
    # --- ADVANCE (COLLAPSED BY DEFAULT) ---
    {
        "id": "exim",
        "group": "advance",
        "label": "EXIM (Export/Import)",
        "icon": "globe",
        "level": "advance",
        "route": "/app/fwp-module?module=exim",
        "sub_tabs": [
            {
                "id": "lc",
                "label": "Shipments & Contracts",
                "level": "advance",
                "links": [
                    {"label": "Pre Shipment", "doctype": "Pre Shipment", "level": "advance"},
                    {"label": "Post Shipment", "doctype": "Post Shipment", "level": "advance"},
                    {"label": "Export Document", "doctype": "Export Document", "level": "advance"},
                    {"label": "BRC Management", "doctype": "BRC Management", "level": "advance"},
                    {"label": "LUT Detail", "doctype": "LUT Detail", "level": "advance"},
                    {"label": "Forward Booking", "doctype": "Forward Booking", "level": "advance"},
                    {"label": "Contract Term", "doctype": "Contract Term", "level": "advance"},
                ],
            },
            {
                "id": "incentives",
                "label": "Licenses & Benefits",
                "level": "advance",
                "links": [
                    {"label": "Advance Authorisation License", "doctype": "Advance Authorisation License", "level": "advance"},
                    {"label": "Rodtep Claim", "doctype": "Rodtep Claim", "level": "advance"},
                    {"label": "Duty DrawBack Claim", "doctype": "Duty DrawBack Claim", "level": "advance"},
                    {"label": "Document Expiry", "doctype": "Document Expiry", "level": "advance"},
                    {"label": "Port Details", "doctype": "Port Details", "level": "advance"},
                ],
            },
            {
                "id": "docs",
                "label": "Shipments",
                "level": "advance",
                "links": [
                    {"label": "Sales Invoice", "doctype": "Sales Invoice", "level": "basic"},
                    {"label": "Packing Slip", "doctype": "Packing Slip", "level": "regular"},
                    {"label": "Landed Cost Voucher", "doctype": "Landed Cost Voucher", "level": "regular"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "advance", "route": "/app/fwp-all-reports?category=EXIM"},
        ],
    },
    {
        "id": "manufacturing",
        "group": "advance",
        "label": "Manufacturing",
        "icon": "settings",
        "level": "advance",
        "route": "/app/fwp-module?module=manufacturing",
        "sub_tabs": [
            {
                "id": "production",
                "label": "Production",
                "level": "advance",
                "links": [
                    {"label": "Work Order", "doctype": "Work Order", "level": "advance"},
                    {"label": "Job Card", "doctype": "Job Card", "level": "advance"},
                    {"label": "Production Plan", "doctype": "Production Plan", "level": "advance"},
                    {"label": "Plant Floor", "doctype": "Plant Floor", "level": "advance"},
                    {"label": "Workstation Type", "doctype": "Workstation Type", "level": "advance"},
                ],
            },
            {
                "id": "subcontract",
                "label": "Subcontracting",
                "level": "advance",
                "links": [
                    {"label": "Subcontracting Order", "doctype": "Subcontracting Order", "level": "advance"},
                    {"label": "Subcontracting Receipt", "doctype": "Subcontracting Receipt", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "advance", "route": "/app/fwp-all-reports?category=Manufacturing"},
        ],
    },
    {
        "id": "hr_payroll",
        "group": "advance",
        "label": "HR & Payroll",
        "icon": "user-check",
        "level": "advance",
        "route": "/app/fwp-module?module=hr_payroll",
        "sub_tabs": [
            {
                "id": "attendance",
                "label": "Attendance & Leave",
                "level": "regular",
                "links": [
                    {"label": "Attendance", "doctype": "Attendance", "level": "regular"},
                    {"label": "Leave Application", "doctype": "Leave Application", "level": "regular"},
                    {"label": "Leave Policy", "doctype": "Leave Policy", "level": "advance"},
                    {"label": "Shift Assignment", "doctype": "Shift Assignment", "level": "advance"},
                    {"label": "Employee Grade", "doctype": "Employee Grade", "level": "advance"},
                ],
            },
            {
                "id": "payroll",
                "label": "Payroll",
                "level": "advance",
                "links": [
                    {"label": "Salary Slip", "doctype": "Salary Slip", "level": "advance"},
                    {"label": "Payroll Entry", "doctype": "Payroll Entry", "level": "advance"},
                    {"label": "Additional Salary", "doctype": "Additional Salary", "level": "advance"},
                    {"label": "Income Tax Slab", "doctype": "Income Tax Slab", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "advance", "route": "/app/fwp-all-reports?category=HR+%26+Expenses"},
        ],
    },
    {
        "id": "assets_projects",
        "group": "advance",
        "label": "Assets & Projects",
        "icon": "briefcase",
        "level": "advance",
        "route": "/app/fwp-module?module=assets_projects",
        "sub_tabs": [
            {
                "id": "assets",
                "label": "Fixed Assets",
                "level": "advance",
                "links": [
                    {"label": "Asset", "doctype": "Asset", "level": "advance"},
                    {"label": "Asset Maintenance", "doctype": "Asset Maintenance", "level": "advance"},
                    {"label": "Asset Maintenance Team", "doctype": "Asset Maintenance Team", "level": "advance"},
                    {"label": "Asset Movement", "doctype": "Asset Movement", "level": "advance"},
                ],
            },
            {
                "id": "projects",
                "label": "Projects",
                "level": "advance",
                "links": [
                    {"label": "Project", "doctype": "Project", "level": "advance"},
                    {"label": "Task", "doctype": "Task", "level": "advance"},
                    {"label": "Timesheet", "doctype": "Timesheet", "level": "advance"},
                    {"label": "Project Type", "doctype": "Project Type", "level": "advance"},
                    {"label": "Project Template", "doctype": "Project Template", "level": "advance"},
                    {"label": "Activity Type", "doctype": "Activity Type", "level": "advance"},
                    {"label": "Activity Cost", "doctype": "Activity Cost", "level": "advance"},
                ],
            },
            {"id": "reports", "label": "Reports", "level": "advance", "route": "/app/fwp-all-reports?category=Assets+%26+Projects"},
        ],
    },
    {
        "id": "support_quality",
        "group": "advance",
        "label": "Support & Quality",
        "icon": "life-buoy",
        "level": "advance",
        "route": "/app/fwp-module?module=support_quality",
        "sub_tabs": [
            {
                "id": "tickets",
                "label": "Tickets",
                "level": "regular",
                "links": [
                    {"label": "Issue / Ticket", "doctype": "Issue", "level": "regular"},
                    {"label": "Warranty Claim", "doctype": "Warranty Claim", "level": "advance"},
                    {"label": "Issue Priority", "doctype": "Issue Priority", "level": "advance"},
                    {"label": "Issue Type", "doctype": "Issue Type", "level": "advance"},
                    {"label": "Service Level Agreement", "doctype": "Service Level Agreement", "level": "advance"},
                ],
            },
            {
                "id": "quality",
                "label": "Quality",
                "level": "advance",
                "links": [
                    {"label": "Quality Inspection", "doctype": "Quality Inspection", "level": "advance"},
                    {"label": "Quality Goal", "doctype": "Quality Goal", "level": "advance"},
                    {"label": "Quality Procedure", "doctype": "Quality Procedure", "level": "advance"},
                    {"label": "Non Conformance", "doctype": "Non Conformance", "level": "advance"},
                ],
            },
        ],
    },
    # --- REPORTS (IN BASIC FOR 1-CLICK ACCESS) ---
    {
        "id": "all_reports",
        "group": "basic",
        "label": "All Reports",
        "icon": "bar-chart-2",
        "level": "basic",
        "route": "/app/fwp-all-reports",
        "sub_tabs": [
            {"id": "by_category", "label": "By Category", "level": "basic"},
            {"id": "favorites", "label": "Essential", "level": "basic"},
            {"id": "all_list", "label": "All Permitted", "level": "regular"},
        ],
    },
    # --- SETUP & ADMIN (COLLAPSED BY DEFAULT) ---
    {
        "id": "admin_tools",
        "group": "setup",
        "label": "Setup & Settings",
        "icon": "sliders",
        "level": "basic",
        "route": "/app/fwp-module?module=admin_tools",
        "sub_tabs": [
            {
                "id": "company",
                "label": "Company & Tax",
                "level": "basic",
                "links": [
                    {"label": "Company", "doctype": "Company", "level": "basic"},
                    {"label": "GST Settings", "doctype": "GST Settings", "level": "basic", "single": True},
                    {"label": "Accounts Settings", "doctype": "Accounts Settings", "level": "regular", "single": True},
                    {"label": "Stock Settings", "doctype": "Stock Settings", "level": "regular", "single": True},
                ],
            },
            {
                "id": "users",
                "label": "Users & Access",
                "level": "basic",
                "links": [
                    {"label": "User", "doctype": "User", "level": "basic"},
                    {"label": "Role", "doctype": "Role", "level": "regular"},
                    {"label": "Role Profile", "doctype": "Role Profile", "level": "regular"},
                    {"label": "User Permission", "doctype": "User Permission", "level": "regular"},
                    {"label": "Module Profile", "doctype": "Module Profile", "level": "advance"},
                    {"label": "User Group", "doctype": "User Group", "level": "advance"},
                    {"label": "Role Permission Manager", "route": "/app/permission-manager", "level": "advance"},
                    {"label": "Activity Log", "doctype": "Activity Log", "level": "regular"},
                    {"label": "Access Log", "doctype": "Access Log", "level": "advance"},
                ],
            },
            {
                "id": "templates",
                "label": "Print & Alerts",
                "level": "regular",
                "links": [
                    {"label": "Letter Head", "doctype": "Letter Head", "level": "basic"},
                    {"label": "Print Format", "doctype": "Print Format", "level": "regular"},
                    {"label": "Email Template", "doctype": "Email Template", "level": "regular"},
                    {"label": "Notification", "doctype": "Notification", "level": "advance"},
                ],
            },
            {
                "id": "data",
                "label": "Data & Workflow",
                "level": "advance",
                "links": [
                    {"label": "Data Import", "doctype": "Data Import", "level": "advance"},
                    {"label": "Data Export", "doctype": "Data Export", "level": "advance", "single": True},
                    {"label": "Bulk Update", "doctype": "Bulk Update", "level": "advance", "single": True},
                    {"label": "Rename Tool", "doctype": "Rename Tool", "level": "advance", "single": True},
                    {"label": "Workflow", "doctype": "Workflow", "level": "advance"},
                    {"label": "System Settings", "doctype": "System Settings", "level": "advance", "single": True},
                ],
            },
            {
                "id": "advance_setup",
                "label": "Advance Setup",
                "level": "advance",
                "links": [
                    {"label": "Global Defaults", "doctype": "Global Defaults", "level": "advance", "single": True},
                    {"label": "Selling Settings", "doctype": "Selling Settings", "level": "advance", "single": True},
                    {"label": "Buying Settings", "doctype": "Buying Settings", "level": "advance", "single": True},
                    {"label": "Accounts Settings", "doctype": "Accounts Settings", "level": "advance", "single": True},
                    {"label": "Stock Settings", "doctype": "Stock Settings", "level": "advance", "single": True},
                    {"label": "GST Settings", "doctype": "GST Settings", "level": "advance", "single": True},
                    {"label": "Exim Settings", "doctype": "Exim Settings", "level": "advance", "single": True},
                    {"label": "HR Settings", "doctype": "HR Settings", "level": "advance", "single": True},
                    {"label": "Payroll Settings", "doctype": "Payroll Settings", "level": "advance", "single": True},
                    {"label": "Manufacturing Settings", "doctype": "Manufacturing Settings", "level": "advance", "single": True},
                    {"label": "CRM Settings", "doctype": "CRM Settings", "level": "advance", "single": True},
                    {"label": "Projects Settings", "doctype": "Projects Settings", "level": "advance", "single": True},
                    {"label": "Support Settings", "doctype": "Support Settings", "level": "advance", "single": True},
                    {"label": "POS Settings", "doctype": "POS Settings", "level": "advance", "single": True},
                    {"label": "Delivery Settings", "doctype": "Delivery Settings", "level": "advance", "single": True},
                    {"label": "Subscription Settings", "doctype": "Subscription Settings", "level": "advance", "single": True},
                    {"label": "Print Settings", "doctype": "Print Settings", "level": "advance", "single": True},
                    {"label": "Document Naming Settings", "doctype": "Document Naming Settings", "level": "advance", "single": True},
                    {"label": "Currency Exchange Settings", "doctype": "Currency Exchange Settings", "level": "advance", "single": True},
                    {"label": "Session Default Settings", "doctype": "Session Default Settings", "level": "advance", "single": True},
                    {"label": "Security Settings", "doctype": "Security Settings", "level": "advance", "single": True},
                    {"label": "SMS Settings", "doctype": "SMS Settings", "level": "advance", "single": True},
                    {"label": "Portal Settings", "doctype": "Portal Settings", "level": "advance", "single": True},
                    {"label": "Website Settings", "doctype": "Website Settings", "level": "advance", "single": True},
                    {"label": "Domain Settings", "doctype": "Domain Settings", "level": "advance", "single": True},
                    {"label": "Log Settings", "doctype": "Log Settings", "level": "advance", "single": True},
                ],
            },
        ],
    },
    # --- ACCOUNTING EXTRAS (BUDGETING, SUBSCRIPTION, SHARES, PERIODS) ---
    {
        "id": "accounting_adv",
        "group": "regular",
        "label": "Accounting Extras",
        "icon": "book-open",
        "level": "regular",
        "route": "/app/fwp-module?module=accounting_adv",
        "sub_tabs": [
            {
                "id": "budgeting",
                "label": "Cost Center & Budget",
                "level": "regular",
                "links": [
                    {"label": "Budget", "doctype": "Budget", "level": "regular"},
                    {"label": "Cost Center Allocation", "doctype": "Cost Center Allocation", "level": "advance"},
                    {"label": "Monthly Distribution", "doctype": "Monthly Distribution", "level": "advance"},
                    {"label": "Finance Book", "doctype": "Finance Book", "level": "advance"},
                    {"label": "Accounting Period", "doctype": "Accounting Period", "level": "regular"},
                    {"label": "Fiscal Year", "doctype": "Fiscal Year", "level": "basic"},
                ],
            },
            {
                "id": "subscriptions",
                "label": "Subscriptions & Dunning",
                "level": "regular",
                "links": [
                    {"label": "Subscription", "doctype": "Subscription", "level": "regular"},
                    {"label": "Subscription Plan", "doctype": "Subscription Plan", "level": "regular"},
                    {"label": "Dunning", "doctype": "Dunning", "level": "advance"},
                    {"label": "Dunning Type", "doctype": "Dunning Type", "level": "advance"},
                    {"label": "Invoice Discounting", "doctype": "Invoice Discounting", "level": "advance"},
                    {"label": "Payment Order", "doctype": "Payment Order", "level": "advance"},
                ],
            },
            {
                "id": "shares",
                "label": "Share Management",
                "level": "advance",
                "links": [
                    {"label": "Shareholder", "doctype": "Shareholder", "level": "advance"},
                    {"label": "Share Transfer", "doctype": "Share Transfer", "level": "advance"},
                    {"label": "Share Type", "doctype": "Share Type", "level": "advance"},
                    {"label": "Loyalty Program", "doctype": "Loyalty Program", "level": "advance"},
                    {"label": "Promotional Scheme", "doctype": "Promotional Scheme", "level": "advance"},
                    {"label": "Coupon Code", "doctype": "Coupon Code", "level": "advance"},
                ],
            },
            {
                "id": "loans",
                "label": "Loans & Lending",
                "level": "advance",
                "links": [
                    {"label": "Loan Application", "doctype": "Loan Application", "level": "advance"},
                    {"label": "Loan", "doctype": "Loan", "level": "advance"},
                    {"label": "Loan Disbursement", "doctype": "Loan Disbursement", "level": "advance"},
                    {"label": "Loan Repayment", "doctype": "Loan Repayment", "level": "advance"},
                    {"label": "Loan Product", "doctype": "Loan Product", "level": "advance"},
                    {"label": "Loan Classification", "doctype": "Loan Classification", "level": "advance"},
                    {"label": "Loan Interest Accrual", "doctype": "Loan Interest Accrual", "level": "advance"},
                    {"label": "Process Loan Interest Accrual", "doctype": "Process Loan Interest Accrual", "level": "advance"},
                    {"label": "Loan Write Off", "doctype": "Loan Write Off", "level": "advance"},
                    {"label": "Loan Security Type", "doctype": "Loan Security Type", "level": "advance"},
                    {"label": "Loan Security", "doctype": "Loan Security", "level": "advance"},
                    {"label": "Loan Security Price", "doctype": "Loan Security Price", "level": "advance"},
                    {"label": "Loan Security Pledge", "doctype": "Loan Security Pledge", "level": "advance"},
                    {"label": "Loan Security Unpledge", "doctype": "Loan Security Unpledge", "level": "advance"},
                    {"label": "Loan Security Shortfall", "doctype": "Loan Security Shortfall", "level": "advance"},
                    {"label": "Process Loan Security Shortfall", "doctype": "Process Loan Security Shortfall", "level": "advance"},
                ],
            },
        ],
    },
    # --- INTEGRATIONS (SETUP & ADMIN) ---
    {
        "id": "integrations_mod",
        "group": "setup",
        "label": "Integrations",
        "icon": "plug",
        "level": "advance",
        "route": "/app/fwp-module?module=integrations_mod",
        "sub_tabs": [
            {
                "id": "apps_webhooks",
                "label": "Apps & Webhooks",
                "level": "advance",
                "links": [
                    {"label": "Connected App", "doctype": "Connected App", "level": "advance"},
                    {"label": "Webhook", "doctype": "Webhook", "level": "advance"},
                    {"label": "OAuth Client", "doctype": "OAuth Client", "level": "advance"},
                    {"label": "Social Login Key", "doctype": "Social Login Key", "level": "advance"},
                    {"label": "Slack Webhook URL", "doctype": "Slack Webhook URL", "level": "advance"},
                    {"label": "Token Cache", "doctype": "Token Cache", "level": "advance"},
                ],
            },
            {
                "id": "email_sms",
                "label": "Email & SMS",
                "level": "regular",
                "links": [
                    {"label": "Email Account", "doctype": "Email Account", "level": "regular"},
                    {"label": "Email Domain", "doctype": "Email Domain", "level": "regular"},
                    {"label": "SMS Settings", "doctype": "SMS Settings", "level": "regular", "single": True},
                    {"label": "SMS Center", "doctype": "SMS Center", "level": "regular", "single": True},
                ],
            },
            {
                "id": "external_sync",
                "label": "External Sync & Logs",
                "level": "advance",
                "links": [
                    {"label": "Google Settings", "doctype": "Google Settings", "level": "advance", "single": True},
                    {"label": "Google Calendar", "doctype": "Google Calendar", "level": "advance"},
                    {"label": "Google Contacts", "doctype": "Google Contacts", "level": "advance"},
                    {"label": "LDAP Settings", "doctype": "LDAP Settings", "level": "advance", "single": True},
                    {"label": "Plaid Settings", "doctype": "Plaid Settings", "level": "advance", "single": True},
                    {"label": "Integration Request", "doctype": "Integration Request", "level": "advance"},
                ],
            },
        ],
    },
    # --- EXTRA (DEDICATED TOP-LEVEL TAB FOR SEARCH-ONLY TOOLS, WEBSITE, TOOLS, BUILD) ---
    {
        "id": "website_mod",
        "group": "extra",
        "label": "Website & Portal",
        "icon": "globe",
        "level": "advance",
        "route": "/app/fwp-module?module=website_mod",
        "sub_tabs": [
            {
                "id": "pages_forms",
                "label": "Pages & Forms",
                "level": "regular",
                "links": [
                    {"label": "Web Page", "doctype": "Web Page", "level": "regular"},
                    {"label": "Web Form", "doctype": "Web Form", "level": "regular"},
                    {"label": "Website Sidebar", "doctype": "Website Sidebar", "level": "advance"},
                    {"label": "Website Route Meta", "doctype": "Website Route Meta", "level": "advance"},
                ],
            },
            {
                "id": "blog_help",
                "label": "Blog & Help",
                "level": "regular",
                "links": [
                    {"label": "Blog Post", "doctype": "Blog Post", "level": "regular"},
                    {"label": "Blog Category", "doctype": "Blog Category", "level": "regular"},
                    {"label": "Blogger", "doctype": "Blogger", "level": "regular"},
                    {"label": "Help Article", "doctype": "Help Article", "level": "regular"},
                    {"label": "Help Category", "doctype": "Help Category", "level": "regular"},
                ],
            },
            {
                "id": "web_settings",
                "label": "Website Settings",
                "level": "advance",
                "links": [
                    {"label": "Website Settings", "doctype": "Website Settings", "level": "advance", "single": True},
                    {"label": "Portal Settings", "doctype": "Portal Settings", "level": "advance", "single": True},
                    {"label": "Website Theme", "doctype": "Website Theme", "level": "advance"},
                ],
            },
        ],
    },
    {
        "id": "tools_mod",
        "group": "extra",
        "label": "Tools & Utilities",
        "icon": "tool",
        "level": "regular",
        "route": "/app/fwp-module?module=tools_mod",
        "sub_tabs": [
            {
                "id": "data_files",
                "label": "Data & Files",
                "level": "regular",
                "links": [
                    {"label": "Data Import", "doctype": "Data Import", "level": "regular"},
                    {"label": "Data Export", "doctype": "Data Export", "level": "regular", "single": True},
                    {"label": "File Manager", "doctype": "File", "level": "regular"},
                    {"label": "Auto Email Report", "doctype": "Auto Email Report", "level": "regular"},
                    {"label": "Prepared Report", "doctype": "Prepared Report", "level": "advance"},
                ],
            },
            {
                "id": "productivity",
                "label": "Productivity",
                "level": "basic",
                "links": [
                    {"label": "ToDo", "doctype": "ToDo", "level": "basic"},
                    {"label": "Note", "doctype": "Note", "level": "basic"},
                    {"label": "Event", "doctype": "Event", "level": "basic"},
                    {"label": "Kanban Board", "doctype": "Kanban Board", "level": "regular"},
                    {"label": "Tag", "doctype": "Tag", "level": "regular"},
                ],
            },
            {
                "id": "jobs_points",
                "label": "Jobs & Activity",
                "level": "advance",
                "links": [
                    {"label": "Scheduled Job Type", "doctype": "Scheduled Job Type", "level": "advance"},
                    {"label": "Energy Point Rule", "doctype": "Energy Point Rule", "level": "advance"},
                    {"label": "Energy Point Log", "doctype": "Energy Point Log", "level": "advance"},
                    {"label": "Error Log", "doctype": "Error Log", "level": "advance"},
                ],
            },
        ],
    },
    {
        "id": "build_mod",
        "group": "extra",
        "label": "Build & Customize",
        "icon": "code",
        "level": "advance",
        "route": "/app/fwp-module?module=build_mod",
        "sub_tabs": [
            {
                "id": "schema_layout",
                "label": "Forms & Fields",
                "level": "advance",
                "links": [
                    {"label": "Customize Form", "doctype": "Customize Form", "level": "advance", "single": True},
                    {"label": "DocType", "doctype": "DocType", "level": "advance"},
                    {"label": "Custom Field", "doctype": "Custom Field", "level": "advance"},
                    {"label": "Property Setter", "doctype": "Property Setter", "level": "advance"},
                    {"label": "Print Format", "doctype": "Print Format", "level": "regular"},
                    {"label": "Module Def", "doctype": "Module Def", "level": "advance"},
                ],
            },
            {
                "id": "scripts_workflow",
                "label": "Scripts & Workflow",
                "level": "advance",
                "links": [
                    {"label": "Client Script", "doctype": "Client Script", "level": "advance"},
                    {"label": "Server Script", "doctype": "Server Script", "level": "advance"},
                    {"label": "Workflow", "doctype": "Workflow", "level": "advance"},
                    {"label": "Workflow State", "doctype": "Workflow State", "level": "advance"},
                    {"label": "Workflow Action Master", "doctype": "Workflow Action Master", "level": "advance"},
                    {"label": "Notification", "doctype": "Notification", "level": "advance"},
                    {"label": "System Console", "doctype": "System Console", "level": "advance", "single": True},
                ],
            },
            {
                "id": "dashboards_reports",
                "label": "Dashboards & Reports",
                "level": "advance",
                "links": [
                    {"label": "Report Builder", "doctype": "Report", "level": "advance"},
                    {"label": "Workspace", "doctype": "Workspace", "level": "advance"},
                    {"label": "Dashboard", "doctype": "Dashboard", "level": "advance"},
                    {"label": "Dashboard Chart", "doctype": "Dashboard Chart", "level": "advance"},
                    {"label": "Number Card", "doctype": "Number Card", "level": "advance"},
                ],
            },
        ],
    },
    {
        "id": "search_tools_mod",
        "group": "extra",
        "label": "Search-Only Tools",
        "icon": "search",
        "level": "advance",
        "route": "/app/fwp-module?module=search_tools_mod",
        "sub_tabs": [
            {
                "id": "accounting_tools",
                "label": "Accounting & GST Tools",
                "level": "advance",
                "links": [
                    {"label": "Opening Invoice Tool", "doctype": "Opening Invoice Creation Tool", "level": "advance", "single": True},
                    {"label": "Payment Reconciliation", "doctype": "Payment Reconciliation", "level": "advance", "single": True},
                    {"label": "Bank Reconciliation Tool", "doctype": "Bank Reconciliation Tool", "level": "advance", "single": True},
                    {"label": "Purchase Recon Tool (GST)", "doctype": "Purchase Reconciliation Tool", "level": "advance", "single": True},
                    {"label": "GST IMS Tool", "doctype": "GST Invoice Management System", "level": "advance", "single": True},
                    {"label": "GST Return Export", "doctype": "GST Return Export", "level": "advance", "single": True},
                    {"label": "GSTR-1 Beta", "doctype": "GSTR-1 Beta", "level": "advance", "single": True},
                    {"label": "Chart of Accounts Importer", "doctype": "Chart of Accounts Importer", "level": "advance", "single": True},
                    {"label": "Period Closing Voucher", "doctype": "Period Closing Voucher", "level": "advance"},
                    {"label": "Exchange Rate Revaluation", "doctype": "Exchange Rate Revaluation", "level": "advance"},
                ],
            },
            {
                "id": "ops_tools",
                "label": "Stock, HR & Mfg Tools",
                "level": "advance",
                "links": [
                    {"label": "BOM Update Tool", "doctype": "BOM Update Tool", "level": "advance", "single": True},
                    {"label": "Employee Attendance Tool", "doctype": "Employee Attendance Tool", "level": "advance", "single": True},
                    {"label": "Shift Assignment Tool", "doctype": "Shift Assignment Tool", "level": "advance", "single": True},
                    {"label": "SMS Center", "doctype": "SMS Center", "level": "advance", "single": True},
                    {"label": "Repost Accounting Settings", "doctype": "Repost Accounting Ledger Settings", "level": "advance", "single": True},
                    {"label": "Stock Reposting Settings", "doctype": "Stock Reposting Settings", "level": "advance", "single": True},
                ],
            },
            {
                "id": "admin_logs",
                "label": "Customization & Logs",
                "level": "advance",
                "links": [
                    {"label": "Customize Form", "doctype": "Customize Form", "level": "advance", "single": True},
                    {"label": "Client Script", "doctype": "Client Script", "level": "advance"},
                    {"label": "Server Script", "doctype": "Server Script", "level": "advance"},
                    {"label": "Error Log", "doctype": "Error Log", "level": "advance"},
                    {"label": "Activity Log", "doctype": "Activity Log", "level": "advance"},
                    {"label": "Deleted Document", "doctype": "Deleted Document", "level": "advance"},
                    {"label": "Version History", "doctype": "Version", "level": "advance"},
                ],
            },
        ],
    },
]


# ---------------------------------------------------------------------------
# 2. Dedicated All Masters Module (8 Sub-Tabs — Clean Short Labels Only)
# ---------------------------------------------------------------------------
MASTERS_CATALOG: list[dict] = [
    # Parties
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Customer", "label": "Customer", "level": "basic", "note": "GSTIN"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Supplier", "label": "Supplier", "level": "basic", "note": "MSME"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Customer Group", "label": "Customer Group", "level": "regular", "note": "Group"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Supplier Group", "label": "Supplier Group", "level": "regular", "note": "Group"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Contact", "label": "Contact", "level": "regular", "note": "Directory"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Address", "label": "Address", "level": "regular", "note": "Branches"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Lead Source", "label": "Lead Source", "level": "regular", "note": "CRM"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Sales Person", "label": "Sales Person", "level": "advance", "note": "Targets"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Sales Partner", "label": "Sales Partner", "level": "advance", "note": "Partner"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Territory", "label": "Territory", "level": "advance", "note": "Region"},
    {"tab": "parties", "module": "Sales & CRM", "tab_label": "Parties", "doctype": "Market Segment", "label": "Market Segment", "level": "advance", "note": "Segment"},
    # Items & UOM
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Item", "label": "Item / Service", "level": "basic", "note": "Goods"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "UOM", "label": "UOM (Units)", "level": "basic", "note": "Units"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Item Group", "label": "Item Group", "level": "basic", "note": "Category"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "UOM Conversion Factor", "label": "UOM Conversion", "level": "regular", "note": "Ratio"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Brand", "label": "Brand", "level": "regular", "note": "Brand"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Warehouse", "label": "Warehouse / Godown", "level": "regular", "note": "Store"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Manufacturer", "label": "Manufacturer", "level": "regular", "note": "OEM"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Item Attribute", "label": "Item Attributes", "level": "advance", "note": "Variants"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Batch", "label": "Batch / Lot", "level": "advance", "note": "Expiry"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Serial No", "label": "Serial Number", "level": "advance", "note": "Unit"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Quality Inspection Parameter", "label": "Quality Parameter", "level": "advance", "note": "QC"},
    {"tab": "items", "module": "Stock & Inventory", "tab_label": "Items & UOM", "doctype": "Item Alternative", "label": "Item Alternative", "level": "advance", "note": "Substitute"},
    # Accounts (COA)
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Account", "label": "Chart of Accounts", "level": "basic", "note": "Ledgers"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Bank", "label": "Bank", "level": "basic", "note": "Banks"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Bank Account", "label": "Bank Account", "level": "basic", "note": "IFSC"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Mode of Payment", "label": "Mode of Payment", "level": "basic", "note": "UPI/Cash"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Fiscal Year", "label": "Fiscal Year", "level": "regular", "note": "Apr-Mar"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Expense Claim Type", "label": "Expense Claim Type", "level": "regular", "note": "Claims"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Cost Center", "label": "Cost Center", "level": "advance", "note": "Dept"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Budget", "label": "Budget", "level": "advance", "note": "Limits"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Accounting Dimension", "label": "Accounting Dimension", "level": "advance", "note": "Tags"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Finance Book", "label": "Finance Book", "level": "advance", "note": "Books"},
    # Tax & HSN
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Sales Taxes and Charges Template", "label": "Sales Tax Templates", "level": "basic", "note": "GST"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Purchase Taxes and Charges Template", "label": "Purchase Tax Templates", "level": "basic", "note": "ITC"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "GST HSN Code", "label": "HSN / SAC Codes", "level": "basic", "note": "Codes"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Item Tax Template", "label": "Item Tax Template", "level": "regular", "note": "Slabs"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Tax Category", "label": "Tax Category", "level": "regular", "note": "State"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Tax Withholding Category", "label": "TDS / TCS Categories", "level": "regular", "note": "TDS"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Customs Tariff Number", "label": "Customs Tariff", "level": "advance", "note": "EXIM"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Lower Deduction Certificate", "label": "Lower TDS Cert", "level": "advance", "note": "Sec 197"},
    # Pricing & Terms
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Currency", "label": "Currency", "level": "basic", "note": "INR/USD"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Price List", "label": "Price List", "level": "regular", "note": "Rates"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Item Price", "label": "Item Price", "level": "regular", "note": "Matrix"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Payment Terms Template", "label": "Payment Terms", "level": "regular", "note": "Credit"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Terms and Conditions", "label": "Terms & Conditions", "level": "regular", "note": "Footer"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Print Heading", "label": "Print Heading", "level": "regular", "note": "Title"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Pricing Rule", "label": "Pricing Rule", "level": "advance", "note": "Schemes"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Shipping Rule", "label": "Shipping Rule", "level": "advance", "note": "Freight"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Incoterm", "label": "Incoterms", "level": "advance", "note": "FOB/CIF"},
    {"tab": "pricing", "module": "Sales & Purchase", "tab_label": "Pricing & Terms", "doctype": "Currency Exchange", "label": "Currency Exchange", "level": "advance", "note": "Forex"},
    # HR & Org
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Company", "label": "Company", "level": "basic", "note": "Entity"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Employee", "label": "Employee", "level": "regular", "note": "Staff"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Holiday List", "label": "Holiday List", "level": "regular", "note": "Calendar"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Department", "label": "Department", "level": "advance", "note": "Org"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Designation", "label": "Designation", "level": "advance", "note": "Role"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Branch", "label": "Branch", "level": "advance", "note": "Office"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Shift Type", "label": "Shift Type", "level": "advance", "note": "Timing"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Leave Type", "label": "Leave Type", "level": "advance", "note": "CL/SL/EL"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Salary Component", "label": "Salary Component", "level": "advance", "note": "PF/ESI"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Salary Structure", "label": "Salary Structure", "level": "advance", "note": "Payroll"},
    # Manufacturing & Assets
    {"tab": "mfg_assets", "module": "Manufacturing & Assets", "tab_label": "Mfg & Assets", "doctype": "BOM", "label": "BOM", "level": "advance", "note": "Recipe"},
    {"tab": "mfg_assets", "module": "Manufacturing & Assets", "tab_label": "Mfg & Assets", "doctype": "Workstation", "label": "Workstation", "level": "advance", "note": "Machine"},
    {"tab": "mfg_assets", "module": "Manufacturing & Assets", "tab_label": "Mfg & Assets", "doctype": "Operation", "label": "Operation", "level": "advance", "note": "Step"},
    {"tab": "mfg_assets", "module": "Manufacturing & Assets", "tab_label": "Mfg & Assets", "doctype": "Routing", "label": "Routing", "level": "advance", "note": "Flow"},
    {"tab": "mfg_assets", "module": "Manufacturing & Assets", "tab_label": "Mfg & Assets", "doctype": "Asset Category", "label": "Asset Category", "level": "advance", "note": "Depr."},
    {"tab": "mfg_assets", "module": "Manufacturing & Assets", "tab_label": "Mfg & Assets", "doctype": "Location", "label": "Asset Location", "level": "advance", "note": "Site"},
    # System & Templates
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "Letter Head", "label": "Letter Head", "level": "basic", "note": "Logo"},
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "Print Format", "label": "Print Format", "level": "regular", "note": "Layout"},
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "Email Template", "label": "Email Template", "level": "regular", "note": "Mail"},
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "Notification", "label": "Notifications", "level": "regular", "note": "Alerts"},
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "User", "label": "Users", "level": "advance", "note": "Access"},
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "Role", "label": "Roles", "level": "advance", "note": "Perms"},
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "Workflow", "label": "Workflows", "level": "advance", "note": "Approval"},
    {"tab": "system", "module": "Setup & System", "tab_label": "Templates & System", "doctype": "Data Import", "label": "Data Import", "level": "advance", "note": "CSV"},
    {"tab": "tax", "module": "GST & Tax", "tab_label": "Tax & HSN", "doctype": "Tax Rule", "label": "Tax Rules", "level": "advance", "note": "Auto Tax"},
    {"tab": "parties", "module": "CRM", "tab_label": "Parties", "doctype": "Prospect", "label": "Prospects", "level": "regular", "note": "CRM"},
    {"tab": "parties", "module": "CRM", "tab_label": "Parties", "doctype": "Sales Stage", "label": "Sales Stages", "level": "regular", "note": "CRM"},
    {"tab": "items", "module": "Stock", "tab_label": "Items & UOM", "doctype": "Item Manufacturer", "label": "Item Manufacturers", "level": "advance", "note": "Brand"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Employee Grade", "label": "Employee Grades", "level": "advance", "note": "HR"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Leave Policy", "label": "Leave Policies", "level": "advance", "note": "Leave"},
    {"tab": "hr_org", "module": "HR & Payroll", "tab_label": "HR & Org", "doctype": "Income Tax Slab", "label": "Income Tax Slabs", "level": "advance", "note": "Payroll"},
    {"tab": "mfg_assets", "module": "Manufacturing", "tab_label": "Mfg & Assets", "doctype": "Plant Floor", "label": "Plant Floors", "level": "advance", "note": "Mfg"},
    {"tab": "mfg_assets", "module": "Manufacturing", "tab_label": "Mfg & Assets", "doctype": "Workstation Type", "label": "Workstation Types", "level": "advance", "note": "Mfg"},
    {"tab": "mfg_assets", "module": "Assets & Projects", "tab_label": "Mfg & Assets", "doctype": "Asset Maintenance Team", "label": "Maintenance Teams", "level": "advance", "note": "Assets"},
    {"tab": "mfg_assets", "module": "Assets & Projects", "tab_label": "Mfg & Assets", "doctype": "Project Type", "label": "Project Types", "level": "advance", "note": "Projects"},
    {"tab": "mfg_assets", "module": "Assets & Projects", "tab_label": "Mfg & Assets", "doctype": "Project Template", "label": "Project Templates", "level": "advance", "note": "Projects"},
    {"tab": "mfg_assets", "module": "Assets & Projects", "tab_label": "Mfg & Assets", "doctype": "Activity Type", "label": "Activity Types", "level": "advance", "note": "Timesheet"},
    {"tab": "mfg_assets", "module": "Assets & Projects", "tab_label": "Mfg & Assets", "doctype": "Activity Cost", "label": "Activity Costs", "level": "advance", "note": "Timesheet"},
    {"tab": "system", "module": "Quality & Support", "tab_label": "Templates & System", "doctype": "Quality Inspection Template", "label": "QI Templates", "level": "advance", "note": "QC"},
    {"tab": "system", "module": "Quality & Support", "tab_label": "Templates & System", "doctype": "Quality Goal", "label": "Quality Goals", "level": "advance", "note": "QMS"},
    {"tab": "system", "module": "Quality & Support", "tab_label": "Templates & System", "doctype": "Quality Procedure", "label": "Quality Procedures", "level": "advance", "note": "QMS"},
    {"tab": "system", "module": "Quality & Support", "tab_label": "Templates & System", "doctype": "Issue Priority", "label": "Issue Priorities", "level": "advance", "note": "Support"},
    {"tab": "system", "module": "Quality & Support", "tab_label": "Templates & System", "doctype": "Issue Type", "label": "Issue Types", "level": "advance", "note": "Support"},
    {"tab": "system", "module": "Quality & Support", "tab_label": "Templates & System", "doctype": "Service Level Agreement", "label": "SLAs", "level": "advance", "note": "Support"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Loan Product", "label": "Loan Products", "level": "advance", "note": "Loans"},
    {"tab": "accounts", "module": "Accounts", "tab_label": "Accounts (COA)", "doctype": "Loan Security Type", "label": "Loan Security Types", "level": "advance", "note": "Loans"},
]


# ---------------------------------------------------------------------------
# 3. Universal Day Book Transaction Sources (ALL Modules & ALL Statuses)
# ---------------------------------------------------------------------------
DAY_BOOK_DOCTYPES: list[dict] = [
    {"doctype": "Sales Invoice", "module": "Sales", "date_field": "posting_date", "party_field": "customer", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Sales Invoice"},
    {"doctype": "Quotation", "module": "Sales", "date_field": "transaction_date", "party_field": "party_name", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Quotation"},
    {"doctype": "Sales Order", "module": "Sales", "date_field": "transaction_date", "party_field": "customer", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Sales Order"},
    {"doctype": "Delivery Note", "module": "Sales", "date_field": "posting_date", "party_field": "customer", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Delivery Note"},
    {"doctype": "Purchase Invoice", "module": "Purchase", "date_field": "posting_date", "party_field": "supplier", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Purchase Invoice"},
    {"doctype": "Material Request", "module": "Purchase", "date_field": "transaction_date", "party_field": "", "amount_field": "", "status_field": "status", "voucher_label": "Purchase Requisition"},
    {"doctype": "Request for Quotation", "module": "Purchase", "date_field": "transaction_date", "party_field": "", "amount_field": "", "status_field": "status", "voucher_label": "RFQ"},
    {"doctype": "Supplier Quotation", "module": "Purchase", "date_field": "transaction_date", "party_field": "supplier", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Supplier Quotation"},
    {"doctype": "Purchase Order", "module": "Purchase", "date_field": "transaction_date", "party_field": "supplier", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Purchase Order"},
    {"doctype": "Purchase Receipt", "module": "Purchase", "date_field": "posting_date", "party_field": "supplier", "amount_field": "grand_total", "status_field": "status", "voucher_label": "Purchase Receipt (GRN)"},
    {"doctype": "Payment Entry", "module": "Cash & Bank", "date_field": "posting_date", "party_field": "party", "amount_field": "paid_amount", "status_field": "status", "voucher_label": "Payment Entry"},
    {"doctype": "Journal Entry", "module": "Cash & Bank", "date_field": "posting_date", "party_field": "pay_to_recd_from", "amount_field": "total_debit", "status_field": "", "voucher_label": "Journal / Contra"},
    {"doctype": "Stock Entry", "module": "Stock", "date_field": "posting_date", "party_field": "", "amount_field": "total_outgoing_value", "status_field": "", "voucher_label": "Stock Entry"},
    {"doctype": "Stock Reconciliation", "module": "Stock", "date_field": "posting_date", "party_field": "", "amount_field": "difference_amount", "status_field": "", "voucher_label": "Stock Reconciliation"},
    {"doctype": "Landed Cost Voucher", "module": "Landed Cost", "date_field": "posting_date", "party_field": "", "amount_field": "total_taxes_and_charges", "status_field": "", "voucher_label": "Landed Cost Voucher"},
    {"doctype": "Expense Claim", "module": "HR & Expenses", "date_field": "posting_date", "party_field": "employee_name", "amount_field": "total_claimed_amount", "status_field": "approval_status", "voucher_label": "Expense Claim"},
    {"doctype": "Employee Advance", "module": "HR & Expenses", "date_field": "posting_date", "party_field": "employee_name", "amount_field": "advance_amount", "status_field": "status", "voucher_label": "Employee Advance"},
    {"doctype": "Work Order", "module": "Manufacturing", "date_field": "planned_start_date", "party_field": "", "amount_field": "", "status_field": "status", "voucher_label": "Work Order"},
    {"doctype": "Salary Slip", "module": "HR & Expenses", "date_field": "posting_date", "party_field": "employee_name", "amount_field": "net_pay", "status_field": "status", "voucher_label": "Salary Slip"},
    {"doctype": "POS Invoice", "module": "Sales", "date_field": "posting_date", "party_field": "customer", "amount_field": "grand_total", "status_field": "status", "voucher_label": "POS Invoice"},
    {"doctype": "Pre Shipment", "module": "EXIM", "date_field": "creation", "party_field": "", "amount_field": "", "status_field": "", "voucher_label": "Pre Shipment"},
    {"doctype": "Post Shipment", "module": "EXIM", "date_field": "creation", "party_field": "", "amount_field": "", "status_field": "", "voucher_label": "Post Shipment"},
    {"doctype": "BRC Management", "module": "EXIM", "date_field": "creation", "party_field": "", "amount_field": "", "status_field": "", "voucher_label": "BRC Management"},
]


# ---------------------------------------------------------------------------
# 4. Central Categorized Reports Hub Mapping (Category -> Sub-Menu -> Level)
# ---------------------------------------------------------------------------
REPORT_CATEGORIES: list[dict] = [
    {"id": "Sales", "label": "Sales & Debtors", "modules": ("Selling",)},
    {"id": "Purchase", "label": "Purchase & Creditors", "modules": ("Buying",)},
    {"id": "Accounts", "label": "Accounts & Financial", "modules": ("Accounts",)},
    {"id": "GST & Tax", "label": "GST & TDS", "modules": ("GST India", "Income Tax India", "Regional")},
    {"id": "Stock", "label": "Stock & Landed Cost", "modules": ("Stock",)},
    {"id": "HR & Expenses", "label": "HR & Expenses", "modules": ("HR", "Payroll")},
    {"id": "EXIM", "label": "EXIM", "modules": ("Exim",)},
    {"id": "Manufacturing", "label": "Manufacturing", "modules": ("Manufacturing", "Subcontracting")},
    {"id": "CRM", "label": "CRM", "modules": ("CRM",)},
    {"id": "Assets & Projects", "label": "Assets & Projects", "modules": ("Assets", "Projects")},
    {"id": "Quality & Support", "label": "Quality & Support", "modules": ("Quality Management", "Support", "Maintenance")},
    {"id": "Other", "label": "System & Other", "modules": ()},
]

ESSENTIAL_REPORT_LEVELS: dict[str, tuple[str, str]] = {
    "General Ledger": ("Registers", "basic"),
    "Trial Balance": ("Financial Statements", "regular"),
    "Profit and Loss Statement": ("Financial Statements", "regular"),
    "Balance Sheet": ("Financial Statements", "regular"),
    "Cash Flow": ("Financial Statements", "advance"),
    "Accounts Receivable": ("Outstanding", "basic"),
    "Accounts Receivable Summary": ("Outstanding", "basic"),
    "Accounts Payable": ("Outstanding", "basic"),
    "Accounts Payable Summary": ("Outstanding", "basic"),
    "Sales Register": ("Registers", "basic"),
    "Item-wise Sales Register": ("Analysis", "regular"),
    "Purchase Register": ("Registers", "basic"),
    "Item-wise Purchase Register": ("Analysis", "regular"),
    "Stock Balance": ("Inventory", "basic"),
    "Stock Ledger": ("Inventory", "regular"),
    "Stock Ageing": ("Valuation & Ageing", "advance"),
    "Gross Profit": ("Analysis", "advance"),
    "Sales Order Analysis": ("Orders & Pending", "regular"),
    "Purchase Order Analysis": ("Orders & Pending", "regular"),
    "GSTR-1": ("GST Returns", "regular"),
    "GSTR-3B Details": ("GST Returns", "regular"),
    "GST Sales Register": ("GST Registers", "basic"),
    "GST Purchase Register": ("GST Registers", "basic"),
    "HSN-wise-summary of outward supplies": ("GST Summary", "basic"),
    "e-Invoice Summary": ("E-Docs", "advance"),
}


ESSENTIAL_REPORT_PRIORITY: dict[str, int] = {
    "Balance Sheet": 1,
    "Profit and Loss Statement": 2,
    "Trial Balance": 3,
    "Stock Balance": 4,
    "General Ledger": 5,
    "Accounts Receivable": 6,
    "Accounts Payable": 7,
    "Sales Register": 8,
    "Purchase Register": 9,
    "GSTR-1": 10,
    "GSTR-3B Details": 11,
    "HSN-wise-summary of outward supplies": 12,
    "TDS Computation Summary-India": 13,
    "Stock Ledger": 14,
    "Cash Flow": 15,
}

ESSENTIAL_MASTER_PRIORITY: dict[str, int] = {
    "Customer": 1,
    "Supplier": 2,
    "Item": 3,
    "UOM": 4,
    "Account": 5,
    "Bank Account": 6,
    "Mode of Payment": 7,
    "GST HSN Code": 8,
    "Warehouse": 9,
    "Price List": 10,
    "Sales Taxes and Charges Template": 11,
    "Purchase Taxes and Charges Template": 12,
    "Payment Terms Template": 13,
    "Item Group": 14,
    "Company": 15,
}


def classify_report(report_name: str, module: str) -> dict:
    mod = (module or "").strip()
    category = "Other"
    for cat in REPORT_CATEGORIES:
        if mod in cat["modules"]:
            category = cat["id"]
            break
    if report_name in ESSENTIAL_REPORT_LEVELS:
        sub_menu, level = ESSENTIAL_REPORT_LEVELS[report_name]
    elif "gst" in report_name.lower() or "hsn" in report_name.lower() or "e-way" in report_name.lower():
        category = "GST & Tax"
        sub_menu = "GST Returns" if "gstr" in report_name.lower() else "GST Reports"
        level = "regular"
    elif "tds" in report_name.lower() or "tcs" in report_name.lower() or "msme" in report_name.lower():
        category = "GST & Tax"
        sub_menu = "TDS / TCS & MSME"
        level = "regular"
    elif "register" in report_name.lower():
        sub_menu, level = "Registers", "regular"
    elif "summary" in report_name.lower() or "balance" in report_name.lower():
        sub_menu, level = "Summary", "regular"
    elif "trend" in report_name.lower() or "analysis" in report_name.lower() or "profit" in report_name.lower():
        sub_menu, level = "Analysis", "advance"
    elif "pending" in report_name.lower() or "to deliver" in report_name.lower() or "to bill" in report_name.lower():
        sub_menu, level = "Pending & Tracking", "regular"
    else:
        sub_menu, level = "Detailed Reports", "advance"
    priority = ESSENTIAL_REPORT_PRIORITY.get(report_name, 999)
    if priority < 999 and report_name != "Cash Flow":
        level = "basic"
    return {"category": category, "sub_menu": sub_menu, "level": level, "priority": priority}


# ---------------------------------------------------------------------------
# 5. Progressive Form Disclosure (+ More / + Advanced)
#    Strictly visual collapse only — zero fields removed or altered!
# ---------------------------------------------------------------------------
FORM_PROGRESSIVE_FIELDS: dict[str, dict[str, list[str]]] = {
    "Sales Invoice": {
        "more": ["sec_break2", "additional_discount_section", "shipping_rule", "transporter_info", "terms_section_break", "more_info", "po_no", "po_date", "gst_transporter_id", "ewaybill"],
        "advanced": ["accounting_dimensions_section", "currency_and_price_list", "subscription_section", "sales_team_section_break", "printing_settings", "loyalty_points_redemption", "timesheets_section", "commission_section"],
    },
    "Purchase Invoice": {
        "more": ["sec_break2", "additional_discount_section", "shipping_rule", "terms_section_break", "more_info", "tax_withholding_section"],
        "advanced": ["accounting_dimensions_section", "currency_and_price_list", "subscription_section", "printing_settings", "supplier_invoice_details"],
    },
    "Payment Entry": {
        "more": ["transaction_references", "deductions_or_loss_section", "taxes_and_charges_section", "remarks"],
        "advanced": ["accounting_dimensions_section", "currency_section", "subscription_section", "section_break_12"],
    },
    "Sales Order": {
        "more": ["additional_discount_section", "terms_section_break", "shipping_rule", "more_info"],
        "advanced": ["accounting_dimensions_section", "currency_and_price_list", "sales_team_section_break", "printing_settings"],
    },
    "Purchase Order": {
        "more": ["additional_discount_section", "terms_section_break", "shipping_rule", "more_info"],
        "advanced": ["accounting_dimensions_section", "currency_and_price_list", "printing_settings"],
    },
    "Material Request": {
        "more": ["more_info", "terms_section_break"],
        "advanced": ["accounting_dimensions_section", "printing_settings"],
    },
    "Item": {
        "more": ["inventory_section", "reorder_section", "brand", "barcodes", "description_section"],
        "advanced": ["variants_section", "serial_nos_and_batches", "accounting_section", "manufacturing", "quality_inspection_section"],
    },
    "Customer": {
        "more": ["credit_limit_section", "tax_details_section", "contact_and_address_tab", "more_info"],
        "advanced": ["accounting_section", "sales_team_section", "loyalty_points_section"],
    },
    "Supplier": {
        "more": ["tax_details_section", "payment_terms_section", "contact_and_address_tab", "more_info"],
        "advanced": ["accounting_section", "allow_purchase_invoice_creation_without_purchase_order"],
    },
}

# Per-form customizable "More Fields" checklist (unchecked = hidden in clean 1-screen SMB default;
# checked = visible immediately). Mandatory fields without defaults are NEVER hidden!
MORE_FIELDS_OPTIONS: list[dict] = [
    {"id": "posting_time", "label": "Posting Time", "selectors": ['.frappe-control[data-fieldname="posting_time"]']},
    {"id": "due_date", "label": "Payment Due Date (when auto-filled)", "selectors": ['.frappe-control[data-fieldname="due_date"]']},
    {"id": "is_pos", "label": "Include Payment (POS)", "selectors": ['.frappe-control[data-fieldname="is_pos"]']},
    {"id": "is_return", "label": "Is Return (Credit / Debit Note)", "selectors": ['.frappe-control[data-fieldname="is_return"]']},
    {"id": "is_debit_note", "label": "Rate Adjustment / Debit Note", "selectors": ['.frappe-control[data-fieldname="is_debit_note"]', '.frappe-control[data-fieldname="is_rate_adjustment_entry"]']},
    {"id": "out_of_scope", "label": "Out of Scope of GST", "selectors": ['.frappe-control[data-fieldname="out_of_scope_of_gst"]', '.frappe-control[data-fieldname="is_out_of_scope"]']},
    {"id": "update_stock", "label": "Update Stock Checkbox", "selectors": ['.frappe-control[data-fieldname="update_stock"]']},
    {"id": "ewaybill_inline", "label": "e-Waybill Status (Inline)", "selectors": ['.frappe-control[data-fieldname="e_waybill_status"]', '.frappe-control[data-fieldname="ewaybill"]']},
    {"id": "accounting_dimensions", "label": "Accounting Dimensions (Cost Center / Project)", "selectors": ['.form-section[data-fieldname="accounting_dimensions_section"]', '.frappe-control[data-fieldname="accounting_dimensions_section"]']},
    {"id": "currency_price_list", "label": "Currency & Price List", "selectors": ['.form-section[data-fieldname="currency_and_price_list"]', '.frappe-control[data-fieldname="currency_and_price_list"]']},
    {"id": "roundoff_extras", "label": "Round Off Options & Total Advance", "selectors": ['.frappe-control[data-fieldname="use_company_roundoff_cost_center"]', '.frappe-control[data-fieldname="disable_rounded_total"]', '.frappe-control[data-fieldname="total_advance"]']},
    {"id": "table_download", "label": "Items Table Download Button", "selectors": ['.form-page .grid-download']},
    {"id": "collapsible_sections", "label": "Extra Collapsible Sections", "selectors": ['.form-page .form-section.collapsible']},
    {"id": "additional_discount", "label": "Additional Discount", "selectors": ['.form-section.fwp-discount-section']},
    {"id": "comments_activity", "label": "Comments & Activity Timeline", "selectors": ['.form-page .comment-box', '.form-page .new-timeline']},
]

# Per-module Masters list (so every module has its own Masters sub-tab AND All Masters stays complete!)
MODULE_MASTERS_MAP: dict[str, list[str]] = {
    "sales": [
        "Customer", "Customer Group", "Territory", "Sales Person", "Item", "Item Price",
        "Price List", "Shipping Rule", "Payment Terms Template", "Terms and Conditions",
        "Sales Taxes and Charges Template", "Address", "Contact", "Sales Partner",
    ],
    "purchase": [
        "Supplier", "Supplier Group", "Item", "Item Price", "Price List", "UOM",
        "Purchase Taxes and Charges Template", "Payment Terms Template", "Terms and Conditions",
        "Address", "Contact", "Shipping Rule",
    ],
    "cash_bank": [
        "Account", "Bank", "Bank Account", "Mode of Payment", "Cost Center",
        "Finance Book", "Currency", "Fiscal Year",
    ],
    "gst_tax": [
        "GST HSN Code", "Tax Category", "Item Tax Template", "Tax Withholding Category",
        "Sales Taxes and Charges Template", "Purchase Taxes and Charges Template",
        "Tax Rule", "Address",
    ],
    "accounting_adv": [
        "Account", "Cost Center", "Fiscal Year", "Accounting Period", "Finance Book",
        "Subscription Plan", "Dunning Type", "Share Type", "Shareholder", "Loyalty Program",
        "Monthly Distribution", "Currency", "Currency Exchange",
    ],
    "stock": [
        "Item", "Item Group", "Brand", "UOM", "UOM Conversion Factor", "Warehouse",
        "Warehouse Type", "Batch", "Serial No", "Item Attribute", "Item Manufacturer",
        "Price List", "Item Price",
    ],
    "expenses": [
        "Expense Claim Type", "Account", "Cost Center", "Employee", "Department",
        "Mode of Payment",
    ],
    "landed_cost": [
        "Account", "Cost Center", "Item", "Supplier", "Warehouse", "Currency",
    ],
    "crm": [
        "Lead Source", "Prospect", "Opportunity Type", "Sales Stage", "Market Segment",
        "Industry Type", "Territory", "Campaign", "Contract Template", "Customer Group",
    ],
    "exim": [
        "Customs Tariff Number", "Incoterm", "LUT Detail", "Currency", "Currency Exchange",
        "Item", "Customer", "Supplier", "Mode of Payment",
    ],
    "manufacturing": [
        "BOM", "Workstation", "Workstation Type", "Operation", "Routing", "Plant Floor",
        "Item", "Warehouse",
    ],
    "hr_payroll": [
        "Employee", "Department", "Designation", "Branch", "Employment Type", "Employee Grade",
        "Shift Type", "Holiday List", "Leave Type", "Leave Policy", "Salary Component",
        "Salary Structure", "Income Tax Slab",
    ],
    "assets_projects": [
        "Asset Category", "Location", "Asset Maintenance Team", "Project Type",
        "Project Template", "Task Type", "Activity Type", "Activity Cost", "Cost Center",
    ],
    "support_quality": [
        "Issue Type", "Issue Priority", "Service Level Agreement", "Quality Procedure",
        "Quality Goal", "Quality Inspection Template",
    ],
    "website_mod": [
        "Blog Category", "Blogger", "Help Category", "Website Theme", "Website Sidebar",
    ],
    "integrations_mod": [
        "Email Domain", "Email Account", "Connected App", "OAuth Client", "Webhook",
    ],
    "tools_mod": [
        "Tag", "Kanban Board",
    ],
    "build_mod": [
        "Workflow State", "Workflow Action Master", "Module Def", "Print Format",
    ],
}

# Per-module ERPNext Report.module mapping (so clicking Reports inside ANY module stays INSIDE that module!)
MODULE_REPORTS_MAP: dict[str, list[str]] = {
    "sales": ["Selling", "Contacts"],
    "purchase": ["Buying"],
    "cash_bank": ["Accounts"],
    "gst_tax": ["GST India", "Income Tax India", "Regional"],
    "accounting_adv": ["Accounts", "Audit Trail"],
    "stock": ["Stock"],
    "expenses": ["Accounts", "HR"],
    "landed_cost": ["Stock", "Buying"],
    "crm": ["CRM", "Contacts"],
    "exim": ["Exim"],
    "manufacturing": ["Manufacturing"],
    "hr_payroll": ["HR", "Payroll"],
    "assets_projects": ["Assets", "Projects"],
    "support_quality": ["Support", "Quality Management"],
    "website_mod": ["Website"],
    "tools_mod": ["Desk", "Core", "Utilities"],
    "build_mod": ["Core", "Custom"],
}


def _enrich_module_tabs() -> None:
    """Ensure every business module has an in-module Masters tab and an in-module Reports tab (never kicks user out!)."""
    for mod in MODULES_CATALOG:
        mid = mod.get("id")
        if mid in ("home", "day_book", "all_masters", "all_reports", "admin_tools", "search_tools_mod"):
            continue
        tabs = mod.setdefault("sub_tabs", [])
        # Replace any legacy external route on Reports tab with in-module reports view
        rep_tab = next((t for t in tabs if t.get("id") == "reports"), None)
        if rep_tab:
            rep_tab.pop("route", None)
            rep_tab["kind"] = "reports"
        elif mid in MODULE_REPORTS_MAP:
            tabs.append({"id": "reports", "label": "Reports", "level": "basic", "kind": "reports"})
        # Ensure a dedicated Masters sub-tab exists right before Reports (keeping All Masters hub too!)
        if mid in MODULE_MASTERS_MAP and not any(t.get("id") == "masters" for t in tabs):
            m_tab = {"id": "masters", "label": "Masters", "level": "basic", "kind": "masters"}
            rep_idx = next((i for i, t in enumerate(tabs) if t.get("id") == "reports"), len(tabs))
            tabs.insert(rep_idx, m_tab)


_enrich_module_tabs()


def _append_unique_tab(mod: dict, tab_id: str, label: str, level: str, links: list[dict]) -> None:
    """Insert a categorized sub-tab right before Masters/Reports so tabs stay in logical order."""
    tabs = mod.setdefault("sub_tabs", [])
    existing = next((t for t in tabs if t.get("id") == tab_id), None)
    if existing:
        seen = {lnk.get("doctype") for lnk in existing.get("links", []) if lnk.get("doctype")}
        for lnk in links:
            if lnk.get("doctype") not in seen:
                existing.setdefault("links", []).append(lnk)
                seen.add(lnk.get("doctype"))
        return
    new_tab = {"id": tab_id, "label": label, "level": level, "links": links}
    insert_at = next((i for i, t in enumerate(tabs) if t.get("id") in ("masters", "reports")), len(tabs))
    tabs.insert(insert_at, new_tab)


def _complete_all_workspace_links() -> None:
    """Systematically place every remaining standard workspace DocType link into its matching module tab."""
    by_id = {m["id"]: m for m in MODULES_CATALOG}

    def _lnk(label: str, dt: str, level: str = "regular", single: bool = False) -> dict:
        d = {"label": label, "doctype": dt, "level": level}
        if single:
            d["single"] = True
        return d

    if "sales" in by_id:
        _append_unique_tab(by_id["sales"], "pos_loyalty", "POS & Bundles", "regular", [
            _lnk("POS Profile", "POS Profile", "regular"),
            _lnk("POS Opening Entry", "POS Opening Entry", "regular"),
            _lnk("POS Closing Entry", "POS Closing Entry", "regular"),
            _lnk("Product Bundle", "Product Bundle", "regular"),
            _lnk("Loyalty Point Entry", "Loyalty Point Entry", "advance"),
        ])

    if "purchase" in by_id:
        _append_unique_tab(by_id["purchase"], "supplier_extras", "Imports & Scorecard", "advance", [
            _lnk("Import Supplier Invoice", "Import Supplier Invoice", "advance"),
            _lnk("Product Bundle", "Product Bundle", "regular"),
            _lnk("Supplier Scorecard Criteria", "Supplier Scorecard Criteria", "advance"),
            _lnk("Supplier Scorecard Standing", "Supplier Scorecard Standing", "advance"),
            _lnk("Supplier Scorecard Variable", "Supplier Scorecard Variable", "advance"),
        ])

    if "cash_bank" in by_id:
        _append_unique_tab(by_id["cash_bank"], "reco", "Bank Reco", "regular", [
            _lnk("Bank Clearance", "Bank Clearance", "regular", single=True),
            _lnk("Journal Entry Template", "Journal Entry Template", "regular"),
            _lnk("Payment Term", "Payment Term", "basic"),
            _lnk("Payment Gateway Account", "Payment Gateway Account", "advance"),
        ])

    if "gst_tax" in by_id:
        _append_unique_tab(by_id["gst_tax"], "returns", "GST Returns", "basic", [
            _lnk("GST Inward Supply", "GST Inward Supply", "regular"),
            _lnk("GST Return Log", "GST Return Log", "regular"),
            _lnk("GSTR 3B Report", "GSTR 3B Report", "basic"),
        ])

    if "stock" in by_id:
        _append_unique_tab(by_id["stock"], "dispatch_tools", "Dispatch & Stock Tools", "regular", [
            _lnk("Delivery Trip", "Delivery Trip", "regular"),
            _lnk("Installation Note", "Installation Note", "regular"),
            _lnk("Product Bundle", "Product Bundle", "regular"),
            _lnk("Quick Stock Balance", "Quick Stock Balance", "basic", single=True),
            _lnk("Item Variant Settings", "Item Variant Settings", "advance", single=True),
        ])

    if "expenses" in by_id:
        _append_unique_tab(by_id["expenses"], "travel_fleet", "Travel & Vehicles", "regular", [
            _lnk("Travel Request", "Travel Request", "regular"),
            _lnk("Purpose of Travel", "Purpose of Travel", "regular"),
            _lnk("Driver", "Driver", "regular"),
            _lnk("Vehicle", "Vehicle", "regular"),
            _lnk("Vehicle Log", "Vehicle Log", "regular"),
            _lnk("Vehicle Service Item", "Vehicle Service Item", "regular"),
        ])

    if "crm" in by_id:
        _append_unique_tab(by_id["crm"], "outreach_service", "Campaigns & Contracts", "regular", [
            _lnk("Contract", "Contract", "regular"),
            _lnk("Email Campaign", "Email Campaign", "regular"),
            _lnk("Email Group", "Email Group", "regular"),
            _lnk("Newsletter", "Newsletter", "regular"),
            _lnk("Communication", "Communication", "regular"),
            _lnk("SMS Log", "SMS Log", "advance"),
            _lnk("Maintenance Schedule", "Maintenance Schedule", "regular"),
            _lnk("Maintenance Visit", "Maintenance Visit", "regular"),
        ])

    if "manufacturing" in by_id:
        _append_unique_tab(by_id["manufacturing"], "production", "Production", "advance", [
            _lnk("BOM Creator", "BOM Creator", "advance"),
            _lnk("Downtime Entry", "Downtime Entry", "advance"),
        ])

    if "hr_payroll" in by_id:
        _append_unique_tab(by_id["hr_payroll"], "leaves_shifts", "Leaves & Shifts", "regular", [
            _lnk("Attendance Request", "Attendance Request", "regular"),
            _lnk("Employee Checkin", "Employee Checkin", "regular"),
            _lnk("Upload Attendance", "Upload Attendance", "regular", single=True),
            _lnk("Shift Request", "Shift Request", "regular"),
            _lnk("Shift Schedule", "Shift Schedule", "advance"),
            _lnk("Shift Schedule Assignment", "Shift Schedule Assignment", "advance"),
            _lnk("Leave Allocation", "Leave Allocation", "regular"),
            _lnk("Leave Policy Assignment", "Leave Policy Assignment", "regular"),
            _lnk("Leave Control Panel", "Leave Control Panel", "regular", single=True),
            _lnk("Leave Block List", "Leave Block List", "advance"),
            _lnk("Leave Period", "Leave Period", "advance"),
            _lnk("Leave Encashment", "Leave Encashment", "advance"),
            _lnk("Compensatory Leave Request", "Compensatory Leave Request", "advance"),
        ])
        _append_unique_tab(by_id["hr_payroll"], "benefits_payout", "Salary Payout & Tax Benefits", "advance", [
            _lnk("Payroll Period", "Payroll Period", "advance"),
            _lnk("Salary Structure Assignment", "Salary Structure Assignment", "advance"),
            _lnk("Bulk Salary Structure Assignment", "Bulk Salary Structure Assignment", "advance", single=True),
            _lnk("Employee Incentive", "Employee Incentive", "advance"),
            _lnk("Retention Bonus", "Retention Bonus", "advance"),
            _lnk("Salary Withholding", "Salary Withholding", "advance"),
            _lnk("Employee Benefit Application", "Employee Benefit Application", "advance"),
            _lnk("Employee Benefit Claim", "Employee Benefit Claim", "advance"),
            _lnk("Employee Tax Exemption Category", "Employee Tax Exemption Category", "advance"),
            _lnk("Employee Tax Exemption Sub Category", "Employee Tax Exemption Sub Category", "advance"),
            _lnk("Employee Tax Exemption Declaration", "Employee Tax Exemption Declaration", "advance"),
            _lnk("Employee Tax Exemption Proof Submission", "Employee Tax Exemption Proof Submission", "advance"),
        ])
        _append_unique_tab(by_id["hr_payroll"], "recruitment", "Recruitment", "advance", [
            _lnk("Staffing Plan", "Staffing Plan", "advance"),
            _lnk("Job Requisition", "Job Requisition", "advance"),
            _lnk("Job Opening", "Job Opening", "advance"),
            _lnk("Job Applicant", "Job Applicant", "advance"),
            _lnk("Employee Referral", "Employee Referral", "advance"),
            _lnk("Interview Type", "Interview Type", "advance"),
            _lnk("Interview Round", "Interview Round", "advance"),
            _lnk("Interview", "Interview", "advance"),
            _lnk("Interview Feedback", "Interview Feedback", "advance"),
            _lnk("Job Offer", "Job Offer", "advance"),
            _lnk("Appointment Letter Template", "Appointment Letter Template", "advance"),
            _lnk("Appointment Letter", "Appointment Letter", "advance"),
        ])
        _append_unique_tab(by_id["hr_payroll"], "lifecycle_training", "Lifecycle & Training", "advance", [
            _lnk("Employee Group", "Employee Group", "advance"),
            _lnk("Employee Onboarding Template", "Employee Onboarding Template", "advance"),
            _lnk("Employee Onboarding", "Employee Onboarding", "advance"),
            _lnk("Employee Promotion", "Employee Promotion", "advance"),
            _lnk("Employee Transfer", "Employee Transfer", "advance"),
            _lnk("Employee Skill Map", "Employee Skill Map", "advance"),
            _lnk("Employee Grievance", "Employee Grievance", "advance"),
            _lnk("Grievance Type", "Grievance Type", "advance"),
            _lnk("Employee Separation Template", "Employee Separation Template", "advance"),
            _lnk("Employee Separation", "Employee Separation", "advance"),
            _lnk("Exit Interview", "Exit Interview", "advance"),
            _lnk("Full and Final Statement", "Full and Final Statement", "advance"),
            _lnk("Training Program", "Training Program", "advance"),
            _lnk("Training Event", "Training Event", "advance"),
            _lnk("Training Result", "Training Result", "advance"),
            _lnk("Training Feedback", "Training Feedback", "advance"),
            _lnk("Daily Work Summary Group", "Daily Work Summary Group", "advance"),
            _lnk("Daily Work Summary", "Daily Work Summary", "advance"),
            _lnk("Travel Request", "Travel Request", "regular"),
        ])
        _append_unique_tab(by_id["hr_payroll"], "performance", "Performance & Goals", "advance", [
            _lnk("Appraisal Cycle", "Appraisal Cycle", "advance"),
            _lnk("Appraisal Template", "Appraisal Template", "advance"),
            _lnk("Appraisal", "Appraisal", "advance"),
            _lnk("Goal", "Goal", "advance"),
            _lnk("KRA", "KRA", "advance"),
            _lnk("Employee Feedback Criteria", "Employee Feedback Criteria", "advance"),
            _lnk("Employee Performance Feedback", "Employee Performance Feedback", "advance"),
            _lnk("Energy Point Settings", "Energy Point Settings", "advance", single=True),
        ])

    if "assets_projects" in by_id:
        _append_unique_tab(by_id["assets_projects"], "assets", "Fixed Assets", "advance", [
            _lnk("Asset Capitalization", "Asset Capitalization", "advance"),
            _lnk("Asset Maintenance Log", "Asset Maintenance Log", "advance"),
            _lnk("Asset Repair", "Asset Repair", "advance"),
            _lnk("Asset Value Adjustment", "Asset Value Adjustment", "advance"),
        ])
        _append_unique_tab(by_id["assets_projects"], "projects", "Projects", "advance", [
            _lnk("Project Update", "Project Update", "advance"),
        ])

    if "support_quality" in by_id:
        _append_unique_tab(by_id["support_quality"], "tickets", "Tickets", "regular", [
            _lnk("Maintenance Schedule", "Maintenance Schedule", "regular"),
            _lnk("Maintenance Visit", "Maintenance Visit", "regular"),
        ])
        _append_unique_tab(by_id["support_quality"], "quality", "Quality", "advance", [
            _lnk("Quality Action", "Quality Action", "advance"),
            _lnk("Quality Review", "Quality Review", "advance"),
            _lnk("Quality Meeting", "Quality Meeting", "advance"),
            _lnk("Quality Feedback Template", "Quality Feedback Template", "advance"),
            _lnk("Quality Feedback", "Quality Feedback", "advance"),
        ])

    if "admin_tools" in by_id:
        _append_unique_tab(by_id["admin_tools"], "users", "Users & Access", "basic", [
            _lnk("Role Permission for Page and Report", "Role Permission for Page and Report", "advance", single=True),
            _lnk("User Type", "User Type", "advance"),
        ])
        _append_unique_tab(by_id["admin_tools"], "templates", "Print & Alerts", "regular", [
            _lnk("Print Style", "Print Style", "advance"),
            _lnk("Notification Settings", "Notification Settings", "regular"),
            _lnk("Workflow Action", "Workflow Action", "advance"),
        ])

    if "integrations_mod" in by_id:
        _append_unique_tab(by_id["integrations_mod"], "external_sync", "External Sync & Logs", "advance", [
            _lnk("Dropbox Settings", "Dropbox Settings", "advance", single=True),
            _lnk("Google Drive", "Google Drive", "advance", single=True),
            _lnk("S3 Backup Settings", "S3 Backup Settings", "advance", single=True),
            _lnk("OAuth Provider Settings", "OAuth Provider Settings", "advance", single=True),
            _lnk("Push Notification Settings", "Push Notification Settings", "advance", single=True),
        ])

    if "website_mod" in by_id:
        _append_unique_tab(by_id["website_mod"], "web_settings", "Website Settings", "advance", [
            _lnk("About Us Settings", "About Us Settings", "advance", single=True),
            _lnk("Contact Us Settings", "Contact Us Settings", "advance", single=True),
            _lnk("Website Script", "Website Script", "advance", single=True),
            _lnk("Website Slideshow", "Website Slideshow", "advance"),
            _lnk("Newsletter", "Newsletter", "regular"),
        ])

    if "tools_mod" in by_id:
        _append_unique_tab(by_id["tools_mod"], "productivity", "Productivity", "basic", [
            _lnk("Assignment Rule", "Assignment Rule", "regular"),
            _lnk("Auto Repeat", "Auto Repeat", "regular"),
            _lnk("Communication", "Communication", "regular"),
            _lnk("Email Group", "Email Group", "regular"),
            _lnk("Newsletter", "Newsletter", "regular"),
            _lnk("Milestone", "Milestone", "advance"),
            _lnk("Notification Settings", "Notification Settings", "regular"),
        ])

    if "build_mod" in by_id:
        _append_unique_tab(by_id["build_mod"], "schema_layout", "Forms & Fields", "advance", [
            _lnk("Module Onboarding", "Module Onboarding", "advance"),
            _lnk("Navbar Settings", "Navbar Settings", "advance", single=True),
            _lnk("Package", "Package", "advance"),
            _lnk("Package Import", "Package Import", "advance"),
            _lnk("Translation", "Translation", "advance"),
            _lnk("RQ Job", "RQ Job", "advance"),
            _lnk("Scheduled Job Log", "Scheduled Job Log", "advance"),
            _lnk("Energy Point Settings", "Energy Point Settings", "advance", single=True),
        ])


_complete_all_workspace_links()

def _expand_day_book_transactions() -> None:
    """Include every module's business transactions inside Universal Day Book (zero duplicates)."""
    existing = {d["doctype"] for d in DAY_BOOK_DOCTYPES}
    extras: list[tuple[str, str, str, str, str, str, str]] = [
        # (doctype, module, voucher_label, date_field, party_field, amount_field, status_field)
        ("POS Opening Entry", "Sales", "POS Opening", "posting_date", "user", "", "status"),
        ("POS Closing Entry", "Sales", "POS Closing", "posting_date", "user", "grand_total", "status"),
        ("POS Invoice Merge Log", "Sales", "POS Merge Log", "posting_date", "customer", "", ""),
        ("Installation Note", "Sales", "Installation Note", "inst_date", "customer", "", ""),
        ("Bill of Entry", "GST & Tax", "Bill of Entry", "posting_date", "", "total_taxes", ""),
        ("ISD Distribution Invoice", "GST & Tax", "ISD Distribution", "posting_date", "", "total_tax", ""),
        ("ISD Recipient Invoice", "GST & Tax", "ISD Recipient", "posting_date", "", "total_tax", ""),
        ("C-Form", "GST & Tax", "C-Form", "received_date", "customer", "total_amount", ""),
        ("Payment Request", "Cash & Bank", "Payment Request", "transaction_date", "party", "grand_total", "status"),
        ("Payment Order", "Cash & Bank", "Payment Order", "posting_date", "", "", ""),
        ("Bank Transaction", "Cash & Bank", "Bank Transaction", "date", "party", "deposit", "status"),
        ("Bank Guarantee", "Cash & Bank", "Bank Guarantee", "start_date", "customer", "amount", ""),
        ("Cashier Closing", "Cash & Bank", "Cashier Closing", "date", "user", "net_amount", ""),
        ("Dunning", "Cash & Bank", "Dunning Notice", "posting_date", "customer", "grand_total", "status"),
        ("Invoice Discounting", "Cash & Bank", "Invoice Discounting", "posting_date", "", "total_amount", "status"),
        ("Budget", "Accounting", "Budget", "creation", "cost_center", "", ""),
        ("Cost Center Allocation", "Accounting", "Cost Center Allocation", "valid_from", "main_cost_center", "", ""),
        ("Share Transfer", "Accounting", "Share Transfer", "date", "from_shareholder", "amount", ""),
        ("Period Closing Voucher", "Accounting", "Period Closing", "transaction_date", "", "", ""),
        ("Exchange Rate Revaluation", "Accounting", "FX Revaluation", "posting_date", "", "total_gain_loss", ""),
        ("Unreconcile Payment", "Accounting", "Unreconcile Payment", "creation", "company", "", ""),
        ("Pick List", "Stock", "Pick List", "creation", "customer", "", "status"),
        ("Packing Slip", "Stock", "Packing Slip", "creation", "delivery_note", "", ""),
        ("Delivery Trip", "Stock", "Delivery Trip", "departure_time", "driver_name", "", "status"),
        ("Shipment", "Stock", "Shipment", "pickup_date", "delivery_customer", "", "status"),
        ("Stock Reconciliation", "Stock", "Stock Reconciliation", "posting_date", "", "difference_amount", ""),
        ("Quality Inspection", "Stock", "Quality Inspection", "report_date", "item_code", "", "status"),
        ("Serial and Batch Bundle", "Stock", "Serial/Batch Bundle", "posting_datetime", "item_code", "total_amount", ""),
        ("Stock Reservation Entry", "Stock", "Stock Reservation", "creation", "item_code", "", "status"),
        ("BOM", "Manufacturing", "BOM", "creation", "item", "total_cost", ""),
        ("BOM Creator", "Manufacturing", "BOM Creator", "creation", "item_code", "raw_material_cost", "status"),
        ("BOM Update Log", "Manufacturing", "BOM Update", "creation", "", "", "status"),
        ("Blanket Order", "Manufacturing", "Blanket Order", "from_date", "customer", "", ""),
        ("Production Plan", "Manufacturing", "Production Plan", "posting_date", "", "", "status"),
        ("Job Card", "Manufacturing", "Job Card", "posting_date", "work_order", "", "status"),
        ("Subcontracting Order", "Manufacturing", "Subcontract Order", "transaction_date", "supplier", "total", "status"),
        ("Subcontracting Receipt", "Manufacturing", "Subcontract Receipt", "posting_date", "supplier", "total", "status"),
        ("Duty DrawBack Claim", "EXIM", "Duty Drawback", "posting_date", "", "total_debit_amount", ""),
        ("Rodtep Claim", "EXIM", "RoDTEP Claim", "posting_date", "", "total_debit_amount", ""),
        ("Forward Booking", "EXIM", "Forward Booking", "booking_date", "bank", "amount", "status"),
        ("Asset", "Assets", "Asset", "purchase_date", "asset_name", "gross_purchase_amount", "status"),
        ("Asset Capitalization", "Assets", "Asset Capitalization", "posting_date", "target_item_code", "total_value", ""),
        ("Asset Maintenance Log", "Assets", "Asset Maintenance", "due_date", "asset_name", "", "maintenance_status"),
        ("Asset Movement", "Assets", "Asset Movement", "transaction_date", "", "", ""),
        ("Asset Repair", "Assets", "Asset Repair", "failure_date", "asset_name", "repair_cost", "repair_status"),
        ("Asset Value Adjustment", "Assets", "Asset Value Adjust", "date", "asset", "difference_amount", ""),
        ("Asset Depreciation Schedule", "Assets", "Asset Depreciation", "creation", "asset", "", "status"),
        ("Asset Shift Allocation", "Assets", "Asset Shift Alloc", "creation", "asset", "", ""),
        ("Project Update", "Projects", "Project Update", "date", "project", "", ""),
        ("Timesheet", "Projects", "Timesheet", "start_date", "employee_name", "total_billable_amount", "status"),
        ("Contract", "CRM", "Contract", "start_date", "party_name", "", "status"),
        ("Maintenance Schedule", "Support", "Maintenance Schedule", "transaction_date", "customer", "", "status"),
        ("Maintenance Visit", "Support", "Maintenance Visit", "mntc_date", "customer", "", "completion_status"),
        ("Supplier Scorecard Period", "Purchase", "Supplier Scorecard", "start_date", "supplier", "total_score", ""),
        ("Attendance", "HR & Payroll", "Attendance", "attendance_date", "employee_name", "", "status"),
        ("Attendance Request", "HR & Payroll", "Attendance Request", "from_date", "employee_name", "", ""),
        ("Leave Application", "HR & Payroll", "Leave Application", "from_date", "employee_name", "", "status"),
        ("Leave Allocation", "HR & Payroll", "Leave Allocation", "from_date", "employee_name", "", ""),
        ("Leave Encashment", "HR & Payroll", "Leave Encashment", "encashment_date", "employee_name", "encashment_amount", ""),
        ("Compensatory Leave Request", "HR & Payroll", "Comp-Off Request", "work_from_date", "employee_name", "", ""),
        ("Shift Assignment", "HR & Payroll", "Shift Assignment", "start_date", "employee_name", "", "status"),
        ("Shift Request", "HR & Payroll", "Shift Request", "from_date", "employee_name", "", "status"),
        ("Travel Request", "HR & Payroll", "Travel Request", "creation", "employee_name", "", ""),
        ("Vehicle Log", "Expenses", "Vehicle Log", "date", "employee", "price", ""),
        ("Payroll Entry", "HR & Payroll", "Payroll Entry", "posting_date", "department", "", "status"),
        ("Additional Salary", "HR & Payroll", "Additional Salary", "payroll_date", "employee_name", "amount", ""),
        ("Salary Structure Assignment", "HR & Payroll", "Salary Assignment", "from_date", "employee_name", "base", ""),
        ("Employee Incentive", "HR & Payroll", "Employee Incentive", "payroll_date", "employee_name", "incentive_amount", ""),
        ("Retention Bonus", "HR & Payroll", "Retention Bonus", "bonus_payment_date", "employee_name", "bonus_amount", ""),
        ("Salary Withholding", "HR & Payroll", "Salary Withholding", "from_date", "employee_name", "", "status"),
        ("Gratuity", "HR & Payroll", "Gratuity", "posting_date", "employee_name", "amount", "status"),
        ("Employee Benefit Application", "HR & Payroll", "Benefit Application", "date", "employee_name", "max_benefits", ""),
        ("Employee Benefit Claim", "HR & Payroll", "Benefit Claim", "claim_date", "employee_name", "claimed_amount", ""),
        ("Employee Tax Exemption Declaration", "HR & Payroll", "Tax Declaration", "creation", "employee_name", "total_declared_amount", ""),
        ("Employee Tax Exemption Proof Submission", "HR & Payroll", "Tax Proof", "submission_date", "employee_name", "total_actual_amount", ""),
        ("Employee Other Income", "HR & Payroll", "Other Income", "creation", "employee_name", "amount", ""),
        ("Appraisal", "HR & Payroll", "Appraisal", "start_date", "employee_name", "final_score", ""),
        ("Employee Promotion", "HR & Payroll", "Employee Promotion", "promotion_date", "employee_name", "", ""),
        ("Employee Transfer", "HR & Payroll", "Employee Transfer", "transfer_date", "employee_name", "", ""),
        ("Employee Onboarding", "HR & Payroll", "Onboarding", "date_of_joining", "employee_name", "", "boarding_status"),
        ("Employee Separation", "HR & Payroll", "Separation", "resignation_letter_date", "employee_name", "", "boarding_status"),
        ("Exit Interview", "HR & Payroll", "Exit Interview", "date", "employee_name", "", "status"),
        ("Full and Final Statement", "HR & Payroll", "Full & Final", "transaction_date", "employee_name", "total_payable_amount", "status"),
        ("Employee Grievance", "HR & Payroll", "Employee Grievance", "date", "raised_by", "", "status"),
        ("Training Event", "HR & Payroll", "Training Event", "start_time", "event_name", "", "event_status"),
        ("Training Result", "HR & Payroll", "Training Result", "creation", "training_event", "", ""),
        ("Training Feedback", "HR & Payroll", "Training Feedback", "creation", "employee_name", "", ""),
        ("Staffing Plan", "HR & Payroll", "Staffing Plan", "from_date", "department", "total_estimated_budget", ""),
        ("Job Offer", "HR & Payroll", "Job Offer", "offer_date", "applicant_name", "", "status"),
        ("Interview", "HR & Payroll", "Interview", "scheduled_on", "job_applicant", "", "status"),
        ("Interview Feedback", "HR & Payroll", "Interview Feedback", "creation", "job_applicant", "", ""),
        ("Employee Referral", "HR & Payroll", "Employee Referral", "date", "first_name", "", "status"),
    ]
    for dt, mod, lbl, df, pf, af, sf in extras:
        if dt in existing:
            continue
        existing.add(dt)
        DAY_BOOK_DOCTYPES.append({
            "doctype": dt,
            "module": mod,
            "voucher_label": lbl,
            "date_field": df,
            "party_field": pf,
            "amount_field": af,
            "status_field": sf,
        })


_expand_day_book_transactions()
