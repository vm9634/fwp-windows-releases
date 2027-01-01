"""Contract tests for fwp_simple_ui (pure Python — runs in CI without MariaDB)."""

from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fwp_simple_ui"))

from fwp_simple_ui.catalog import (  # noqa: E402
    DAY_BOOK_DOCTYPES,
    FORM_PROGRESSIVE_FIELDS,
    MASTERS_CATALOG,
    MODULES_CATALOG,
    MORE_FIELDS_OPTIONS,
    REPORT_CATEGORIES,
    classify_report,
    is_visible_at_level,
)
from fwp_simple_ui.starter_data import (  # noqa: E402
    COA_PRESETS,
    COMMON_INDIAN_UOMS,
    EXPENSE_CLAIM_TYPES,
    GST_SLAB_RATES,
    INDIAN_PAYMENT_MODES,
    INDIAN_PAYMENT_TERMS,
    LANDED_COST_TEMPLATES,
)


class FwpSimpleUiContractsTest(unittest.TestCase):
    def test_level_visibility_hierarchy(self) -> None:
        self.assertTrue(is_visible_at_level("basic", "basic"))
        self.assertFalse(is_visible_at_level("regular", "basic"))
        self.assertFalse(is_visible_at_level("advance", "regular"))
        self.assertTrue(is_visible_at_level("basic", "advance"))
        self.assertTrue(is_visible_at_level("regular", "advance"))
        self.assertTrue(is_visible_at_level("advance", "advance"))

    def test_required_modules_and_subtabs_present(self) -> None:
        ids = {m["id"] for m in MODULES_CATALOG}
        for req in ("home", "day_book", "all_masters", "all_reports", "sales", "purchase", "cash_bank", "gst_tax", "stock", "expenses", "landed_cost", "exim", "manufacturing", "hr_payroll", "assets_projects"):
            self.assertIn(req, ids)
        for m in MODULES_CATALOG:
            self.assertIn(m["level"], ("basic", "regular", "advance"))
            self.assertGreaterEqual(len(m.get("sub_tabs", [])), 2, f"{m['id']} needs sub-tabs")

    def test_purchase_and_sales_order_docs_covered(self) -> None:
        purchase_links = {
            lnk["doctype"]
            for m in MODULES_CATALOG
            if m["id"] == "purchase"
            for tab in m["sub_tabs"]
            for lnk in tab.get("links", [])
        }
        sales_links = {
            lnk["doctype"]
            for m in MODULES_CATALOG
            if m["id"] == "sales"
            for tab in m["sub_tabs"]
            for lnk in tab.get("links", [])
        }
        for dt in ("Material Request", "Request for Quotation", "Supplier Quotation", "Purchase Order", "Purchase Receipt", "Purchase Invoice"):
            self.assertIn(dt, purchase_links)
        for dt in ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice"):
            self.assertIn(dt, sales_links)

    def test_all_masters_has_coa_uom_tax_and_advance_masters(self) -> None:
        doctypes = {m["doctype"] for m in MASTERS_CATALOG}
        for req in ("Customer", "Supplier", "Item", "UOM", "UOM Conversion Factor", "Account", "Bank Account", "Mode of Payment", "GST HSN Code", "Price List", "Payment Terms Template", "Warehouse", "Cost Center", "BOM", "Employee", "Asset Category", "Customs Tariff Number", "Incoterm"):
            self.assertIn(req, doctypes)
        tabs = {m["tab"] for m in MASTERS_CATALOG}
        self.assertGreaterEqual(len(tabs), 8)

    def test_day_book_covers_all_modules_and_transactions(self) -> None:
        dts = {d["doctype"] for d in DAY_BOOK_DOCTYPES}
        for req in ("Sales Invoice", "Sales Order", "Purchase Invoice", "Purchase Order", "Material Request", "Request for Quotation", "Payment Entry", "Journal Entry", "Stock Entry", "Landed Cost Voucher", "Expense Claim", "Work Order"):
            self.assertIn(req, dts)
        mods = {d["module"] for d in DAY_BOOK_DOCTYPES}
        self.assertGreaterEqual(len(mods), 10)
        self.assertGreaterEqual(len(DAY_BOOK_DOCTYPES), 100)

    def test_report_classifier_categorizes_gst_and_accounts(self) -> None:
        g = classify_report("GSTR-1", "GST India")
        self.assertEqual(g["category"], "GST & Tax")
        self.assertEqual(g["sub_menu"], "GST Returns")
        tb = classify_report("Trial Balance", "Accounts")
        self.assertEqual(tb["category"], "Accounts")
        self.assertEqual(tb["priority"], 3)
        self.assertLess(classify_report("Balance Sheet", "Accounts")["priority"], classify_report("Stock Balance", "Stock")["priority"])
        self.assertGreaterEqual(len(REPORT_CATEGORIES), 10)

    def test_indian_starter_data_complete(self) -> None:
        self.assertIn("Nos", COMMON_INDIAN_UOMS)
        self.assertIn("Kg", COMMON_INDIAN_UOMS)
        self.assertIn("Box", COMMON_INDIAN_UOMS)
        self.assertEqual(GST_SLAB_RATES, (0, 5, 12, 18, 28))
        self.assertTrue(any(pm["mode_of_payment"] == "UPI" for pm in INDIAN_PAYMENT_MODES))
        self.assertTrue(any("MSME" in pt["template_name"] for pt in INDIAN_PAYMENT_TERMS))
        self.assertGreaterEqual(len(EXPENSE_CLAIM_TYPES), 5)
        self.assertGreaterEqual(len(LANDED_COST_TEMPLATES), 2)
        for preset in ("trading", "service", "manufacturing", "exim"):
            self.assertIn(preset, COA_PRESETS)
            self.assertGreaterEqual(len(COA_PRESETS[preset]["accounts"]), 8)

    def test_progressive_forms_cover_daily_doctypes(self) -> None:
        for dt in ("Sales Invoice", "Purchase Invoice", "Payment Entry", "Sales Order", "Purchase Order", "Material Request", "Item", "Customer", "Supplier"):
            self.assertIn(dt, FORM_PROGRESSIVE_FIELDS)
            self.assertTrue(FORM_PROGRESSIVE_FIELDS[dt]["more"])
            self.assertTrue(FORM_PROGRESSIVE_FIELDS[dt]["advanced"])

    def test_zero_unapproved_third_party_brand_names_in_app_ui(self) -> None:
        banned = ("tally", "zoho")
        app_root = ROOT / "fwp_simple_ui"
        for fp in app_root.rglob("*"):
            if fp.is_file() and fp.suffix in (".py", ".js", ".css", ".json", ".md"):
                txt = fp.read_text(encoding="utf-8").lower()
                for word in banned:
                    self.assertNotIn(word, txt, f"Found unapproved brand '{word}' in {fp.relative_to(ROOT)}")

    def test_setup_wizard_fix_fwp018_and_profile_toggle_present(self) -> None:
        css = (ROOT / "fwp_simple_ui" / "fwp_simple_ui" / "public" / "css" / "fwp_simple_ui.css").read_text(encoding="utf-8")
        js = (ROOT / "fwp_simple_ui" / "fwp_simple_ui" / "public" / "js" / "fwp_simple_ui.js").read_text(encoding="utf-8")
        setup_py = (ROOT / "fwp_simple_ui" / "fwp_simple_ui" / "setup.py").read_text(encoding="utf-8")
        self.assertIn("setup-wizard", css)
        self.assertIn("max-width: 580px", css)
        self.assertIn("toolbar-user", js)
        self.assertIn("fwp-simple-mode-chk", js)
        self.assertIn("fwp-app-sidebar", js)
        self.assertIn("fwp-rail-arrow", js)
        self.assertIn("fwp-nav-back-btn", js)
        self.assertIn("fwp-more-dot-btn", js)
        self.assertIn("fwp-rail-cluster", js)
        self.assertIn("frappe-framework-logo.svg", js)
        self.assertIn("#eaf5fc", css)
        self.assertIn('"default": "0"', setup_py)
        # Ensure future EXE installs keep pure default ERPNext masters (never auto-seed custom masters)
        self.assertNotIn("    seed_indian_starters()", setup_py)
        # Ensure Basic / Regular / Advance / Setup / Extra are strictly separated
        # Day Book sits ABOVE All Masters inside Basic; Search-Only Tools lives in Extra!
        groups = {m.get("group") for m in MODULES_CATALOG}
        for g in ("basic", "regular", "advance", "setup", "extra"):
            self.assertIn(g, groups)
        basic_ids = [m["id"] for m in MODULES_CATALOG if m.get("group") == "basic"]
        self.assertLess(basic_ids.index("day_book"), basic_ids.index("all_masters"))
        extra_ids = {m["id"] for m in MODULES_CATALOG if m.get("group") == "extra"}
        self.assertIn("search_tools_mod", extra_ids)
        admin_mod = next(m for m in MODULES_CATALOG if m["id"] == "admin_tools")
        admin_tabs = {t["id"] for t in admin_mod["sub_tabs"]}
        self.assertIn("advance_setup", admin_tabs)
        # Verify natural SMB workflow sequence for Sales & Purchase (+ categorized extras, Masters & Reports!)
        sales_mod = next(m for m in MODULES_CATALOG if m["id"] == "sales")
        self.assertEqual([t["id"] for t in sales_mod["sub_tabs"]], ["orders", "delivery", "invoices", "returns", "pos_loyalty", "masters", "reports"])
        pur_mod = next(m for m in MODULES_CATALOG if m["id"] == "purchase")
        self.assertEqual([t["id"] for t in pur_mod["sub_tabs"]], ["rfq", "orders", "bills", "returns", "supplier_extras", "masters", "reports"])
        # Verify M7.6 all ERPNext workspaces mapped + in-module Masters/Reports + top Create link
        all_mod_ids = {m["id"] for m in MODULES_CATALOG}
        for req in ("accounting_adv", "integrations_mod", "website_mod", "tools_mod", "build_mod"):
            self.assertIn(req, all_mod_ids)
        mod_js = (ROOT / "fwp_simple_ui" / "fwp_simple_ui" / "fwp_simple_ui" / "page" / "fwp_module" / "fwp_module.js").read_text(encoding="utf-8")
        self.assertIn("get_module_masters", mod_js)
        self.assertIn("get_module_reports", mod_js)
        self.assertIn("fwp-link-create-top", js)
        # Verify Compact View toggle, EXIM rename, and Enter/Esc keyboard nav
        self.assertIn("fwp-form-compact-btn", js)
        self.assertIn("Export & Import (EXIM)", js)
        self.assertIn("Escape", js)
        self.assertIn("Enter", js)
        # Verify M7.3–M7.5 universal per-user per-tab More Fields, e-Way tab, discount inside More Fields & sticky state
        api_py = (ROOT / "fwp_simple_ui" / "fwp_simple_ui" / "api.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(len(MORE_FIELDS_OPTIONS), 10)
        self.assertIn("openMoreFieldsDialog", js)
        self.assertIn("fwp-mf-all", js)
        self.assertIn("fwp-mf-reset", js)
        self.assertIn("e-Way Bill &amp; e-Invoice", js)
        self.assertIn("fwp-eway-tab-pane", js)
        self.assertIn("reorderTotalsSection", js)
        self.assertIn("fwp-form-more-bar", js)
        self.assertIn("fwp-discount-section", js)
        self.assertIn("save_form_tab_state", js)
        self.assertIn("reset_form_tab_state", js)
        self.assertIn("attachSectionMemory", js)
        self.assertIn("attachTabSwitchHook", js)
        self.assertIn("def save_form_field_prefs(", api_py)
        self.assertIn("def save_form_tab_state(", api_py)
        self.assertIn("def reset_form_tab_state(", api_py)
        self.assertIn("def get_module_masters(", api_py)
        self.assertIn("def get_module_reports(", api_py)
        # Verify v0.6.4 (FWP-020, FWP-023, FWP-024): direct Basic Journal Entry, Find Any Option & mobile drawer/layout
        self.assertIn("journal_direct", basic_ids)
        self.assertIn("def find_any_option(", api_py)
        self.assertIn("openOptionFinderModal", js)
        self.assertIn("fwp-mobile-backdrop", js)
        self.assertIn("fwp-finder-row", css)
        self.assertIn("@media (max-width: 900px)", css)
        self.assertIn("@media (max-width: 540px)", css)
        # Verify v0.6.6 full-audit fixes: index-safe Link wrapper (NO DOM ul.insertBefore!),
        # shown.bs.tab, grid isolation, collapsible guard, Standard Mode isolation & mobile Hide Tabs!
        self.assertNotIn("ul.insertBefore(row", js)
        self.assertIn("installSafeLinkCreateTop", js)
        self.assertIn("shown.bs.tab", js)
        self.assertIn("isInGrid(", js)
        self.assertIn("isSectionCollapsible(", js)
        self.assertIn("fwp-split-shell.fwp-sub-hidden .fwp-left-tabs", css)
        # Verify zero virtual/missing Day Book fields in catalog regressions
        db_by_dt = {d["doctype"]: d for d in DAY_BOOK_DOCTYPES}
        self.assertEqual(db_by_dt["ISD Distribution Invoice"]["amount_field"], "total_tax")
        self.assertEqual(db_by_dt["C-Form"]["date_field"], "received_date")
        self.assertEqual(db_by_dt["Serial and Batch Bundle"]["date_field"], "posting_datetime")
        self.assertEqual(db_by_dt["Asset Value Adjustment"]["party_field"], "asset")
        # Verify v0.8.2 smart anywhere/alias search & clickable full rows
        self.assertIn("def _search_match_score(", api_py)
        self.assertIn("_SEARCH_ALIASES", api_py)
        self.assertIn('"numbering"', api_py)
        self.assertIn("fwpSearchMatch", js)
        self.assertIn("fwp-clickable-row", js)
        self.assertIn("fwp-clickable-row", mod_js)
        self.assertIn(".fwp-clickable-row", css)
        # Verify v0.8.3 optional AI Assistant & encrypted settings (zero hardcoded keys, draft-only, admin-gated)
        ai_py = (ROOT / "fwp_simple_ui" / "fwp_simple_ui" / "ai.py").read_text(encoding="utf-8")
        self.assertIn("builtin_offline", ai_py)
        self.assertIn("_protect_key", ai_py)
        self.assertIn("_is_admin_user", ai_py)
        self.assertIn("doc.insert()", ai_py)
        self.assertNotIn("doc.submit()", ai_py)
        self.assertIn("openAskAiModal", js)
        self.assertIn("openAiSettingsModal", js)
        self.assertIn("fwp-rail-ai-btn", css)
        self.assertIn("x-goog-api-key", ai_py)
        self.assertIn("_GEMINI_FALLBACK_CHAIN", ai_py)
        self.assertIn("gemini-4-hydrogen", ai_py)
        self.assertIn("gemini-3.5-flash-lite", ai_py)
        self.assertIn("history_json", ai_py)
        self.assertIn("_build_relevant_records_context", ai_py)
        self.assertIn("responseMimeType", ai_py)
        self.assertIn("frappe.cache.set_value", ai_py)
        self.assertIn("_clean_nav_query(q)", ai_py)
        # Verify v0.9.0 AI Agent actions & chat attachment option (safe draft-only, no deletes!)
        self.assertIn("def execute_agent_action(", ai_py)
        self.assertIn("_AGENT_BLOCKED_DOCTYPES", ai_py)
        self.assertIn("attachment_b64", ai_py)
        self.assertIn("fwp-ai-chat-file", js)
        self.assertIn("fwp-ai-new-chat", js)
        self.assertIn("fwp-ai-act-run", js)
        self.assertIn(".fwp-ai-action-card", css)
        # Verify v0.9.5 persistent chat history, auto-grow textarea & live step-by-step execution
        self.assertIn("def list_ai_chats(", ai_py)
        self.assertIn("def save_ai_chat(", ai_py)
        self.assertIn("def get_ai_chat(", ai_py)
        self.assertIn("def delete_ai_chat(", ai_py)
        self.assertIn("fwp-ai-hist-panel", js)
        self.assertIn("fwp-ai-textarea", js)
        self.assertIn("fwp-ai-run-all", js)
        self.assertIn(".fwp-ai-hist-panel", css)
        self.assertIn(".fwp-ai-textarea", css)
        # Verify v0.9.6 live human-like browser automation + minimized top hover pill
        self.assertIn("def get_agent_defaults(", ai_py)
        self.assertIn("runActionsLiveInBrowser", js)
        self.assertIn("fwp-agent-pill", js)
        self.assertIn("fwp-agent-cursor", js)
        self.assertIn("get_new_doc", js)
        self.assertIn("navigateLikeHumanToDoc", js)
        self.assertIn("typeTextVisually", js)
        self.assertIn(".fwp-agent-click-pulse", css)
        self.assertIn(".fwp-agent-active-field", css)
        self.assertIn("#fwp-agent-pill", css)
        self.assertNotIn("savesubmit", js)
        # Verify v0.9.14–v0.9.15 universal Print/Export/Email, Classic Format, Left–Right View & drill-down persistence
        self.assertIn("def get_t_format_statement(", api_py)
        self.assertIn("def send_page_email(", api_py)
        self.assertIn("def get_company_print_header(", api_py)
        self.assertIn("injectUniversalActionButtons", js)
        self.assertIn("injectTFormatSwitcher", js)
        self.assertIn("resolveLeftRightSpec", js)
        self.assertIn("resolveDrillTarget", js)
        self.assertIn("fwp_rep_view_mode", js)
        self.assertIn("Classic Format", js)
        self.assertIn(".fwp-uni-actions", css)
        self.assertIn(".fwp-tf-grid", css)
        self.assertIn(".fwp-cl-table", css)
        db_js = (ROOT / "fwp_simple_ui" / "fwp_simple_ui" / "fwp_simple_ui" / "page" / "fwp_day_book" / "fwp_day_book.js").read_text(encoding="utf-8")
        self.assertIn("fwp-db-mode-bar", db_js)
        self.assertIn("&bull;", db_js)


if __name__ == "__main__":
    unittest.main()

