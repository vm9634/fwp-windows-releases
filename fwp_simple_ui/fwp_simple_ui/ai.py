"""Optional AI Assistant & Settings module for FWP Simple Business Mode.

Key safety guarantees:
- Zero hardcoded API keys; admin-provided keys are encrypted at rest (Windows DPAPI LocalMachine
  or Frappe Password encryption fallback) and NEVER returned to clients.
- Works out of the box in `builtin_offline` mode (zero API key needed, 100% local/private)
  for live permission-checked business queries, monthly summaries, and screen navigation.
- Optional cloud/local LLM providers: Google Gemini, OpenAI, Anthropic (Claude), or Local Ollama.
- Read-only queries strictly follow Frappe user permissions (`frappe.get_list` / `has_permission`).
- Bill/receipt extraction ONLY prepares a **Draft** Purchase Invoice after explicit user click;
  AI NEVER submits, amends, or deletes any voucher.
"""

from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import datetime as _dt
import hashlib
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

import frappe
from frappe.utils import add_days, flt, get_first_day, getdate, today

from fwp_simple_ui.api import find_any_option, get_home_summary

_CFG_KEY = "fwp_ai_assistant_config"
_USAGE_PREFIX = "fwp_ai_usage::"
_DPAPI_PREFIX = "dpapi:"
_CRYPTPROTECT_LOCAL_MACHINE = 0x4
_CRYPTPROTECT_UI_FORBIDDEN = 0x1

SUPPORTED_PROVIDERS: dict[str, dict[str, str]] = {
    "builtin_offline": {
        "label": "Built-in Smart Assistant (Offline, Zero Key)",
        "default_model": "local-business-rules",
        "base_url": "",
    },
    "gemini": {
        "label": "Google Gemini",
        "default_model": "gemini-3.5-flash-lite",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
    },
    "openai": {
        "label": "OpenAI (ChatGPT)",
        "default_model": "gpt-4o-mini",
        "base_url": "https://api.openai.com/v1",
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "default_model": "claude-3-5-haiku-latest",
        "base_url": "https://api.anthropic.com/v1",
    },
    "ollama": {
        "label": "Local / Offline LLM (Ollama / OpenAI-Compatible)",
        "default_model": "llama3.2",
        "base_url": "http://127.0.0.1:11434/v1",
    },
}


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _protect_key(plain: str) -> str:
    if not plain:
        return ""
    if plain.startswith(_DPAPI_PREFIX):
        return plain
    if sys.platform == "win32":
        try:
            raw = plain.encode("utf-8")
            in_b = _DATA_BLOB(len(raw), ctypes.create_string_buffer(raw, len(raw)))
            out_b = _DATA_BLOB()
            if ctypes.windll.crypt32.CryptProtectData(
                ctypes.byref(in_b), "FWP-AI-Key", None, None, None,
                _CRYPTPROTECT_LOCAL_MACHINE | _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(out_b),
            ):
                try:
                    return _DPAPI_PREFIX + base64.b64encode(ctypes.string_at(out_b.pbData, out_b.cbData)).decode("ascii")
                finally:
                    ctypes.windll.kernel32.LocalFree(out_b.pbData)
        except Exception:
            pass
    # Safe non-Windows fallback using Frappe's site-specific cipher
    try:
        from frappe.utils.password import encrypt
        return "frp:" + encrypt(plain)
    except Exception:
        return ""


def _unprotect_key(stored: str) -> str:
    if not stored:
        return ""
    if stored.startswith(_DPAPI_PREFIX):
        if sys.platform != "win32":
            return ""
        try:
            enc = base64.b64decode(stored[len(_DPAPI_PREFIX) :].encode("ascii"))
            in_b = _DATA_BLOB(len(enc), ctypes.create_string_buffer(enc, len(enc)))
            out_b = _DATA_BLOB()
            if ctypes.windll.crypt32.CryptUnprotectData(
                ctypes.byref(in_b), None, None, None, None, _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(out_b)
            ):
                try:
                    return ctypes.string_at(out_b.pbData, out_b.cbData).decode("utf-8")
                finally:
                    ctypes.windll.kernel32.LocalFree(out_b.pbData)
        except Exception:
            return ""
    if stored.startswith("frp:"):
        try:
            from frappe.utils.password import decrypt
            return decrypt(stored[4:])
        except Exception:
            return ""
    return stored


def _is_admin_user() -> bool:
    user = frappe.session.user
    if user == "Administrator":
        return True
    try:
        return "System Manager" in set(frappe.get_roles(user))
    except Exception:
        return False


def _load_raw_config() -> dict[str, Any]:
    raw = frappe.db.get_default(_CFG_KEY)
    cfg: dict[str, Any] = {
        "enabled": False,
        "provider": "builtin_offline",
        "model": SUPPORTED_PROVIDERS["builtin_offline"]["default_model"],
        "base_url": "",
        "api_key_enc": "",
        "daily_limit": 200,
    }
    if raw:
        try:
            loaded = json.loads(raw)
            if isinstance(loaded, dict):
                cfg.update({k: loaded[k] for k in cfg if k in loaded})
        except Exception:
            pass
    if cfg["provider"] not in SUPPORTED_PROVIDERS:
        cfg["provider"] = "builtin_offline"
    return cfg


def _get_today_usage(user: str) -> int:
    key = f"{_USAGE_PREFIX}{user}::{today()}"
    try:
        cached = frappe.cache.get_value(key)
        if cached is not None:
            return int(cached)
        return int(frappe.db.get_default(key) or 0)
    except Exception:
        return 0


def _bump_today_usage(user: str) -> int:
    """Increment daily AI usage WITHOUT holding a MariaDB row lock during slow LLM HTTP calls."""
    key = f"{_USAGE_PREFIX}{user}::{today()}"
    nxt = _get_today_usage(user) + 1
    try:
        frappe.cache.set_value(key, nxt, expires_in_sec=172800)
    except Exception:
        pass
    try:
        # Store usage via frappe.cache only on hot path when available; also persist safely without blocking on deadlocks
        frappe.db.set_default(key, str(nxt))
        frappe.db.commit()
    except Exception:
        try:
            frappe.db.rollback()
        except Exception:
            pass
    return nxt


def _check_daily_limit(cfg: dict[str, Any]) -> None:
    limit = max(1, int(cfg.get("daily_limit") or 200))
    if _get_today_usage(frappe.session.user) >= limit:
        frappe.throw(f"Daily AI limit ({limit}) reached for today. Please try again tomorrow or update AI Settings.")


_MODEL_PRESETS: dict[str, list[dict[str, str]]] = {
    "gemini": [
        {"id": "gemini-3.5-flash-lite", "label": "Fast & Reliable — gemini-3.5-flash-lite (Default)"},
        {"id": "gemini-4-hydrogen", "label": "Deep Smart — gemini-4-hydrogen (Auto-fallback)"},
    ],
    "openai": [
        {"id": "gpt-4o", "label": "Smart — gpt-4o"},
        {"id": "gpt-4o-mini", "label": "Fast — gpt-4o-mini"},
    ],
    "anthropic": [
        {"id": "claude-3-5-sonnet-latest", "label": "Smart — claude-3-5-sonnet-latest"},
        {"id": "claude-3-5-haiku-latest", "label": "Fast — claude-3-5-haiku-latest"},
    ],
}


@frappe.whitelist()
def get_ai_config() -> dict[str, Any]:
    """Return safe public AI configuration (NEVER returns plaintext API key)."""
    cfg = _load_raw_config()
    prov = cfg["provider"]
    return {
        "enabled": bool(cfg["enabled"]),
        "provider": prov,
        "provider_label": SUPPORTED_PROVIDERS[prov]["label"],
        "model": cfg.get("model") or SUPPORTED_PROVIDERS[prov]["default_model"],
        "base_url": cfg.get("base_url") or SUPPORTED_PROVIDERS[prov]["base_url"],
        "daily_limit": int(cfg.get("daily_limit") or 200),
        "has_api_key": bool(cfg.get("api_key_enc")),
        "today_usage": _get_today_usage(frappe.session.user),
        "is_admin": _is_admin_user(),
        "providers": [
            {
                "id": pid,
                "label": info["label"],
                "default_model": info["default_model"],
                "base_url": info["base_url"],
                "presets": _MODEL_PRESETS.get(pid, []),
            }
            for pid, info in SUPPORTED_PROVIDERS.items()
        ],
    }


@frappe.whitelist()
def save_ai_config(
    enabled: int | str = 0,
    provider: str = "builtin_offline",
    model: str = "",
    base_url: str = "",
    api_key: str = "",
    daily_limit: int | str = 200,
    clear_api_key: int | str = 0,
) -> dict[str, Any]:
    if not _is_admin_user():
        frappe.throw("Only Administrators can change AI Settings.", frappe.PermissionError)
    prov = (provider or "builtin_offline").strip().lower()
    if prov not in SUPPORTED_PROVIDERS:
        frappe.throw("Please select a supported AI provider.")
    prev = _load_raw_config()
    en = str(enabled).lower() in ("1", "true", "yes", "on")
    try:
        dlim = max(1, min(5000, int(daily_limit or 200)))
    except (TypeError, ValueError):
        dlim = 200

    new_url = (base_url or "").strip().rstrip("/")
    if new_url and not (new_url.startswith("https://") or new_url.startswith("http://")):
        frappe.throw("Base URL must start with http:// or https://")

    enc_key = prev.get("api_key_enc") or ""
    if str(clear_api_key).lower() in ("1", "true", "yes", "on"):
        enc_key = ""
    elif (api_key or "").strip():
        clean_key = api_key.strip()
        if any(ch.isspace() for ch in clean_key) or len(clean_key) < 12:
            frappe.throw("Please paste a valid API key without spaces.")
        enc_key = _protect_key(clean_key)
        if not enc_key:
            frappe.throw("Could not securely store the API key on this machine.")

    new_model = (model or "").strip() or SUPPORTED_PROVIDERS[prov]["default_model"]
    if any(ch.isspace() for ch in new_model) or "/" in new_model or "\\" in new_model:
        frappe.throw("Please enter a valid model name without spaces or slashes.")

    cfg = {
        "enabled": en,
        "provider": prov,
        "model": new_model,
        "base_url": new_url or SUPPORTED_PROVIDERS[prov]["base_url"],
        "api_key_enc": enc_key,
        "daily_limit": dlim,
    }
    frappe.db.set_default(_CFG_KEY, json.dumps(cfg))
    frappe.db.commit()
    return get_ai_config()


# ---------------------------------------------------------------------------
# Live Permission-Checked ERPNext Snapshot (Grounds both offline & LLM replies)
# ---------------------------------------------------------------------------
def _safe_sum(dt: str, field: str, filters: dict[str, Any]) -> float:
    if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
        return 0.0
    res = frappe.get_list(dt, filters=filters, fields=[f"sum({field}) as total"], limit_page_length=1)
    return flt(res[0].get("total")) if res else 0.0


def _safe_count(dt: str, filters: dict[str, Any]) -> int:
    if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
        return 0
    res = frappe.get_list(dt, filters=filters, fields=["count(name) as total"], limit_page_length=1)
    return int(res[0].get("total") or 0) if res else 0


def _build_business_snapshot() -> dict[str, Any]:
    t = today()
    month_start = str(get_first_day(getdate(t)))
    cur = frappe.defaults.get_global_default("currency") or "INR"
    home = get_home_summary()

    month_sales = _safe_sum(
        "Sales Invoice", "base_grand_total",
        {"docstatus": 1, "is_return": 0, "posting_date": ["between", [month_start, t]]},
    )
    month_purchase = _safe_sum(
        "Purchase Invoice", "base_grand_total",
        {"docstatus": 1, "is_return": 0, "posting_date": ["between", [month_start, t]]},
    )
    overdue_sales_cnt = _safe_count(
        "Sales Invoice",
        {"docstatus": 1, "outstanding_amount": [">", 0], "due_date": ["<", t]},
    )
    overdue_pur_cnt = _safe_count(
        "Purchase Invoice",
        {"docstatus": 1, "outstanding_amount": [">", 0], "due_date": ["<", t]},
    )
    top_customers: list[dict[str, Any]] = []
    if frappe.db.exists("DocType", "Sales Invoice") and frappe.has_permission("Sales Invoice", "read"):
        rows = frappe.get_list(
            "Sales Invoice",
            filters={"docstatus": 1, "outstanding_amount": [">", 0]},
            fields=["customer", "sum(outstanding_amount) as due"],
            group_by="customer",
            order_by="due desc",
            limit_page_length=5,
        )
        top_customers = [{"party": r["customer"], "amount": flt(r["due"])} for r in rows]

    top_suppliers: list[dict[str, Any]] = []
    if frappe.db.exists("DocType", "Purchase Invoice") and frappe.has_permission("Purchase Invoice", "read"):
        rows = frappe.get_list(
            "Purchase Invoice",
            filters={"docstatus": 1, "outstanding_amount": [">", 0]},
            fields=["supplier", "sum(outstanding_amount) as due"],
            group_by="supplier",
            order_by="due desc",
            limit_page_length=5,
        )
        top_suppliers = [{"party": r["supplier"], "amount": flt(r["due"])} for r in rows]

    return {
        "currency": cur,
        "date": t,
        "month_start": month_start,
        "today_sales": flt(home.get("today_sales")),
        "month_sales": month_sales,
        "month_purchase": month_purchase,
        "net_trading_gap": round(month_sales - month_purchase, 2),
        "receivable": flt(home.get("receivable")),
        "payable": flt(home.get("payable")),
        "overdue_sales_bills": overdue_sales_cnt,
        "overdue_purchase_bills": overdue_pur_cnt,
        "pending_so": int(home.get("pending_so") or 0),
        "pending_po": int(home.get("pending_po") or 0),
        "draft_bills": int(home.get("draft_bills") or 0),
        "top_receivables": top_customers,
        "top_payables": top_suppliers,
    }


def _fmt_money(amount: float, cur: str = "INR") -> str:
    sym = "₹" if cur == "INR" else f"{cur} "
    return f"{sym}{amount:,.2f}"


_STOP_WORDS = {
    "kahan", "kaha", "hai", "hain", "ho", "hota", "hoti", "milega", "milegi", "mil",
    "dikhao", "batao", "open", "kholo", "where", "is", "are", "the", "a", "an", "to",
    "in", "on", "of", "for", "how", "do", "i", "find", "me", "ka", "ki", "ke", "ko",
    "pe", "par", "se", "please", "can", "you", "show", "go", "what", "which",
}


def _clean_nav_query(question: str) -> str:
    tokens = [re.sub(r"[^a-z0-9-]+", "", t.lower()) for t in (question or "").split()]
    kept = [t for t in tokens if t and t not in _STOP_WORDS]
    return " ".join(kept) if kept else (question or "").strip()


def _offline_answer(question: str, snap: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    q = (question or "").strip().lower()
    cur = snap["currency"]
    links: list[dict[str, Any]] = []

    if any(k in q for k in ("summary", "overview", "report", "month", "hisab", "profit", "dash")):
        ans = (
            f"Monthly Business Summary ({snap['month_start']} to {snap['date']}):\n"
            f"• Today Sales: {_fmt_money(snap['today_sales'], cur)}\n"
            f"• This Month Sales: {_fmt_money(snap['month_sales'], cur)}\n"
            f"• This Month Purchases: {_fmt_money(snap['month_purchase'], cur)}\n"
            f"• Difference (Sales − Purchase): {_fmt_money(snap['net_trading_gap'], cur)}\n"
            f"• To Receive (Customers): {_fmt_money(snap['receivable'], cur)} ({snap['overdue_sales_bills']} overdue)\n"
            f"• To Pay (Suppliers): {_fmt_money(snap['payable'], cur)} ({snap['overdue_purchase_bills']} overdue)\n"
            f"• Pending Orders: {snap['pending_so']} Sales | {snap['pending_po']} Purchase | {snap['draft_bills']} Draft Bills"
        )
        return ans, find_any_option("Profit and Loss")[:3]

    if any(k in q for k in ("sale", "bikri", "revenue", "income", "aaj")):
        ans = (
            f"• Today Sales: {_fmt_money(snap['today_sales'], cur)}\n"
            f"• This Month Sales: {_fmt_money(snap['month_sales'], cur)}\n"
            f"• Pending Sales Orders: {snap['pending_so']}"
        )
        return ans, find_any_option("Sales Invoice")[:3]

    if any(k in q for k in ("udhar", "receiv", "customer", "due", "baki", "vasooli")):
        top_txt = "\n".join(f"  {i+1}. {r['party']}: {_fmt_money(r['amount'], cur)}" for i, r in enumerate(snap["top_receivables"]))
        ans = (
            f"• Total To Receive: {_fmt_money(snap['receivable'], cur)} ({snap['overdue_sales_bills']} overdue bills)\n"
            + (f"Top Parties:\n{top_txt}" if top_txt else "No outstanding customer bills right now.")
        )
        return ans, find_any_option("Accounts Receivable")[:3]

    if any(k in q for k in ("pay", "supplier", "vendor", "kharcha", "purchase", "kharid", "dena")):
        top_txt = "\n".join(f"  {i+1}. {r['party']}: {_fmt_money(r['amount'], cur)}" for i, r in enumerate(snap["top_payables"]))
        ans = (
            f"• This Month Purchases: {_fmt_money(snap['month_purchase'], cur)}\n"
            f"• Total To Pay: {_fmt_money(snap['payable'], cur)} ({snap['overdue_purchase_bills']} overdue bills)\n"
            f"• Pending Purchase Orders: {snap['pending_po']}\n"
            + (f"Top Suppliers:\n{top_txt}" if top_txt else "No outstanding supplier bills right now.")
        )
        return ans, find_any_option("Accounts Payable")[:3]

    if any(k in q for k in ("draft", "pending", "overdue", "alert")):
        ans = (
            f"• Draft Bills: {snap['draft_bills']}\n"
            f"• Overdue Sales Bills: {snap['overdue_sales_bills']}\n"
            f"• Overdue Purchase Bills: {snap['overdue_purchase_bills']}\n"
            f"• Pending Sales Orders: {snap['pending_so']}\n"
            f"• Pending Purchase Orders: {snap['pending_po']}"
        )
        return ans, find_any_option("Day Book")[:2]

    # Fall back to smart option-finder navigation help (strip Hindi/English filler words first!)
    hits = find_any_option(_clean_nav_query(question))[:6]
    if hits:
        lines = [f"• {h['name']} ({h['kind']}) → {h['path']}" for h in hits]
        ans = "Here is where you can open that option:\n" + "\n".join(lines)
        return ans, hits

    ans = (
        "Built-in Smart Assistant is active (offline, zero key needed).\n"
        "You can ask:\n"
        "• \"Is mahine ki sale kitni hui?\"\n"
        "• \"Sabse zyada udhar kis customer pe hai?\"\n"
        "• \"Overdue bills dikhao\"\n"
        "• \"Monthly summary\"\n"
        "• \"Document number setting kahan hai?\"\n"
        "Tip: Add a Gemini / OpenAI / Claude key or Ollama URL in AI Settings for full free-form chat and Bill Photo reading."
    )
    return ans, links


# ---------------------------------------------------------------------------
# External LLM HTTP Client (Pure stdlib urllib — zero extra dependencies)
# ---------------------------------------------------------------------------
def _http_post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int = 35) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:260]
        raise RuntimeError(f"AI provider error ({exc.code}): {body}")
    except Exception as exc:
        raise RuntimeError(f"Could not reach AI provider: {exc}")


def _clean_history(history: list[dict[str, str]] | None) -> list[dict[str, str]]:
    """Keep up to 8 recent clean user/assistant turns for multi-turn memory."""
    out: list[dict[str, str]] = []
    for item in (history or [])[-10:]:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "").strip().lower()
        text = str(item.get("text") or "").strip()[:1500]
        if not text or text == "Thinking...":
            continue
        norm_role = "assistant" if role in ("ai", "assistant", "model") else "user"
        out.append({"role": norm_role, "text": text})
    return out[-8:]


_GEMINI_FALLBACK_CHAIN: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite",
    "gemini-3.1-flash-lite-preview",
)


def _call_llm(
    cfg: dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    image_b64: str | None = None,
    image_mime: str | None = None,
    history: list[dict[str, str]] | None = None,
    json_mode: bool = False,
) -> str:
    prov = cfg["provider"]
    model = cfg.get("model") or SUPPORTED_PROVIDERS[prov]["default_model"]
    base = (cfg.get("base_url") or SUPPORTED_PROVIDERS[prov]["base_url"]).rstrip("/")
    api_key = _unprotect_key(cfg.get("api_key_enc") or "")
    turns = _clean_history(history)

    if prov == "gemini":
        if not api_key:
            raise RuntimeError("Please enter a Google Gemini API key in AI Settings.")
        if any(ch.isspace() for ch in api_key):
            raise RuntimeError("Saved Gemini API key looks invalid (contains spaces). Please paste the real key and save again.")
        contents: list[dict[str, Any]] = [
            {"role": "model" if t["role"] == "assistant" else "user", "parts": [{"text": t["text"]}]}
            for t in turns
        ]
        parts: list[dict[str, Any]] = [{"text": user_prompt}]
        if image_b64 and image_mime:
            parts.append({"inline_data": {"mime_type": image_mime, "data": image_b64}})
        contents.append({"role": "user", "parts": parts})
        gen_cfg: dict[str, Any] = {"temperature": 0.35, "maxOutputTokens": 2048}
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"
        payload_body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": gen_cfg,
        }
        try_models = [model] + [m for m in _GEMINI_FALLBACK_CHAIN if m != model]
        last_err: Exception | None = None
        res: dict[str, Any] = {}
        for idx, mdl in enumerate(try_models):
            url = f"{base}/models/{mdl}:generateContent"
            try:
                per_timeout = 16 if idx < len(try_models) - 1 else 28
                res = _http_post_json(url, payload_body, {"x-goog-api-key": api_key}, timeout=per_timeout)
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                msg = str(exc)
                # Fall back silently on temporary 503/500/429 high-demand spikes or timeout
                if idx < len(try_models) - 1 and any(k in msg for k in ("(503)", "(500)", "(429)", "timed out")):
                    time.sleep(0.5)
                    continue
                raise
        if last_err is not None:
            if any(k in str(last_err) for k in ("(503)", "high demand")):
                raise RuntimeError("AI server is temporarily busy (high demand). Please try again in a few seconds.")
            raise last_err
        cands = res.get("candidates") or []
        if not cands:
            raise RuntimeError("AI returned an empty response.")
        return "\n".join(p.get("text", "") for p in (cands[0].get("content", {}).get("parts") or [])).strip()

    if prov in ("openai", "ollama"):
        if prov == "openai" and not api_key:
            raise RuntimeError("Please enter an OpenAI API key in AI Settings.")
        hdrs = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        msgs: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for t in turns:
            msgs.append({"role": t["role"], "content": t["text"]})
        if image_b64 and image_mime:
            user_content: Any = [
                {"type": "text", "text": user_prompt},
                {"type": "image_url", "image_url": {"url": f"data:{image_mime};base64,{image_b64}"}},
            ]
        else:
            user_content = user_prompt
        msgs.append({"role": "user", "content": user_content})
        payload: dict[str, Any] = {"model": model, "temperature": 0.35, "messages": msgs}
        if json_mode and prov == "openai":
            payload["response_format"] = {"type": "json_object"}
        res = _http_post_json(f"{base}/chat/completions", payload, hdrs)
        choices = res.get("choices") or []
        if not choices:
            raise RuntimeError("AI returned an empty response.")
        return str((choices[0].get("message") or {}).get("content") or "").strip()

    if prov == "anthropic":
        if not api_key:
            raise RuntimeError("Please enter an Anthropic API key in AI Settings.")
        if image_b64 and image_mime and not image_mime.startswith("image/"):
            raise RuntimeError("For Claude, please upload a JPG/PNG bill photo (PDF is supported with Google Gemini).")
        anth_msgs: list[dict[str, Any]] = []
        for t in turns:
            if anth_msgs and anth_msgs[-1]["role"] == t["role"]:
                anth_msgs[-1]["content"] = str(anth_msgs[-1]["content"]) + "\n" + t["text"]
            elif not anth_msgs and t["role"] == "assistant":
                continue
            else:
                anth_msgs.append({"role": t["role"], "content": t["text"]})
        content: Any = [{"type": "text", "text": user_prompt}]
        if image_b64 and image_mime and image_mime.startswith("image/"):
            content.insert(
                0,
                {"type": "image", "source": {"type": "base64", "media_type": image_mime, "data": image_b64}},
            )
        if anth_msgs and anth_msgs[-1]["role"] == "user":
            anth_msgs[-1]["content"] = content
        else:
            anth_msgs.append({"role": "user", "content": content})
        res = _http_post_json(
            f"{base}/messages",
            {
                "model": model,
                "max_tokens": 2048,
                "system": system_prompt,
                "messages": anth_msgs,
            },
            {"x-api-key": api_key, "anthropic-version": "2023-06-01"},
        )
        blocks = res.get("content") or []
        return "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()

    raise RuntimeError("Unsupported AI provider.")


@frappe.whitelist()
def test_ai_connection() -> dict[str, Any]:
    if not _is_admin_user():
        frappe.throw("Only Administrators can test AI Settings.", frappe.PermissionError)
    cfg = _load_raw_config()
    if cfg["provider"] == "builtin_offline":
        return {"ok": True, "message": "Built-in Smart Assistant is ready (offline mode, zero API key needed)."}
    try:
        reply = _call_llm(cfg, "Reply with OK.", "Say OK if connected.")
        return {"ok": True, "message": f"Connected successfully ({reply[:60]})."}
    except Exception as exc:
        return {"ok": False, "message": str(exc)[:220]}


_AGENT_BLOCKED_DOCTYPES = {
    "User", "Role", "Has Role", "Role Profile", "Module Profile",
    "Server Script", "Client Script", "Custom DocPerm", "DocPerm",
    "DocType", "System Settings", "Webhook", "OAuth Client",
    "File", "Error Log", "Activity Log", "Scheduled Job Type",
}


# ---------------------------------------------------------------------------
# Per-User Persistent AI Chat History (private site folder — zero 64KB DB cap)
# ---------------------------------------------------------------------------
_CHAT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,48}$")


def _user_chat_dir() -> pathlib.Path:
    uh = hashlib.sha256(str(frappe.session.user).encode("utf-8")).hexdigest()[:24]
    base = pathlib.Path(frappe.get_site_path("private", "fwp_ai_chats", uh))
    base.mkdir(parents=True, exist_ok=True)
    return base


def _read_chat_index(cdir: pathlib.Path) -> list[dict[str, Any]]:
    idx_file = cdir / "index.json"
    if not idx_file.exists():
        return []
    try:
        data = json.loads(idx_file.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _write_chat_index(cdir: pathlib.Path, items: list[dict[str, Any]]) -> None:
    idx_file = cdir / "index.json"
    tmp = cdir / f"index.{uuid.uuid4().hex[:6]}.tmp"
    tmp.write_text(json.dumps(items[:50], ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, idx_file)


@frappe.whitelist()
def list_ai_chats() -> dict[str, Any]:
    """List saved AI conversations strictly for the logged-in user (newest first)."""
    cdir = _user_chat_dir()
    return {"chats": _read_chat_index(cdir)}


@frappe.whitelist()
def get_ai_chat(chat_id: str) -> dict[str, Any]:
    """Load one saved AI conversation belonging strictly to the logged-in user."""
    cid = str(chat_id or "").strip()
    if not _CHAT_ID_RE.match(cid):
        frappe.throw("Invalid chat ID.")
    fp = _user_chat_dir() / f"{cid}.json"
    if not fp.exists():
        frappe.throw("Chat not found.")
    try:
        return json.loads(fp.read_text(encoding="utf-8"))
    except Exception:
        frappe.throw("Could not load this chat.")


@frappe.whitelist()
def save_ai_chat(chat_id: str = "", title: str = "", messages_json: str = "[]") -> dict[str, Any]:
    """Create or update a per-user AI conversation safely (no DB lock contention)."""
    cid = str(chat_id or "").strip()
    if not _CHAT_ID_RE.match(cid):
        cid = f"c_{uuid.uuid4().hex[:16]}"
    try:
        msgs = json.loads(messages_json) if isinstance(messages_json, str) else (messages_json or [])
    except Exception:
        msgs = []
    if not isinstance(msgs, list):
        msgs = []
    # Strip transient UI placeholders and keep up to 120 messages
    clean_msgs = []
    for m in msgs[-120:]:
        if not isinstance(m, dict):
            continue
        txt = str(m.get("text") or "").strip()
        if txt == "Thinking...":
            continue
        clean_msgs.append({
            "role": "ai" if m.get("role") == "ai" else "user",
            "text": txt[:8000],
            "attachmentName": str(m.get("attachmentName") or "")[:200],
            "links": (m.get("links") or [])[:8],
            "steps": [str(s)[:220] for s in (m.get("steps") or [])[:12]],
            "actions": (m.get("actions") or [])[:12],
        })
    clean_title = str(title or "").strip()[:80]
    if not clean_title:
        first_user = next((m["text"] for m in clean_msgs if m["role"] == "user" and m["text"]), "New Chat")
        clean_title = first_user[:60] + ("..." if len(first_user) > 60 else "")
    now_iso = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    record = {
        "id": cid,
        "title": clean_title,
        "updated_at": now_iso,
        "msg_count": len(clean_msgs),
        "messages": clean_msgs,
    }
    cdir = _user_chat_dir()
    fp = cdir / f"{cid}.json"
    tmp = cdir / f"{cid}.{uuid.uuid4().hex[:6]}.tmp"
    tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, fp)

    idx = [it for it in _read_chat_index(cdir) if it.get("id") != cid]
    idx.insert(0, {"id": cid, "title": clean_title, "updated_at": now_iso, "msg_count": len(clean_msgs)})
    _write_chat_index(cdir, idx)
    return {"ok": True, "id": cid, "title": clean_title, "updated_at": now_iso, "chats": idx[:50]}


@frappe.whitelist()
def delete_ai_chat(chat_id: str) -> dict[str, Any]:
    """Delete one saved AI conversation belonging strictly to the logged-in user."""
    cid = str(chat_id or "").strip()
    if not _CHAT_ID_RE.match(cid):
        frappe.throw("Invalid chat ID.")
    cdir = _user_chat_dir()
    fp = cdir / f"{cid}.json"
    if fp.exists():
        try:
            fp.unlink()
        except Exception:
            pass
    idx = [it for it in _read_chat_index(cdir) if it.get("id") != cid]
    _write_chat_index(cdir, idx)
    return {"ok": True, "chats": idx[:50]}


def _parse_agent_json(raw_text: str) -> tuple[str, list[dict[str, Any]], list[str]]:
    """Parse structured {reply, steps, actions} JSON from LLM cleanly; falls back gracefully to plain reply."""
    txt = (raw_text or "").strip()
    # Strip optional markdown code fences
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.IGNORECASE | re.DOTALL).strip()
    m = re.search(r"\{[\s\S]*\}", cleaned)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict) and ("reply" in obj or "actions" in obj or "steps" in obj):
                reply = str(obj.get("reply") or "").strip()
                raw_steps = obj.get("steps") if isinstance(obj.get("steps"), list) else []
                steps = [str(s).strip()[:220] for s in raw_steps[:8] if str(s).strip()]
                raw_acts = obj.get("actions") if isinstance(obj.get("actions"), list) else []
                acts: list[dict[str, Any]] = []
                for a in raw_acts[:10]:
                    if not isinstance(a, dict):
                        continue
                    atype = str(a.get("type") or "").strip().lower()
                    dt = str(a.get("doctype") or "").strip()
                    if atype not in ("create_doc", "update_doc", "set_setting", "create_todo"):
                        continue
                    if atype == "create_todo":
                        dt = "ToDo"
                    if not dt or dt in _AGENT_BLOCKED_DOCTYPES:
                        continue
                    fields = a.get("fields") if isinstance(a.get("fields"), dict) else {}
                    # Never allow Agent to force submit/cancel or set passwords!
                    safe_fields = {
                        str(k): v
                        for k, v in fields.items()
                        if str(k) not in ("docstatus", "owner", "modified_by", "new_password", "__islocal")
                    }
                    acts.append({
                        "type": atype,
                        "title": str(a.get("title") or f"{atype.replace('_', ' ').title()}: {dt}")[:120],
                        "doctype": dt,
                        "name": str(a.get("name") or "").strip()[:140],
                        "fields": safe_fields,
                    })
                return reply or ("Done! Please review and confirm the step(s) below." if acts else txt), acts, steps
        except Exception:
            pass
    return txt, [], []


def _safe_list_fields(dt: str, requested: list[str]) -> list[str]:
    if not frappe.db.exists("DocType", dt):
        return []
    meta = frappe.get_meta(dt)
    return [f for f in requested if f == "name" or meta.has_field(f)]


def _safe_search_records(dt: str, requested_fields: list[str], search_fields: list[str], tokens: list[str], limit: int = 5) -> list[dict[str, Any]]:
    if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
        return []
    fields = _safe_list_fields(dt, requested_fields)
    s_fields = _safe_list_fields(dt, search_fields)
    if not fields or not s_fields:
        return []
    or_filters = [[dt, sf, "like", f"%{tok}%"] for tok in tokens[:3] for sf in s_fields]
    if not or_filters:
        return []
    try:
        return frappe.get_list(dt, or_filters=or_filters, fields=fields, order_by="modified desc", limit_page_length=limit)
    except Exception:
        return []


def _build_relevant_records_context(question: str, has_attachment: bool = False) -> dict[str, Any]:
    """Fetch permission-checked live ERPNext counts & records matching the user's question."""
    counts = {
        "customers": _safe_count("Customer", {}),
        "suppliers": _safe_count("Supplier", {}),
        "items": _safe_count("Item", {}),
        "sales_invoices": _safe_count("Sales Invoice", {"docstatus": ["<", 2]}),
        "purchase_invoices": _safe_count("Purchase Invoice", {"docstatus": ["<", 2]}),
        "sales_orders": _safe_count("Sales Order", {"docstatus": ["<", 2]}),
        "purchase_orders": _safe_count("Purchase Order", {"docstatus": ["<", 2]}),
        "open_todos": _safe_count("ToDo", {"status": "Open"}),
        "warehouses": _safe_count("Warehouse", {"is_group": 0}),
    }
    q_low = (question or "").lower()
    raw_tokens = [re.sub(r"[^a-z0-9-]+", "", t.lower()) for t in (question or "").split()]
    tokens = [t for t in raw_tokens if len(t) >= 2 and t not in _STOP_WORDS]
    matched: dict[str, Any] = {}

    if tokens:
        specs = [
            ("Customer", ["name", "customer_name", "customer_group", "territory", "mobile_no", "gstin"], ["name", "customer_name", "gstin"]),
            ("Supplier", ["name", "supplier_name", "supplier_group", "mobile_no", "gstin"], ["name", "supplier_name", "gstin"]),
            ("Item", ["name", "item_code", "item_name", "item_group", "stock_uom", "standard_rate"], ["name", "item_code", "item_name"]),
            ("Sales Invoice", ["name", "customer", "posting_date", "due_date", "grand_total", "outstanding_amount", "status", "docstatus"], ["name", "customer"]),
            ("Purchase Invoice", ["name", "supplier", "posting_date", "due_date", "grand_total", "outstanding_amount", "status", "docstatus"], ["name", "supplier", "bill_no"]),
            ("Sales Order", ["name", "customer", "transaction_date", "grand_total", "status", "docstatus"], ["name", "customer"]),
            ("Purchase Order", ["name", "supplier", "transaction_date", "grand_total", "status", "docstatus"], ["name", "supplier"]),
            ("Quotation", ["name", "party_name", "transaction_date", "grand_total", "status", "docstatus"], ["name", "party_name"]),
            ("Payment Entry", ["name", "party_type", "party", "posting_date", "payment_type", "paid_amount", "status", "docstatus"], ["name", "party"]),
            ("ToDo", ["name", "description", "date", "status", "priority"], ["description"]),
            ("Lead", ["name", "lead_name", "company_name", "status", "mobile_no"], ["lead_name", "company_name"]),
        ]
        for dt, flds, sflds in specs:
            rows = _safe_search_records(dt, flds, sflds, tokens, limit=5)
            if rows:
                matched[dt] = rows

    wants_recent = has_attachment or any(
        w in q_low
        for w in (
            "recent", "last", "latest", "bill", "invoice", "sale", "purchase",
            "customer", "supplier", "item", "stock", "todo", "reminder", "task",
            "list", "sab", "all", "kaun", "dikhao", "batao", "pending", "draft",
        )
    )
    recent: dict[str, Any] = {}
    if wants_recent:
        recent_specs = [
            ("Customer", ["name", "customer_name", "customer_group", "territory"], {}),
            ("Supplier", ["name", "supplier_name", "supplier_group"], {}),
            ("Item", ["name", "item_name", "stock_uom", "standard_rate"], {"disabled": 0}),
            ("Sales Invoice", ["name", "customer", "posting_date", "grand_total", "outstanding_amount", "status", "docstatus"], {"docstatus": ["<", 2]}),
            ("Purchase Invoice", ["name", "supplier", "posting_date", "grand_total", "outstanding_amount", "status", "docstatus"], {"docstatus": ["<", 2]}),
            ("ToDo", ["name", "description", "date", "status"], {"status": "Open"}),
        ]
        for dt, flds, flt_map in recent_specs:
            if dt in matched or not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
                continue
            safe_f = _safe_list_fields(dt, flds)
            try:
                rows = frappe.get_list(dt, filters=flt_map, fields=safe_f, order_by="modified desc", limit_page_length=5)
                if rows:
                    recent[dt] = rows
            except Exception:
                pass

    return {"record_counts": counts, "matching_records": matched, "recent_records": recent}


@frappe.whitelist()
def ask_ai(
    question: str,
    attachment_name: str = "",
    attachment_b64: str = "",
    attachment_mime: str = "",
    attachment_text: str = "",
    history_json: str = "",
) -> dict[str, Any]:
    q = (question or "").strip()
    if not q and not attachment_b64 and not attachment_text:
        frappe.throw("Please enter a message or attach a file.")
    cfg = _load_raw_config()
    if not cfg["enabled"]:
        return {
            "answer": "AI Assistant is currently turned OFF. An Administrator can turn it ON from AI Settings.",
            "links": [],
            "actions": [],
            "provider": cfg["provider"],
        }
    _check_daily_limit(cfg)
    _bump_today_usage(frappe.session.user)
    snap = _build_business_snapshot()
    hits = find_any_option(_clean_nav_query(q))[:5] if q else []

    if cfg["provider"] == "builtin_offline":
        ans, off_links = _offline_answer(q or "summary", snap)
        if attachment_name:
            ans = f"Attachment '{attachment_name}' received. Please select Google Gemini, OpenAI, or Claude in AI Settings to read images/PDFs.\n\n" + ans
        return {
            "answer": ans,
            "links": off_links,
            "actions": [],
            "steps": ["Read live business summary", "Matched relevant app screens"],
            "provider": "builtin_offline",
        }

    clean_b64 = ""
    mime = (attachment_mime or "").strip().lower()
    if attachment_b64:
        clean_b64 = re.sub(r"^data:[^;]+;base64,", "", attachment_b64.strip())
        if len(clean_b64) > 11_000_000:
            return {"answer": "Attached file is too large (max ~8 MB). Please attach a smaller file.", "links": [], "actions": [], "provider": cfg["provider"]}

    history_items: list[dict[str, str]] = []
    if history_json:
        try:
            parsed_h = json.loads(history_json)
            if isinstance(parsed_h, list):
                history_items = parsed_h
        except Exception:
            history_items = []

    record_ctx = _build_relevant_records_context(q, has_attachment=bool(attachment_name or attachment_text))
    user_fullname = frappe.db.get_value("User", frappe.session.user, "full_name") or frappe.session.user

    # Honest live step trace showing what the Agent checked before answering
    trace_steps: list[str] = ["Understood your request"]
    if history_items:
        trace_steps.append(f"Loaded previous chat memory ({min(len(history_items), 8)} turn(s))")
    matched_dts = list((record_ctx.get("matching_records") or {}).keys())
    if matched_dts:
        trace_steps.append(f"Searched live ERPNext records (found: {', '.join(matched_dts[:4])})")
    else:
        trace_steps.append("Read live ERPNext summary & counts")
    if attachment_name:
        trace_steps.append(f"Read attached file: {attachment_name}")

    # Provide safe context of existing common master defaults so Agent creates valid ERPNext docs on first try!
    def_company = frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company") or ""
    cust_groups = [r["name"] for r in frappe.get_all("Customer Group", filters={"is_group": 0}, fields=["name"], limit=20)] if frappe.db.exists("DocType", "Customer Group") else []
    supp_groups = [r["name"] for r in frappe.get_all("Supplier Group", filters={"is_group": 0}, fields=["name"], limit=20)] if frappe.db.exists("DocType", "Supplier Group") else []
    item_groups = [r["name"] for r in frappe.get_all("Item Group", filters={"is_group": 0}, fields=["name"], limit=20)] if frappe.db.exists("DocType", "Item Group") else []
    territories = [r["name"] for r in frappe.get_all("Territory", filters={"is_group": 0}, fields=["name"], limit=15)] if frappe.db.exists("DocType", "Territory") else []

    sys_prompt = (
        "You are an intelligent, practical ERPNext Business & Accounting AI Agent for an Indian SMB ERP app. "
        "Think carefully before answering — give clear, insightful, well-structured responses matching the user's exact language "
        "(Hindi, Hinglish, or English). Use short bullet points, exact names/amounts/dates from the live ERPNext context below, "
        "and give helpful next-step suggestions when useful. Remember the conversation history so follow-up questions work naturally. "
        "Never invent numbers or records that are not in the live data or attached file. "
        "When the user asks to perform an action, you CAN propose real ERPNext actions for 1-click user approval!\n"
        "ALWAYS respond with strictly valid JSON in this exact format:\n"
        '{"reply": "clear helpful answer with bullets/line breaks using \\n", '
        '"steps": ["short step 1 checked/planned", "short step 2"], '
        '"actions": [{"type": "create_doc|update_doc|set_setting|create_todo", '
        '"title": "Clear short action label", "doctype": "Exact ERPNext DocType Name", "name": "record name for update_doc else empty", '
        '"fields": {"fieldname": "value"}}]}\n'
        "Rules:\n"
        "- If user is only asking a question, analysis, GST/accounting advice, or summary, set \"actions\": [].\n"
        "- If user asks to create/add/update a Customer, Supplier, Item, Lead, ToDo, Draft Invoice/Order/Quote/Payment/Journal Entry, "
        "or uploads a bill/CSV asking to enter it, propose the exact create_doc/update_doc/set_setting action(s) in \"actions\".\n"
        "- For Sales Invoice / Purchase Invoice / Order / Quotation, always keep it Draft (never set docstatus).\n"
        "- Never propose deleting records or modifying Users/Roles/Scripts.\n"
        "- NEVER propose creating an Item Group, Supplier Group, Customer Group, Territory, or UOM that already appears in Master Defaults below — reuse the existing name directly!\n"
        "- Use exact master defaults below when fields are not specified by the user."
    )
    att_block = ""
    if attachment_name:
        att_block += f"\n\nAttached File: {attachment_name} ({mime or 'file'})"
    if attachment_text:
        att_block += f"\nAttached File Text (truncated to 12000 chars):\n{attachment_text[:12000]}"

    ctx = (
        f"Logged-in User: {user_fullname} | Company: {def_company} | Date: {snap['date']}\n"
        f"Master Defaults: customer_groups={cust_groups}, supplier_groups={supp_groups}, "
        f"item_groups={item_groups}, territories={territories}\n\n"
        f"Live Business Snapshot:\n{json.dumps(snap, default=str)}\n\n"
        f"Live ERPNext Counts & Relevant Records:\n{json.dumps(record_ctx, default=str)}\n\n"
        f"Matching App Screens:\n{json.dumps([{'name': h['name'], 'path': h['path']} for h in hits])}"
        f"{att_block}\n\n"
        f"User Message: {q or 'Please read the attached file, summarize key points, and suggest draft ERPNext entries if applicable.'}"
    )
    try:
        raw = _call_llm(
            cfg,
            sys_prompt,
            ctx,
            image_b64=clean_b64 if (clean_b64 and (mime.startswith("image/") or mime == "application/pdf")) else None,
            image_mime=mime if clean_b64 else None,
            history=history_items,
            json_mode=True,
        )
        reply, actions, llm_steps = _parse_agent_json(raw)
        all_steps = trace_steps + [s for s in llm_steps if s not in trace_steps][:5]
        if actions:
            all_steps.append(f"Prepared {len(actions)} executable step(s) for your review")
    except Exception as exc:
        return {"answer": f"AI provider could not reply right now: {str(exc)[:200]}", "links": hits, "actions": [], "steps": trace_steps, "provider": cfg["provider"]}
    return {"answer": reply, "links": hits, "actions": actions, "steps": all_steps, "provider": cfg["provider"]}


@frappe.whitelist()
def get_agent_defaults() -> dict[str, Any]:
    """Return safe master defaults and blocked DocTypes for the live browser step runner."""
    return {
        "company": frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company") or "",
        "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}, "name") if frappe.db.exists("DocType", "Customer Group") else "",
        "territory": frappe.db.get_value("Territory", {"is_group": 0}, "name") if frappe.db.exists("DocType", "Territory") else "",
        "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0}, "name") if frappe.db.exists("DocType", "Supplier Group") else "",
        "item_group": frappe.db.get_value("Item Group", {"is_group": 0}, "name") if frappe.db.exists("DocType", "Item Group") else "",
        "stock_uom": "Nos",
        "blocked_doctypes": sorted(_AGENT_BLOCKED_DOCTYPES),
    }


@frappe.whitelist()
def execute_agent_action(action_json: str) -> dict[str, Any]:
    """Execute one user-approved AI Agent action safely under the user's own Frappe permissions.

    Strictly forbids deletes, script/role changes, and forced submits (all vouchers stay Draft!).
    """
    action = json.loads(action_json) if isinstance(action_json, str) else (action_json or {})
    if not isinstance(action, dict):
        frappe.throw("Invalid action data.")
    atype = str(action.get("type") or "").strip().lower()
    dt = str(action.get("doctype") or "").strip()
    rec_name = str(action.get("name") or "").strip()
    fields = action.get("fields") if isinstance(action.get("fields"), dict) else {}

    if atype not in ("create_doc", "update_doc", "set_setting", "create_todo"):
        frappe.throw("This action type is not allowed.")
    if atype == "create_todo":
        dt = "ToDo"
    if not dt or dt in _AGENT_BLOCKED_DOCTYPES or not frappe.db.exists("DocType", dt):
        frappe.throw(f"Action on '{dt or 'Unknown'}' is not allowed or DocType does not exist.")

    # Sanitize privileged/meta fields
    safe_fields = {
        str(k): v
        for k, v in fields.items()
        if str(k) not in ("docstatus", "owner", "modified_by", "new_password", "__islocal")
    }
    meta = frappe.get_meta(dt)
    def_company = frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company")

    if atype in ("create_doc", "create_todo"):
        if not frappe.has_permission(dt, "create"):
            frappe.throw(f"You do not have permission to create {dt}.", frappe.PermissionError)
        payload: dict[str, Any] = {"doctype": dt, **safe_fields}
        if meta.has_field("company") and not payload.get("company") and def_company:
            payload["company"] = def_company
        if dt == "Customer":
            payload.setdefault("customer_type", "Company")
            if not payload.get("customer_group"):
                cg = frappe.db.get_value("Customer Group", {"is_group": 0}, "name")
                if cg:
                    payload["customer_group"] = cg
            if not payload.get("territory"):
                tr = frappe.db.get_value("Territory", {"is_group": 0}, "name")
                if tr:
                    payload["territory"] = tr
        if dt == "Supplier" and not payload.get("supplier_group"):
            sg = frappe.db.get_value("Supplier Group", {"is_group": 0}, "name")
            if sg:
                payload["supplier_group"] = sg
        if dt == "Item":
            if not payload.get("item_code") and payload.get("item_name"):
                payload["item_code"] = str(payload["item_name"])[:100]
            if not payload.get("item_group"):
                ig = frappe.db.get_value("Item Group", {"is_group": 0}, "name")
                if ig:
                    payload["item_group"] = ig
            if not payload.get("stock_uom"):
                payload["stock_uom"] = "Nos"
        doc = frappe.get_doc(payload)
        doc.insert()  # Always Draft for submittable vouchers!
        slug = frappe.scrub(dt).replace("_", "-")
        return {
            "ok": True,
            "doctype": dt,
            "name": doc.name,
            "route": f"/app/{slug}/{doc.name}",
            "route_parts": ["Form", dt, doc.name],
            "message": f"Created {dt}: {doc.name}",
        }

    if atype == "set_setting":
        if not _is_admin_user() or not meta.issingle:
            frappe.throw(f"Only Administrators can update {dt}.", frappe.PermissionError)
        doc = frappe.get_single(dt)
        for k, v in safe_fields.items():
            if meta.has_field(k):
                doc.set(k, v)
        doc.save()
        slug = frappe.scrub(dt).replace("_", "-")
        return {
            "ok": True,
            "doctype": dt,
            "name": dt,
            "route": f"/app/{slug}/{dt}",
            "route_parts": ["Form", dt, dt],
            "message": f"Updated {dt} successfully.",
        }

    # update_doc
    if not rec_name or not frappe.db.exists(dt, rec_name):
        frappe.throw(f"{dt} '{rec_name}' not found.")
    doc = frappe.get_doc(dt, rec_name)
    if not frappe.has_permission(dt, "write", doc=doc):
        frappe.throw(f"You do not have permission to edit {dt} '{rec_name}'.", frappe.PermissionError)
    for k, v in safe_fields.items():
        if meta.has_field(k):
            doc.set(k, v)
    doc.save()
    slug = frappe.scrub(dt).replace("_", "-")
    return {
        "ok": True,
        "doctype": dt,
        "name": doc.name,
        "route": f"/app/{slug}/{doc.name}",
        "route_parts": ["Form", dt, doc.name],
        "message": f"Updated {dt}: {doc.name}",
    }


@frappe.whitelist()
def get_ai_business_summary() -> dict[str, Any]:
    cfg = _load_raw_config()
    snap = _build_business_snapshot()
    ans, _ = _offline_answer("monthly summary", snap)
    if cfg["enabled"] and cfg["provider"] != "builtin_offline":
        try:
            _check_daily_limit(cfg)
            _bump_today_usage(frappe.session.user)
            llm_note = _call_llm(
                cfg,
                "Write a short 4-bullet business owner takeaway in simple Hinglish/English based strictly on the figures given.",
                json.dumps(snap),
            )
            ans = ans + "\n\nKey Takeaways:\n" + llm_note
        except Exception:
            pass
    return {"summary": ans, "metrics": snap}


@frappe.whitelist()
def extract_bill_draft(file_data_base64: str, mime_type: str = "image/jpeg") -> dict[str, Any]:
    """Extract supplier bill details from an uploaded photo/PDF into preview JSON (never submits!)."""
    cfg = _load_raw_config()
    if not cfg["enabled"] or cfg["provider"] == "builtin_offline":
        frappe.throw("Please configure Google Gemini, OpenAI, or Anthropic in AI Settings to read bill photos.")
    _check_daily_limit(cfg)
    _bump_today_usage(frappe.session.user)
    clean_b64 = re.sub(r"^data:[^;]+;base64,", "", (file_data_base64 or "").strip())
    if not clean_b64:
        frappe.throw("Please choose a bill image or PDF file first.")
    if len(clean_b64) > 11_000_000:
        frappe.throw("File is too large (max ~8 MB). Please upload a smaller image or PDF.")
    prompt = (
        "Extract invoice data from this supplier bill and return ONLY valid JSON with keys: "
        "supplier_name, supplier_gstin, bill_no, bill_date (YYYY-MM-DD), "
        "items (list of {item_name, qty, rate, amount}), tax_amount, grand_total."
    )
    raw = _call_llm(cfg, "Return strictly valid JSON only, no markdown fences.", prompt, clean_b64, mime_type)
    m = re.search(r"\{[\s\S]*\}", raw)
    if not m:
        frappe.throw("Could not extract structured fields from this bill. Please try a clearer image.")
    try:
        parsed = json.loads(m.group(0))
    except Exception:
        frappe.throw("Could not read extracted bill details. Please try again.")
    return {"parsed": parsed}


@frappe.whitelist()
def create_draft_purchase_bill(parsed_json: str) -> dict[str, Any]:
    """Create a DRAFT Purchase Invoice from reviewed AI-extracted data (never submits!)."""
    if not frappe.has_permission("Purchase Invoice", "create"):
        frappe.throw("You do not have permission to create Purchase Invoices.", frappe.PermissionError)
    parsed = json.loads(parsed_json) if isinstance(parsed_json, str) else (parsed_json or {})
    if not isinstance(parsed, dict):
        frappe.throw("Invalid bill data.")
    company = frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company")
    if not company:
        frappe.throw("Please set a default Company first.")

    supp_name = str(parsed.get("supplier_name") or "").strip()
    supplier = None
    if supp_name:
        supplier = frappe.db.get_value("Supplier", {"supplier_name": ["like", f"%{supp_name}%"]}, "name")
    if not supplier:
        frappe.throw(f"Supplier '{supp_name or 'Unknown'}' not found. Please create the Supplier first, then retry.")

    default_item = frappe.db.get_value("Item", {"disabled": 0, "is_purchase_item": 1}, "name")
    if not default_item:
        frappe.throw("Please create at least one Purchase Item first.")

    items_out = []
    for row in (parsed.get("items") or []):
        qty = max(0.01, flt(row.get("qty") or 1))
        rate = max(0.0, flt(row.get("rate") or row.get("amount") or 0))
        items_out.append({
            "item_code": default_item,
            "item_name": str(row.get("item_name") or default_item)[:140],
            "qty": qty,
            "rate": rate,
        })
    if not items_out:
        items_out.append({"item_code": default_item, "qty": 1, "rate": max(0.0, flt(parsed.get("grand_total") or 0))})

    bill_date = str(parsed.get("bill_date") or today()).strip()
    try:
        bill_date = str(getdate(bill_date))
    except Exception:
        bill_date = today()

    doc = frappe.get_doc({
        "doctype": "Purchase Invoice",
        "company": company,
        "supplier": supplier,
        "bill_no": str(parsed.get("bill_no") or "").strip()[:100],
        "bill_date": bill_date,
        "posting_date": bill_date,
        "items": items_out,
    })
    doc.insert()  # Always saved strictly as DRAFT (docstatus = 0)!
    return {"ok": True, "name": doc.name, "route": f"/app/purchase-invoice/{doc.name}"}
