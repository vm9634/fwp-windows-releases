"""Whitelisted permission-checked APIs for Simple Business Mode (v0.6.7).

Includes:
- User UI prefs (default OFF)
- Universal Day Book (all modules & statuses)
- All Masters catalog (with module grouping, record counts, All tab)
- Central Categorized Reports Hub
- Module counts (with single-record Settings/Tool detection)
- Plain-language Feature & Starter Guide summary (zero technical jargon!)
- Idempotent Indian COA preset installer
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

import frappe
from frappe.utils import flt, getdate, today

from fwp_simple_ui.catalog import (
    DAY_BOOK_DOCTYPES,
    ESSENTIAL_MASTER_PRIORITY,
    FORM_PROGRESSIVE_FIELDS,
    LEVEL_RANK,
    MASTERS_CATALOG,
    MODULE_MASTERS_MAP,
    MODULE_REPORTS_MAP,
    MODULES_CATALOG,
    MORE_FIELDS_OPTIONS,
    REPORT_CATEGORIES,
    SIDEBAR_GROUPS,
    classify_report,
    is_visible_at_level,
)
from fwp_simple_ui.starter_data import (
    COA_PRESETS,
    COMMON_INDIAN_UOMS,
    EXPENSE_CLAIM_TYPES,
    GST_SLAB_RATES,
    INDIAN_PAYMENT_MODES,
    INDIAN_PAYMENT_TERMS,
    LANDED_COST_TEMPLATES,
)


def _normalize_level(level: str | None) -> str:
    val = (level or "advance").strip().lower()
    return val if val in ("basic", "regular", "advance") else "advance"


@frappe.whitelist()
def get_user_ui_prefs() -> dict[str, Any]:
    user = frappe.session.user
    row = frappe.db.get_value(
        "User",
        user,
        ["fwp_simple_mode", "fwp_menu_level"],
        as_dict=True,
    ) or {}
    simple_mode = bool(int(row.get("fwp_simple_mode") or 0))
    return {
        "user": user,
        "simple_mode": simple_mode,
        "menu_level": _normalize_level(row.get("fwp_menu_level") or "Advance"),
        "sidebar_groups": SIDEBAR_GROUPS,
        "modules": MODULES_CATALOG,
        "progressive_forms": FORM_PROGRESSIVE_FIELDS,
        "more_fields_options": MORE_FIELDS_OPTIONS,
        "form_field_prefs": _read_form_field_prefs(user),
        "form_tab_states": _read_form_tab_states(user),
    }


def _form_prefs_key(user: str) -> str:
    return f"fwp_more_fields::{user}"


def _form_tab_state_key(user: str) -> str:
    return f"fwp_form_tab_state::{user}"


def _read_form_tab_states(user: str) -> dict[str, dict[str, list[str]]]:
    raw = frappe.db.get_default(_form_tab_state_key(user))
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


_TAB_STATE_LIST_KEYS = (
    "hidden_sections",
    "shown_sections",
    "hidden_fields",
    "shown_fields",
    "expanded_sections",
    "collapsed_sections",
)


def _clean_state_list(val: Any) -> list[str]:
    if not isinstance(val, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in val[:200]:
        if isinstance(item, str):
            s = item.strip()[:120]
            if s and s not in seen:
                seen.add(s)
                out.append(s)
    return out


@frappe.whitelist()
def save_form_tab_state(doctype: str, tab_key: str = "__main__", state_json: str = "{}") -> dict[str, Any]:
    """Save per-user, per-form, per-tab field/section visibility & open/collapse states."""
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Please sign in to save form preferences.")
    dt = (doctype or "").strip()[:140]
    tk = (tab_key or "__main__").strip()[:120] or "__main__"
    if not dt:
        frappe.throw("DocType is required.")
    try:
        parsed = json.loads(state_json) if isinstance(state_json, str) else state_json
        raw_state = parsed if isinstance(parsed, dict) else {}
    except Exception:
        raw_state = {}
    cleaned = {k: _clean_state_list(raw_state.get(k)) for k in _TAB_STATE_LIST_KEYS}
    states = _read_form_tab_states(user)
    composite = f"{dt}::{tk}"
    if any(cleaned.values()):
        states[composite] = cleaned
    else:
        states.pop(composite, None)
    frappe.db.set_default(_form_tab_state_key(user), json.dumps(states))
    frappe.db.commit()
    return {"ok": True, "key": composite, "state": cleaned}


@frappe.whitelist()
def reset_form_tab_state(doctype: str, tab_key: str = "__main__") -> dict[str, Any]:
    """Reset one user's saved layout state for a given form and tab back to clean default."""
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Please sign in to reset form preferences.")
    dt = (doctype or "").strip()[:140]
    tk = (tab_key or "__main__").strip()[:120] or "__main__"
    states = _read_form_tab_states(user)
    composite = f"{dt}::{tk}"
    states.pop(composite, None)
    frappe.db.set_default(_form_tab_state_key(user), json.dumps(states))
    frappe.db.commit()
    return {"ok": True, "key": composite}


def _read_form_field_prefs(user: str) -> dict[str, list[str]]:
    raw = frappe.db.get_default(_form_prefs_key(user))
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


@frappe.whitelist()
def save_form_field_prefs(doctype: str, enabled_ids_json: str = "[]") -> dict[str, Any]:
    """Save per-user enabled More Fields checkboxes for a given DocType (empty = clean default)."""
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Please sign in to save form preferences.")
    try:
        parsed = json.loads(enabled_ids_json) if isinstance(enabled_ids_json, str) else enabled_ids_json
        ids = parsed if isinstance(parsed, list) else []
    except Exception:
        ids = []
    valid = {o["id"] for o in MORE_FIELDS_OPTIONS}
    cleaned = [i for i in ids if isinstance(i, str) and i in valid]
    prefs = _read_form_field_prefs(user)
    if cleaned:
        prefs[doctype] = cleaned
    else:
        prefs.pop(doctype, None)
    frappe.db.set_default(_form_prefs_key(user), json.dumps(prefs))
    frappe.db.commit()
    return {"ok": True, "doctype": doctype, "enabled_ids": cleaned}


@frappe.whitelist()
def save_user_ui_prefs(simple_mode: int | str = 0, menu_level: str = "Advance") -> dict[str, Any]:
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Please sign in to change UI settings.")
    enabled = 1 if str(simple_mode).lower() in ("1", "true", "yes", "on") else 0
    lvl = _normalize_level(menu_level).title()
    frappe.db.set_value(
        "User",
        user,
        {"fwp_simple_mode": enabled, "fwp_menu_level": lvl},
        update_modified=False,
    )
    frappe.clear_cache(user=user)
    return {"ok": True, "simple_mode": bool(enabled), "menu_level": lvl.lower()}


def _safe_perm_count(dt: str) -> int:
    try:
        res = frappe.get_list(dt, fields=["count(name) as c"], limit_page_length=1)
        return int(res[0].get("c") or 0) if res else 0
    except Exception:
        return 0


@frappe.whitelist()
def get_module_counts(module_id: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    mod = next((m for m in MODULES_CATALOG if m["id"] == module_id), None)
    if not mod:
        return counts
    for tab in mod.get("sub_tabs", []):
        for lnk in tab.get("links", []):
            dt = lnk.get("doctype")
            if dt and dt not in counts and frappe.db.exists("DocType", dt) and frappe.has_permission(dt, "read"):
                if frappe.db.get_value("DocType", dt, "issingle"):
                    counts[dt] = -1
                    continue
                counts[dt] = _safe_perm_count(dt)
    return counts


@frappe.whitelist()
def get_module_masters(module_id: str) -> list[dict[str, Any]]:
    """Return permitted masters for a specific module (rendered in-module AND still visible in All Masters)."""
    dts = MODULE_MASTERS_MAP.get(module_id) or []
    by_dt = {m["doctype"]: m for m in MASTERS_CATALOG}
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for dt in dts:
        if dt in seen or not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
            continue
        seen.add(dt)
        meta = by_dt.get(dt) or {}
        is_single = bool(frappe.db.get_value("DocType", dt, "issingle"))
        cnt = -1 if is_single else _safe_perm_count(dt)
        out.append({
            "doctype": dt,
            "label": meta.get("label") or dt,
            "level": meta.get("level") or "basic",
            "count": cnt,
            "single": is_single,
            "priority": ESSENTIAL_MASTER_PRIORITY.get(dt, 99),
        })
    out.sort(key=lambda x: (x["priority"], LEVEL_RANK.get(x["level"], 9), x["label"].lower()))
    return out


@frappe.whitelist()
def get_module_reports(module_id: str) -> list[dict[str, Any]]:
    """Return live permitted reports belonging to a specific module (rendered directly inside the module!)."""
    mod_names = MODULE_REPORTS_MAP.get(module_id) or []
    if not mod_names:
        return []
    rows = frappe.get_list(
        "Report",
        filters={"module": ["in", mod_names], "disabled": 0},
        fields=["name", "module", "report_type", "ref_doctype"],
        limit_page_length=300,
    )
    out: list[dict[str, Any]] = []
    for r in rows:
        ref_dt = r.get("ref_doctype")
        if ref_dt and frappe.db.exists("DocType", ref_dt) and not frappe.has_permission(ref_dt, "report"):
            continue
        info = classify_report(r["name"], r.get("module") or "")
        out.append({
            "name": r["name"],
            "module": r.get("module") or "",
            "sub_menu": info.get("sub_menu") or "General",
            "level": info.get("level") or "regular",
            "priority": int(info.get("priority") or 99),
            "report_type": r.get("report_type") or "",
            "ref_doctype": r.get("ref_doctype") or "",
        })
    out.sort(key=lambda x: (LEVEL_RANK.get(x["level"], 9), x["priority"], x["name"].lower()))
    return out


# Common everyday business search aliases so users always find the right screen!
_SEARCH_ALIASES: dict[str, tuple[str, ...]] = {
    "number": ("naming", "series", "sequence", "numbering", "prefix"),
    "numbering": ("naming", "series", "sequence", "number", "prefix"),
    "series": ("naming", "numbering", "number", "sequence"),
    "bill": ("invoice",),
    "bills": ("invoice",),
    "voucher": ("entry", "invoice", "payment"),
    "party": ("customer", "supplier"),
    "jv": ("journal", "journal entry"),
    "po": ("purchase order",),
    "so": ("sales order",),
    "dn": ("delivery note",),
    "grn": ("purchase receipt",),
    "pr": ("purchase receipt",),
    "eway": ("e-waybill", "e-way", "ewaybill"),
    "einvoice": ("e-invoice", "einvoice"),
    "gst": ("gst", "gstr", "tax"),
    "salary": ("payroll", "salary"),
    "staff": ("employee",),
    "coa": ("account", "chart of accounts"),
    "ledger": ("account", "general ledger"),
}


def _search_match_score(query: str, primary: str, extra: str = "") -> int | None:
    """Smart anywhere/multi-word/alias match returning sort score (lower = better) or None."""
    q = " ".join((query or "").lower().replace("-", " ").split())
    if not q:
        return 3
    p = (primary or "").lower()
    p_norm = p.replace("-", " ")
    hay = f"{p_norm} {(extra or '').lower().replace('-', ' ')}"
    hay_compact = hay.replace(" ", "")
    q_compact = q.replace(" ", "")

    if p_norm == q or p == q:
        return 0
    if p_norm.startswith(q) or p.startswith(q):
        return 1
    if any(w.startswith(q) for w in p_norm.split()):
        return 2
    if q in p_norm or q_compact in hay_compact:
        return 3
    if q in hay:
        return 4

    tokens = q.split()
    if all(t in hay for t in tokens):
        return 5

    # Match with everyday synonym/alias expansion per token (e.g. "document number" -> "Document Naming Settings")
    all_ok = True
    for t in tokens:
        if t in hay:
            continue
        syns = _SEARCH_ALIASES.get(t, ())
        # Also handle partial prefix of alias keys (e.g. "num" -> "number" -> "naming")
        if not syns:
            extra_syns: list[str] = []
            for k, vs in _SEARCH_ALIASES.items():
                if t in k or k in t:
                    extra_syns.extend(vs)
            syns = tuple(extra_syns)
        if not any(s in hay for s in syns):
            all_ok = False
            break
    if all_ok:
        return 6
    return None


@frappe.whitelist()
def find_any_option(query: str = "") -> list[dict[str, Any]]:
    """Instant searchable path finder: matches start, middle, end, multi-word & business aliases."""
    q = (query or "").strip().lower()
    group_labels = {g["id"]: g["label"] for g in SIDEBAR_GROUPS}
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def _add(name: str, kind: str, path: str, route: str, shortcut: str = "", level: str = "basic", extra: str = "") -> bool:
        key = (name.lower(), path.lower())
        if key in seen:
            return False
        score = _search_match_score(q, name, f"{kind} {path} {extra} {shortcut}")
        if score is None:
            return False
        seen.add(key)
        results.append({
            "name": name,
            "kind": kind,
            "path": path,
            "route": route,
            "shortcut": shortcut,
            "level": level,
            "_score": score,
        })
        return True

    # 1. All module & sub-tab links (419 verified DocTypes + settings/tools)
    for mod in MODULES_CATALOG:
        g_lbl = group_labels.get(mod.get("group") or "basic", "Basic")
        m_lbl = mod.get("label") or mod.get("id")
        for tab in mod.get("sub_tabs", []):
            t_lbl = tab.get("label") or ""
            for lnk in tab.get("links", []):
                dt = lnk.get("doctype")
                lbl = lnk.get("label") or dt or ""
                if not lbl:
                    continue
                if dt:
                    slug = frappe.scrub(dt).replace("_", "-")
                    is_single = bool(lnk.get("single"))
                    rt = f"/app/{slug}/{dt}" if is_single else f"/app/{slug}"
                else:
                    rt = lnk.get("route") or mod.get("route") or "/app/fwp-home"
                _add(
                    name=lbl,
                    kind="Setting / Tool" if lnk.get("single") else "DocType / Form",
                    path=f"{g_lbl} → {m_lbl} → {t_lbl}",
                    route=rt,
                    shortcut=lnk.get("shortcut") or "",
                    level=lnk.get("level") or "basic",
                    extra=dt or "",
                )

    # 2. All Masters catalog (strictly existing + read-permitted!)
    existing_dts = set(frappe.get_all("DocType", pluck="name", limit_page_length=2500))
    for m in MASTERS_CATALOG:
        dt = m["doctype"]
        if dt not in existing_dts or not frappe.has_permission(dt, "read"):
            continue
        slug = frappe.scrub(dt).replace("_", "-")
        _add(
            name=m.get("label") or dt,
            kind="Master",
            path=f"Basic → All Masters → {m.get('tab_label') or m.get('module') or ''}",
            route=f"/app/{slug}",
            level=m.get("level") or "basic",
            extra=f"{dt} {m.get('note') or ''}",
        )

    # 3. Permitted Reports (fetch all enabled & match with smart anywhere/alias scorer!)
    rep_rows = frappe.get_list(
        "Report",
        filters={"disabled": 0},
        fields=["name", "module", "ref_doctype"],
        limit_page_length=1000,
    )
    for r in rep_rows:
        ref_dt = r.get("ref_doctype")
        if ref_dt and ref_dt in existing_dts and not frappe.has_permission(ref_dt, "report"):
            continue
        info = classify_report(r["name"], r.get("module") or "")
        added = _add(
            name=r["name"],
            kind="Report",
            path=f"Basic → All Reports → {info['category']} → {info['sub_menu']}",
            route=f"/app/query-report/{quote(r['name'], safe='')}",
            level=info.get("level") or "regular",
            extra=f"{r.get('module') or ''} {ref_dt or ''}",
        )
        if added:
            results[-1]["route_parts"] = ["query-report", r["name"]]

    results.sort(key=lambda x: (x["_score"], LEVEL_RANK.get(x["level"], 9), x["name"].lower()))
    for r in results:
        r.pop("_score", None)
    return results[:45]


@frappe.whitelist()
def get_home_summary() -> dict[str, Any]:
    cur_date = today()

    def _safe_sum(doctype: str, field: str, filters: dict) -> float:
        if not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
            return 0.0
        res = frappe.get_list(doctype, filters=filters, fields=[f"sum({field}) as total"], limit_page_length=1)
        return flt(res[0].get("total")) if res else 0.0

    def _safe_count(doctype: str, filters: dict) -> int:
        if not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
            return 0
        res = frappe.get_list(doctype, filters=filters, fields=["count(name) as total"], limit_page_length=1)
        return int(res[0].get("total") or 0) if res else 0

    return {
        "today_sales": _safe_sum("Sales Invoice", "base_grand_total", {"docstatus": 1, "posting_date": cur_date, "is_return": 0}),
        "receivable": _safe_sum("Sales Invoice", "outstanding_amount", {"docstatus": 1, "outstanding_amount": [">", 0]}),
        "payable": _safe_sum("Purchase Invoice", "outstanding_amount", {"docstatus": 1, "outstanding_amount": [">", 0]}),
        "pending_so": _safe_count("Sales Order", {"docstatus": 1, "status": ["not in", ["Completed", "Closed", "Cancelled"]]}),
        "pending_po": _safe_count("Purchase Order", {"docstatus": 1, "status": ["not in", ["Completed", "Closed", "Cancelled"]]}),
        "draft_bills": _safe_count("Sales Invoice", {"docstatus": 0}) + _safe_count("Purchase Invoice", {"docstatus": 0}),
        "date": cur_date,
        "currency": frappe.defaults.get_global_default("currency") or "INR",
    }


def _docstatus_label(docstatus: int | None, raw_status: str | None) -> str:
    if raw_status and str(raw_status).strip():
        return str(raw_status).strip()
    if docstatus == 0:
        return "Draft"
    if docstatus == 1:
        return "Submitted"
    if docstatus == 2:
        return "Cancelled"
    return "Open"


@frappe.whitelist()
def get_day_book(
    from_date: str | None = None,
    to_date: str | None = None,
    modules: str | None = None,
    statuses: str | None = None,
    search: str | None = None,
    sort_by: str = "date",
    sort_dir: str = "desc",
    limit: int = 300,
) -> dict[str, Any]:
    def _parse_filter_list(raw: str | None) -> list[str]:
        if not raw:
            return []
        if raw.startswith("["):
            try:
                arr = json.loads(raw)
                return [str(x).strip() for x in arr if str(x).strip()] if isinstance(arr, list) else []
            except Exception:
                return []
        return [m.strip() for m in raw.split(",") if m.strip()]

    module_filter = set(_parse_filter_list(modules))
    status_filter = {s.lower() for s in _parse_filter_list(statuses)}
    q = (search or "").strip().lower()
    try:
        cap = max(50, min(int(limit or 300), 1000))
    except (TypeError, ValueError):
        cap = 300
    per_dt_limit = max(20, min(cap // 4, 150))

    def _valid_col(meta_obj: Any, col: str | None) -> str | None:
        if not col:
            return None
        if col in ("name", "docstatus", "creation", "modified"):
            return col
        df = meta_obj.get_field(col)
        if not df or getattr(df, "is_virtual", 0):
            return None
        return col

    rows: list[dict[str, Any]] = []
    available_modules: set[str] = set()
    available_statuses: set[str] = set()

    # Fetch existing DocType set once instead of 100+ round-trips
    existing_dts = set(frappe.get_all("DocType", pluck="name", limit_page_length=2500))
    for spec in DAY_BOOK_DOCTYPES:
        dt = spec["doctype"]
        if dt not in existing_dts or not frappe.has_permission(dt, "read"):
            continue
        available_modules.add(spec["module"])
        if module_filter and spec["module"] not in module_filter:
            continue

        meta = frappe.get_meta(dt)
        date_f = _valid_col(meta, spec["date_field"]) or "creation"
        party_f = _valid_col(meta, spec["party_field"])
        amt_f = _valid_col(meta, spec["amount_field"])
        st_f = _valid_col(meta, spec["status_field"])

        fields = ["name", "docstatus", date_f]
        if party_f:
            fields.append(party_f)
        if amt_f:
            fields.append(amt_f)
        if st_f:
            fields.append(st_f)

        filters: list[Any] = []
        if from_date:
            filters.append([dt, date_f, ">=", from_date])
        if to_date:
            filters.append([dt, date_f, "<=", to_date])

        try:
            docs = frappe.get_list(
                dt,
                filters=filters,
                fields=list(dict.fromkeys(fields)),
                order_by=f"`{date_f}` desc, modified desc",
                limit_page_length=per_dt_limit,
            )
        except Exception:
            continue

        for d in docs:
            st = _docstatus_label(d.get("docstatus"), d.get(st_f) if st_f else None)
            available_statuses.add(st)
            if status_filter and st.lower() not in status_filter:
                continue
            party_val = str(d.get(party_f) or "") if party_f else ""
            raw_date = d.get(date_f)
            date_str = str(getdate(raw_date)) if raw_date else ""
            amt_val = flt(d.get(amt_f)) if amt_f else 0.0
            row = {
                "date": date_str,
                "module": spec["module"],
                "voucher_type": spec["voucher_label"],
                "doctype": dt,
                "name": d["name"],
                "party": party_val,
                "amount": amt_val,
                "status": st,
                "docstatus": int(d.get("docstatus") or 0),
                "route": f"/app/{frappe.scrub(dt).replace('_', '-')}/{quote(str(d['name']), safe='')}",
            }
            if q:
                blob = f"{row['name']} {row['voucher_type']} {row['module']} {row['party']} {row['status']} {row['date']}"
                if _search_match_score(q, row["name"], blob) is None:
                    continue
            rows.append(row)

    key_map = {
        "date": lambda r: (r["date"], r["name"]),
        "amount": lambda r: (r["amount"], r["date"]),
        "module": lambda r: (r["module"].lower(), r["date"]),
        "status": lambda r: (r["status"].lower(), r["date"]),
        "party": lambda r: (r["party"].lower(), r["date"]),
        "name": lambda r: r["name"].lower(),
    }
    rows.sort(key=key_map.get(sort_by, key_map["date"]), reverse=(sort_dir.lower() != "asc"))
    rows = rows[:cap]
    total_amount = sum(r["amount"] for r in rows if r["docstatus"] != 2)
    return {
        "rows": rows,
        "count": len(rows),
        "total_amount": total_amount,
        "modules": sorted(available_modules),
        "statuses": sorted(available_statuses),
        "currency": frappe.defaults.get_global_default("currency") or "INR",
    }


@frappe.whitelist()
def get_all_masters_catalog(level: str = "advance", search: str | None = None) -> dict[str, Any]:
    lvl = _normalize_level(level)
    q = (search or "").strip().lower()
    tabs: list[dict[str, Any]] = []
    tab_seen: dict[str, dict[str, Any]] = {}
    modules_seen: set[str] = set()
    items: list[dict[str, Any]] = []

    for m in MASTERS_CATALOG:
        if not is_visible_at_level(m["level"], lvl):
            continue
        dt = m["doctype"]
        if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
            continue
        mod_name = m.get("module") or m["tab_label"]
        if q and _search_match_score(q, m["label"], f"{dt} {m['note']} {m['tab_label']} {mod_name}") is None:
            continue
        if m["tab"] not in tab_seen:
            tab_obj = {"id": m["tab"], "label": m["tab_label"], "count": 0}
            tab_seen[m["tab"]] = tab_obj
            tabs.append(tab_obj)
        tab_seen[m["tab"]]["count"] += 1
        modules_seen.add(mod_name)
        cnt = _safe_perm_count(dt)
        items.append(
            {
                **m,
                "module": mod_name,
                "priority": ESSENTIAL_MASTER_PRIORITY.get(dt, 999),
                "record_count": cnt,
                "route": f"/app/{frappe.scrub(dt).replace('_', '-')}",
                "new_route": f"/app/{frappe.scrub(dt).replace('_', '-')}/new",
            }
        )

    items.sort(key=lambda x: (x["priority"], LEVEL_RANK.get(x["level"], 3), x["label"]))

    return {
        "tabs": tabs,
        "modules": sorted(modules_seen),
        "items": items,
        "level": lvl,
        "coa_presets": list(COA_PRESETS.keys()),
        "landed_cost_templates": LANDED_COST_TEMPLATES,
    }


@frappe.whitelist()
def get_reports_catalog(category: str | None = None, level: str = "advance", search: str | None = None) -> dict[str, Any]:
    lvl = _normalize_level(level)
    q = (search or "").strip().lower()
    reports = frappe.get_list(
        "Report",
        filters={"disabled": 0},
        fields=["name", "ref_doctype", "module", "report_type"],
        limit_page_length=1000,
    )
    items: list[dict[str, Any]] = []
    cat_counts: dict[str, int] = {}

    for r in reports:
        ref_dt = r.get("ref_doctype")
        if ref_dt and frappe.db.exists("DocType", ref_dt) and not frappe.has_permission(ref_dt, "report"):
            continue
        meta = classify_report(r["name"], r.get("module") or "")
        if not is_visible_at_level(meta["level"], lvl):
            continue
        if q and _search_match_score(q, r["name"], f"{r.get('module') or ''} {meta['category']} {meta['sub_menu']} {ref_dt or ''}") is None:
            continue
        cat_counts[meta["category"]] = cat_counts.get(meta["category"], 0) + 1
        if category and category != "All" and meta["category"] != category:
            continue
        items.append(
            {
                "name": r["name"],
                "module": r.get("module") or "Other",
                "ref_doctype": ref_dt or "",
                "report_type": r.get("report_type") or "",
                "category": meta["category"],
                "sub_menu": meta["sub_menu"],
                "level": meta["level"],
                "priority": meta["priority"],
                "route": f"/app/query-report/{quote(r['name'], safe='')}",
            }
        )

    items.sort(key=lambda x: (LEVEL_RANK.get(x["level"], 3), x["priority"], x["name"]))
    categories = [{"id": c["id"], "label": c["label"], "count": cat_counts.get(c["id"], 0)} for c in REPORT_CATEGORIES if cat_counts.get(c["id"], 0) > 0]
    return {"categories": categories, "items": items, "total": len(items), "level": lvl}


# ---------------------------------------------------------------------------
# Saved Custom Report Views + ★ Favorite Default per User (Zero Schema Migration!)
# Stored safely per-user via frappe.db DefaultValue (`__fwp_rep_views__:<user>`).
# ---------------------------------------------------------------------------
def _rep_store_key(user: str) -> str:
    return f"fwp_saved_reports::{user}"


def _read_user_report_store(user: str) -> dict[str, list[dict[str, Any]]]:
    raw = frappe.db.get_default(_rep_store_key(user))
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_user_report_store(user: str, store: dict[str, list[dict[str, Any]]]) -> None:
    frappe.db.set_default(_rep_store_key(user), json.dumps(store))
    frappe.db.commit()


@frappe.whitelist()
def get_saved_report_views(report_name: str) -> list[dict[str, Any]]:
    user = frappe.session.user
    if user == "Guest":
        return []
    return _read_user_report_store(user).get(report_name, [])


@frappe.whitelist()
def save_report_view(
    report_name: str,
    view_name: str,
    filters_json: str = "{}",
    is_favorite: int | str = 0,
) -> dict[str, Any]:
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Please sign in to save report views.")
    name = (view_name or "").strip()
    if not name:
        frappe.throw("Please enter a name for this saved report view.")
    try:
        parsed = json.loads(filters_json) if isinstance(filters_json, str) else filters_json
        filters = parsed if isinstance(parsed, dict) else {}
    except Exception:
        filters = {}
    fav = str(is_favorite).lower() in ("1", "true", "yes", "on")

    store = _read_user_report_store(user)
    views = store.get(report_name, [])
    if fav:
        for v in views:
            v["is_favorite"] = False
    existing = next((v for v in views if v["name"].lower() == name.lower()), None)
    if existing:
        existing["name"] = name
        existing["filters"] = filters
        existing["is_favorite"] = fav
    else:
        views.append({"name": name, "filters": filters, "is_favorite": fav})
    store[report_name] = views
    _write_user_report_store(user, store)
    return {"ok": True, "views": views}


@frappe.whitelist()
def set_favorite_report_view(report_name: str, view_name: str, is_favorite: int | str = 1) -> dict[str, Any]:
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Please sign in first.")
    fav = str(is_favorite).lower() in ("1", "true", "yes", "on")
    store = _read_user_report_store(user)
    views = store.get(report_name, [])
    for v in views:
        if v["name"] == view_name:
            v["is_favorite"] = fav
        elif fav:
            v["is_favorite"] = False
    store[report_name] = views
    _write_user_report_store(user, store)
    return {"ok": True, "views": views}


@frappe.whitelist()
def delete_report_view(report_name: str, view_name: str) -> dict[str, Any]:
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Please sign in first.")
    store = _read_user_report_store(user)
    views = [v for v in store.get(report_name, []) if v["name"] != view_name]
    if views:
        store[report_name] = views
    else:
        store.pop(report_name, None)
    _write_user_report_store(user, store)
    return {"ok": True, "views": views}


@frappe.whitelist()
def get_all_favorite_reports() -> list[dict[str, Any]]:
    user = frappe.session.user
    if user == "Guest":
        return []
    store = _read_user_report_store(user)
    out: list[dict[str, Any]] = []
    for rep_name, views in store.items():
        for v in views:
            if v.get("is_favorite"):
                out.append({"report_name": rep_name, "view_name": v["name"], "filters": v.get("filters") or {}})
    return sorted(out, key=lambda x: x["report_name"])


@frappe.whitelist()
def get_feature_guide_summary() -> dict[str, Any]:
    """Plain-language expandable summary of included modules, masters & starter lists.

    Strictly non-technical, zero internal system details, ready for Excel/CSV & Print PDF.
    """
    from fwp_simple_ui.catalog import MASTERS_CATALOG as _MC

    groups = [
        {
            "title": "Included Business Modules",
            "items": [
                {"name": "Core Accounting & Billing", "details": ["Sales Invoices & Credit Notes", "Purchase Bills & Debit Notes", "Quotations & Sales Orders", "Purchase Requisitions, RFQ & Orders", "Delivery Notes & GRN", "Receipts, Payments & Journal Entries", "Bank Reconciliation", "Balance Sheet, Profit & Loss & Trial Balance"]},
                {"name": "Indian GST & Tax", "details": ["GST Sales & Purchase Registers", "GSTR-1 & GSTR-3B Details", "HSN / SAC Summary", "e-Invoice & e-Way Bill", "TDS & TCS Summaries"]},
                {"name": "Staff Expenses & Payroll", "details": ["Employee Records", "Attendance & Leave", "Staff Expense Claims & Advances", "Salary Slips & Payroll"]},
                {"name": "Export & Import", "details": ["Pre Shipment & Post Shipment", "Export Documents", "BRC Management & LUT Details", "Forward Booking & Contract Terms", "Advance Authorisation License", "Rodtep & Duty Drawback Claims"]},
                {"name": "Landed Cost & Stock", "details": ["Landed Cost Vouchers (Freight, Duty, CHA)", "Stock Entries & Transfers", "Stock Reconciliation", "Stock Balance & Ledger"]},
                {"name": "Simple Business Mode Tools", "details": ["Day Book (all modules & statuses)", "All Masters (with module grouping & sorting)", "All Reports Hub (with Saved Views & Favorites)", "Extra Search-Only Tools tab", "Back Button & Hide Sidebar controls"]},
            ],
        },
        {
            "title": "Optional Starter Reference Lists (Not Auto-Loaded)",
            "items": [
                {"name": f"Common Units / UOM ({len(COMMON_INDIAN_UOMS)})", "details": COMMON_INDIAN_UOMS},
                {"name": f"Payment Modes ({len(INDIAN_PAYMENT_MODES)})", "details": [p["mode_of_payment"] for p in INDIAN_PAYMENT_MODES]},
                {"name": f"Payment Terms ({len(INDIAN_PAYMENT_TERMS)})", "details": [p["template_name"] for p in INDIAN_PAYMENT_TERMS]},
                {"name": f"GST Tax Slabs ({len(GST_SLAB_RATES)})", "details": [f"{r}% GST" for r in GST_SLAB_RATES]},
                {"name": f"Expense Claim Types ({len(EXPENSE_CLAIM_TYPES)})", "details": [e["name"] for e in EXPENSE_CLAIM_TYPES]},
                {"name": f"Landed Cost Templates ({len(LANDED_COST_TEMPLATES)})", "details": [f"{t['name']}: {', '.join(t['charges'])}" for t in LANDED_COST_TEMPLATES]},
            ],
        },
        {
            "title": f"Ready Account / COA Presets ({len(COA_PRESETS)})",
            "items": [
                {"name": f"{v['label']} ({len(v['accounts'])} accounts)", "details": [f"{a['account_name']} ({a['parent_hint']})" for a in v["accounts"]]}
                for v in COA_PRESETS.values()
            ],
        },
        {
            "title": f"Organized Masters List ({len(_MC)})",
            "items": [
                {
                    "name": f"{mod_name} ({len(rows)})",
                    "details": [r["label"] for r in rows],
                }
                for mod_name, rows in sorted(
                    {
                        k: [m for m in _MC if (m.get("module") or m["tab_label"]) == k]
                        for k in {(m.get("module") or m["tab_label"]) for m in _MC}
                    }.items()
                )
            ],
        },
        {
            "title": "Quick Shortcuts & Navigation",
            "items": [
                {"name": "Keyboard Shortcuts", "details": ["F4: Journal / Contra", "F5: Payment", "F6: Receipt", "F8: Sales Invoice", "F9: Purchase Bill"]},
                {"name": "Simple Controls", "details": ["Click group arrow to expand/collapse", "Click Hide button for full-screen width", "Use Back button to return quickly", "Click + More or + Advanced inside forms for extra fields", "Save & star any report view to auto-open your preferred filters"]},
            ],
        },
    ]
    return {"title": "Included Modules, Masters & Starter Guide", "generated_on": today(), "groups": groups}


@frappe.whitelist()
def apply_india_starter_preset(company: str, preset: str = "trading") -> dict[str, Any]:
    if not frappe.has_permission("Account", "create"):
        frappe.throw("Permission required to add Chart of Accounts ledgers.")
    key = (preset or "trading").strip().lower()
    if key not in COA_PRESETS:
        frappe.throw(f"Unknown COA preset: {preset}")
    if not frappe.db.exists("Company", company):
        frappe.throw(f"Company not found: {company}")

    abbr = frappe.db.get_value("Company", company, "abbr") or ""
    created: list[str] = []
    skipped: list[str] = []

    for acc in COA_PRESETS[key]["accounts"]:
        target_name = f"{acc['account_name']} - {abbr}" if abbr else acc["account_name"]
        if frappe.db.exists("Account", target_name):
            skipped.append(target_name)
            continue
        parent = frappe.db.get_value(
            "Account",
            {"company": company, "is_group": 1, "account_name": acc["parent_hint"]},
            "name",
        ) or frappe.db.get_value(
            "Account",
            {"company": company, "is_group": 1, "root_type": acc["root_type"], "parent_account": ["is", "set"]},
            "name",
        )
        if not parent:
            skipped.append(target_name)
            continue
        frappe.get_doc(
            {
                "doctype": "Account",
                "account_name": acc["account_name"],
                "parent_account": parent,
                "company": company,
                "root_type": acc["root_type"],
                "is_group": 0,
            }
        ).insert()
        created.append(target_name)

    return {"ok": True, "preset": key, "created": created, "skipped": skipped}


@frappe.whitelist()
def get_company_print_header(company: str = "") -> dict[str, Any]:
    """Return active company header details for clean Print/Export sheets."""
    comp = (company or "").strip() or frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company") or ""
    if not comp or not frappe.db.exists("Company", comp):
        return {"company": comp or "ERPNext", "gstin": "", "currency": "INR", "date": today()}
    row = frappe.db.get_value("Company", comp, ["name", "default_currency", "tax_id"], as_dict=True) or {}
    gstin = ""
    if frappe.get_meta("Company").has_field("gstin"):
        gstin = frappe.db.get_value("Company", comp, "gstin") or ""
    return {
        "company": row.get("name") or comp,
        "gstin": gstin or (row.get("tax_id") or ""),
        "currency": row.get("default_currency") or "INR",
        "date": today(),
    }


@frappe.whitelist()
def send_page_email(
    recipients: str,
    subject: str,
    message: str = "",
    csv_filename: str = "",
    csv_content: str = "",
    table_html: str = "",
) -> dict[str, Any]:
    """Send any page/list/report/form export safely via ERPNext's configured Email Account."""
    if frappe.session.user == "Guest":
        frappe.throw("Please log in to send emails.", frappe.PermissionError)
    raw_list = [x.strip() for x in (recipients or "").replace(";", ",").split(",") if x.strip()]
    valid_emails = [e for e in raw_list if "@" in e and "." in e.split("@")[-1] and " " not in e][:10]
    if not valid_emails:
        frappe.throw("Please enter at least one valid email address.")
    subj = (subject or "ERPNext Export").strip()[:160]
    has_outgoing = frappe.db.exists("Email Account", {"enable_outgoing": 1})
    if not has_outgoing:
        return {
            "ok": False,
            "message": "No outgoing Email Account is set up yet. Please configure one in Setup & Admin -> Email Account (or click Export to download the file and share it manually).",
        }

    esc_msg = frappe.utils.escape_html((message or "").strip()).replace("\n", "<br/>")
    html = f"<div style='font-family:Arial,sans-serif;color:#0f2942;font-size:13px;'>"
    if esc_msg:
        html += f"<p>{esc_msg}</p>"
    if table_html and len(table_html) < 200_000:
        # Strip any script tags defensively before embedding summary HTML
        safe_tbl = table_html.replace("<script", "&lt;script").replace("</script", "&lt;/script")
        html += safe_tbl
    html += "</div>"

    attachments = []
    if csv_content:
        fname = (csv_filename or "export.csv").strip()
        if not fname.lower().endswith(".csv"):
            fname += ".csv"
        fname = "".join(ch for ch in fname if ch.isalnum() or ch in ("-", "_", ".", " "))[:80] or "export.csv"
        attachments.append({"fname": fname, "fcontent": ("\ufeff" + csv_content).encode("utf-8")})

    try:
        frappe.sendmail(
            recipients=valid_emails,
            subject=subj,
            message=html,
            attachments=attachments,
            now=False,
        )
        return {"ok": True, "message": f"Email queued for {', '.join(valid_emails)}."}
    except Exception as exc:
        return {"ok": False, "message": f"Could not send email right now: {str(exc)[:180]}"}


def _extract_period_amount(row: dict[str, Any], preferred_key: str | None) -> float:
    if preferred_key and preferred_key in row:
        return flt(row.get(preferred_key))
    for k in ("total", "balance", "closing_balance"):
        if k in row and row.get(k) is not None:
            return flt(row.get(k))
    skip = {"account", "parent_account", "account_name", "indent", "is_group", "currency", "from_date", "to_date", "has_value", "warn_if_negative", "opening_balance"}
    for k, v in row.items():
        if k not in skip and isinstance(v, (int, float)):
            return flt(v)
    return 0.0


@frappe.whitelist()
def get_t_format_statement(
    report_name: str,
    company: str = "",
    from_date: str = "",
    to_date: str = "",
    fiscal_year: str = "",
) -> dict[str, Any]:
    """Build classic side-by-side T-Format Balance Sheet or Profit & Loss from native ERPNext reports."""
    if not (frappe.has_permission("GL Entry", "read") or frappe.has_permission("Account", "read")):
        frappe.throw("You do not have permission to view financial statements.", frappe.PermissionError)
    rname = (report_name or "").strip()
    if rname not in ("Balance Sheet", "Profit and Loss Statement"):
        frappe.throw("T-Format view is available for Balance Sheet and Profit and Loss Statement.")
    comp = (company or "").strip() or frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company") or ""
    if not comp or not frappe.db.exists("Company", comp):
        frappe.throw("Please select a valid Company.")
    fy = (fiscal_year or "").strip() or frappe.defaults.get_user_default("fiscal_year") or frappe.db.get_value("Fiscal Year", {"disabled": 0}, "name")
    cur = frappe.db.get_value("Company", comp, "default_currency") or "INR"

    filters: dict[str, Any] = {
        "company": comp,
        "periodicity": "Yearly",
    }
    if from_date and to_date:
        filters["filter_based_on"] = "Date Range"
        filters["period_start_date"] = from_date
        filters["period_end_date"] = to_date
    else:
        filters["filter_based_on"] = "Fiscal Year"
        filters["from_fiscal_year"] = fy
        filters["to_fiscal_year"] = fy

    from frappe.desk.query_report import run as run_report
    rep = run_report(rname, filters=filters) or {}
    cols = rep.get("columns") or []
    rows = rep.get("result") or []

    # Identify active numeric period column (last Currency column excluding 'total' if multiple exist)
    cur_cols = [c for c in cols if isinstance(c, dict) and c.get("fieldtype") == "Currency" and c.get("fieldname") not in ("total",)]
    val_key = cur_cols[-1]["fieldname"] if cur_cols else None
    period_label = (cur_cols[-1].get("label") if cur_cols else "") or (f"{from_date} to {to_date}" if from_date and to_date else str(fy))

    def _clean_label(val: Any) -> str:
        return str(val or "").strip().strip("'").strip()

    def _row_meta(r: dict[str, Any], side_default: bool = False) -> dict[str, Any]:
        return {
            "label": _clean_label(r.get("account_name") or r.get("account")),
            "account": str(r.get("account") or "").strip(),
            "indent": int(r.get("indent") or 0),
            "is_group": bool(r.get("is_group") or side_default),
            "amount": round(_extract_period_amount(r, val_key), 2),
        }

    left_rows: list[dict[str, Any]] = []
    right_rows: list[dict[str, Any]] = []

    if rname == "Balance Sheet":
        left_title = "Liabilities & Equity"
        right_title = "Assets"
        section = ""
        asset_total = 0.0
        liab_total = 0.0
        eq_total = 0.0
        prov_pl = 0.0

        for r in rows:
            if not isinstance(r, dict):
                continue
            acc_txt = _clean_label(r.get("account_name") or r.get("account"))
            if not acc_txt:
                continue
            low = acc_txt.lower()
            amt = round(_extract_period_amount(r, val_key), 2)
            # Detect summary lines emitted by ERPNext Balance Sheet (never leak raw 'Total (Credit)' row)
            if "total asset" in low:
                asset_total = amt
                continue
            if "total liability" in low:
                liab_total = amt
                continue
            if "total equity" in low:
                eq_total = amt
                continue
            if low.startswith("total (credit)") or low.startswith("total (debit)") or low == "total":
                continue
            if "provisional profit" in low or "unclosed fiscal" in low:
                prov_pl = amt
                left_rows.append({"label": acc_txt, "account": "", "indent": 0, "is_group": True, "is_net": True, "amount": amt})
                continue
            # Track section by root_type (indent 0) or ERPNext account metadata
            indent = int(r.get("indent") or 0)
            root_type = ""
            if r.get("account"):
                root_type = frappe.db.get_value("Account", r["account"], "root_type") or ""
            if indent == 0:
                if "asset" in low or root_type == "Asset":
                    section = "asset"
                elif "liabilit" in low or root_type == "Liability":
                    section = "liab"
                elif "equity" in low or root_type == "Equity":
                    section = "eq"
            item = _row_meta(r)
            if abs(item["amount"]) < 0.005 and not item["is_group"]:
                continue
            if section == "asset" or root_type == "Asset":
                right_rows.append(item)
            elif section in ("liab", "eq") or root_type in ("Liability", "Equity"):
                left_rows.append(item)

        left_total = round(liab_total + eq_total + prov_pl, 2)
        right_total = round(asset_total, 2)
        if abs(left_total - right_total) > 0.05 and prov_pl == 0.0:
            diff_val = round(right_total - left_total, 2)
            left_rows.append({"label": "Provisional Profit / Loss", "account": "", "indent": 0, "is_group": True, "is_net": True, "amount": diff_val})
            left_total = right_total
    else:
        left_title = "Expenses"
        right_title = "Income"
        section = ""
        inc_total = 0.0
        exp_total = 0.0
        for r in rows:
            if not isinstance(r, dict):
                continue
            acc_txt = _clean_label(r.get("account_name") or r.get("account"))
            if not acc_txt:
                continue
            low = acc_txt.lower()
            amt = round(_extract_period_amount(r, val_key), 2)
            if "total income" in low:
                inc_total = amt
                continue
            if "total expense" in low:
                exp_total = amt
                continue
            if (
                low.startswith("profit for the year")
                or low.startswith("loss for the year")
                or low.startswith("net profit")
                or low.startswith("net loss")
                or low.startswith("total (credit)")
                or low.startswith("total (debit)")
            ):
                continue
            indent = int(r.get("indent") or 0)
            root_type = ""
            if r.get("account"):
                root_type = frappe.db.get_value("Account", r["account"], "root_type") or ""
            if indent == 0:
                if "income" in low or root_type == "Income":
                    section = "income"
                elif "expense" in low or root_type == "Expense":
                    section = "expense"
            item = _row_meta(r)
            if abs(item["amount"]) < 0.005 and not item["is_group"]:
                continue
            if section == "income" or root_type == "Income":
                right_rows.append(item)
            elif section == "expense" or root_type == "Expense":
                left_rows.append(item)

        net = round(inc_total - exp_total, 2)
        if net >= 0:
            left_rows.append({"label": "Net Profit", "account": "", "indent": 0, "is_group": True, "is_net": True, "amount": net})
            left_total = round(exp_total + net, 2)
            right_total = round(inc_total, 2)
        else:
            right_rows.append({"label": "Net Loss", "account": "", "indent": 0, "is_group": True, "is_net": True, "amount": abs(net)})
            left_total = round(exp_total, 2)
            right_total = round(inc_total + abs(net), 2)

    # Resolve concrete period dates for exact General Ledger drill-downs
    drill_from = from_date or ""
    drill_to = to_date or ""
    if (not drill_from or not drill_to) and fy and frappe.db.exists("Fiscal Year", fy):
        fy_dates = frappe.db.get_value("Fiscal Year", fy, ["year_start_date", "year_end_date"], as_dict=True) or {}
        drill_from = drill_from or str(fy_dates.get("year_start_date") or "")
        drill_to = drill_to or str(fy_dates.get("year_end_date") or "")

    return {
        "report_name": rname,
        "company": comp,
        "currency": cur,
        "period_label": period_label,
        "from_date": drill_from,
        "to_date": drill_to,
        "left_title": left_title,
        "right_title": right_title,
        "left_rows": left_rows,
        "right_rows": right_rows,
        "left_total": left_total,
        "right_total": right_total,
        "summary": rep.get("report_summary") or [],
    }
