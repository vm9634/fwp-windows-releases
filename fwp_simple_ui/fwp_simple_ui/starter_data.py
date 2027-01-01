"""Pre-defined Indian Business Starter Data (pure Python, zero hardcoded secrets).

Used by setup.py and apply_india_starter_preset() to give new businesses
ready-to-use UOMs, Payment Modes, Payment Terms, Expense Claim Types,
Landed Cost charge templates, and 4 clean Indian Chart of Accounts presets.
"""

from __future__ import annotations

COMMON_INDIAN_UOMS: list[str] = [
    "Nos", "Pcs", "Box", "Packet", "Kg", "Gm", "Ton", "Ltr", "ml",
    "Mtr", "Ft", "Sq.Ft", "Roll", "Dozen", "Set", "Pair", "Hour", "Day",
]

INDIAN_PAYMENT_MODES: list[dict] = [
    {"mode_of_payment": "Cash", "type": "Cash"},
    {"mode_of_payment": "UPI", "type": "Bank"},
    {"mode_of_payment": "Bank Transfer (NEFT/RTGS/IMPS)", "type": "Bank"},
    {"mode_of_payment": "Cheque", "type": "Bank"},
    {"mode_of_payment": "Card", "type": "Bank"},
    {"mode_of_payment": "Credit", "type": "General"},
]

INDIAN_PAYMENT_TERMS: list[dict] = [
    {"template_name": "Immediate", "credit_days": 0},
    {"template_name": "Net 7 Days", "credit_days": 7},
    {"template_name": "Net 15 Days", "credit_days": 15},
    {"template_name": "Net 30 Days", "credit_days": 30},
    {"template_name": "Net 45 Days (MSME)", "credit_days": 45},
    {"template_name": "Net 60 Days", "credit_days": 60},
]

EXPENSE_CLAIM_TYPES: list[dict] = [
    {"name": "Travel & Conveyance", "description": "Local and outstation business travel"},
    {"name": "Fuel & Vehicle", "description": "Petrol, diesel, toll, and parking"},
    {"name": "Food & Refreshments", "description": "Staff meals and client hospitality"},
    {"name": "Courier & Logistics", "description": "Postage, parcels, and local delivery"},
    {"name": "Phone & Internet", "description": "Mobile recharge and broadband bills"},
    {"name": "Office Supplies", "description": "Stationery, printing, and consumables"},
    {"name": "Repairs & Maintenance", "description": "Equipment and office upkeep"},
]

LANDED_COST_TEMPLATES: list[dict] = [
    {"name": "Import Shipment (Full)", "charges": ["Ocean / Air Freight", "Basic Customs Duty (BCD)", "Social Welfare Surcharge (SWS)", "Clearing & Forwarding (CHA)", "Port / Handling Charges", "Transit Insurance"]},
    {"name": "Domestic Freight", "charges": ["Transport / Freight Inward", "Loading & Unloading", "Transit Insurance"]},
]

GST_SLAB_RATES: tuple[int, ...] = (0, 5, 12, 18, 28)

COA_PRESETS: dict[str, dict] = {
    "trading": {
        "label": "Trading / Wholesale & Retail",
        "accounts": [
            {"account_name": "Sales - Goods", "root_type": "Income", "parent_hint": "Direct Income"},
            {"account_name": "Sales - Discount Given", "root_type": "Income", "parent_hint": "Direct Income"},
            {"account_name": "Purchases - Trading Goods", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Freight Inward", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Loading & Unloading", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Packing Material", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Shop / Office Rent", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Electricity & Water", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Staff Salary & Wages", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Bank Charges", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Audit & Professional Fees", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Internet & Telephone", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
        ],
    },
    "service": {
        "label": "Service / Agency / Consultant",
        "accounts": [
            {"account_name": "Sales - Services & Consulting", "root_type": "Income", "parent_hint": "Direct Income"},
            {"account_name": "Retainer Income", "root_type": "Income", "parent_hint": "Direct Income"},
            {"account_name": "Subcontractor / Freelancer Fees", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Software & Cloud Subscriptions", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Marketing & Advertising", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Office Rent", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Staff Salary", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Travel & Conveyance", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Bank & Payment Gateway Charges", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
        ],
    },
    "manufacturing": {
        "label": "Manufacturing",
        "accounts": [
            {"account_name": "Sales - Finished Goods", "root_type": "Income", "parent_hint": "Direct Income"},
            {"account_name": "Scrap Sales", "root_type": "Income", "parent_hint": "Indirect Income"},
            {"account_name": "Raw Material Consumption", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Factory Power & Fuel", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Direct Labour & Wages", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Job Work / Subcontracting Charges", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Factory Rent", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Machinery Repairs & Maintenance", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
            {"account_name": "Quality Testing Charges", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
        ],
    },
    "exim": {
        "label": "Export / Import (EXIM)",
        "accounts": [
            {"account_name": "Export Sales (Zero-Rated)", "root_type": "Income", "parent_hint": "Direct Income"},
            {"account_name": "Domestic Sales", "root_type": "Income", "parent_hint": "Direct Income"},
            {"account_name": "RoDTEP / Duty Drawback Income", "root_type": "Income", "parent_hint": "Indirect Income"},
            {"account_name": "Forex Gain / Loss", "root_type": "Income", "parent_hint": "Indirect Income"},
            {"account_name": "Basic Customs Duty (BCD)", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Social Welfare Surcharge (SWS)", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Ocean / Air Freight", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Clearing & Forwarding (CHA)", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Port & Terminal Handling Charges", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "Marine / Transit Insurance", "root_type": "Expense", "parent_hint": "Direct Expenses"},
            {"account_name": "LC & Export Bank Charges", "root_type": "Expense", "parent_hint": "Indirect Expenses"},
        ],
    },
}

