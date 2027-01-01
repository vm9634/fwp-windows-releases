"""Portable runtime settings for FWP ERPNext (Database & Network Access).

Stored strictly in writable `DATA_ROOT/data/fwp_settings.json` — never bundled
inside installers or committed to Git.
"""

from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import json
import pathlib
import socket
import sys
from typing import Any

_DPAPI_PREFIX = "dpapi:"
_CRYPTPROTECT_LOCAL_MACHINE = 0x4
_CRYPTPROTECT_UI_FORBIDDEN = 0x1


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _protect_secret(plain: str) -> str:
    """Encrypt secret via Windows DPAPI (LocalMachine scope so Administrator AND SYSTEM boot task can read it)."""
    if not plain:
        return ""
    if plain.startswith(_DPAPI_PREFIX):
        return plain
    if sys.platform != "win32":
        return plain
    try:
        raw = plain.encode("utf-8")
        in_blob = _DATA_BLOB(len(raw), ctypes.create_string_buffer(raw, len(raw)))
        out_blob = _DATA_BLOB()
        ok = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(in_blob),
            "FWP-ERPNext",
            None,
            None,
            None,
            _CRYPTPROTECT_LOCAL_MACHINE | _CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(out_blob),
        )
        if not ok:
            return plain
        try:
            enc = ctypes.string_at(out_blob.pbData, out_blob.cbData)
            return _DPAPI_PREFIX + base64.b64encode(enc).decode("ascii")
        finally:
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return plain


def _unprotect_secret(stored: str) -> str:
    """Decrypt DPAPI-protected secret; transparently returns legacy plaintext values unchanged."""
    if not stored or not stored.startswith(_DPAPI_PREFIX):
        return stored or ""
    if sys.platform != "win32":
        return ""
    try:
        enc = base64.b64decode(stored[len(_DPAPI_PREFIX) :].encode("ascii"))
        in_blob = _DATA_BLOB(len(enc), ctypes.create_string_buffer(enc, len(enc)))
        out_blob = _DATA_BLOB()
        ok = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(in_blob),
            None,
            None,
            None,
            None,
            _CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(out_blob),
        )
        if not ok:
            return ""
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData).decode("utf-8")
        finally:
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return ""

DEFAULT_SETTINGS: dict[str, Any] = {
    "db_mode": "builtin",          # "builtin" | "external"
    "db_host": "127.0.0.1",
    "db_port": 3306,
    "db_name": "fwp_erpnext",
    "db_user": "root",
    "db_password": "",
    "network_mode": "local",       # "local" (127.0.0.1) | "network" (0.0.0.0)
    "app_port": 8000,
    "public_url": "",              # Optional external URL, e.g. https://erp.example.com
}


def get_settings_path(data_root: pathlib.Path) -> pathlib.Path:
    return data_root / "data" / "fwp_settings.json"


def load_settings(data_root: pathlib.Path) -> dict[str, Any]:
    out = dict(DEFAULT_SETTINGS)
    fp = get_settings_path(data_root)
    if fp.is_file():
        try:
            loaded = json.loads(fp.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for k in DEFAULT_SETTINGS:
                    if k in loaded:
                        out[k] = loaded[k]
        except Exception:
            pass
    # Normalize types safely
    out["db_mode"] = "external" if out.get("db_mode") == "external" else "builtin"
    out["network_mode"] = "network" if out.get("network_mode") == "network" else "local"
    try:
        out["db_port"] = max(1, min(65535, int(out.get("db_port", 3306))))
    except (TypeError, ValueError):
        out["db_port"] = 3306
    try:
        out["app_port"] = max(1, min(65535, int(out.get("app_port", 8000))))
    except (TypeError, ValueError):
        out["app_port"] = 8000
    out["public_url"] = str(out.get("public_url") or "").strip().rstrip("/")
    out["db_password"] = _unprotect_secret(str(out.get("db_password") or ""))
    return out


def save_settings(data_root: pathlib.Path, settings: dict[str, Any]) -> pathlib.Path:
    clean = dict(DEFAULT_SETTINGS)
    for k in DEFAULT_SETTINGS:
        if k in settings:
            clean[k] = settings[k]
    clean["db_mode"] = "external" if clean.get("db_mode") == "external" else "builtin"
    clean["network_mode"] = "network" if clean.get("network_mode") == "network" else "local"
    clean["db_port"] = max(1, min(65535, int(clean.get("db_port", 3306))))
    clean["app_port"] = max(1, min(65535, int(clean.get("app_port", 8000))))
    clean["db_host"] = str(clean.get("db_host") or "127.0.0.1").strip()
    clean["db_name"] = str(clean.get("db_name") or "fwp_erpnext").strip()
    clean["db_user"] = str(clean.get("db_user") or "root").strip()
    clean["db_password"] = _protect_secret(str(clean.get("db_password") or ""))
    clean["public_url"] = str(clean.get("public_url") or "").strip().rstrip("/")

    fp = get_settings_path(data_root)
    fp.parent.mkdir(parents=True, exist_ok=True)
    tmp = fp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(clean, indent=2), encoding="utf-8")
    tmp.replace(fp)
    return fp


def get_bind_host(settings: dict[str, Any]) -> str:
    return "0.0.0.0" if settings.get("network_mode") == "network" else "127.0.0.1"


def get_lan_ip() -> str:
    """Detect primary office LAN IPv4 address without sending network traffic."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.0.2.1", 80))
        ip = sock.getsockname()[0]
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    finally:
        sock.close()
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip:
            return ip
    except OSError:
        pass
    return "127.0.0.1"


def get_access_urls(settings: dict[str, Any]) -> dict[str, str]:
    port = int(settings.get("app_port", 8000))
    urls = {"local": f"http://127.0.0.1:{port}"}
    if settings.get("network_mode") == "network":
        urls["lan"] = f"http://{get_lan_ip()}:{port}"
    pub = str(settings.get("public_url") or "").strip().rstrip("/")
    if pub:
        urls["public"] = pub
    return urls


def test_db_connection(host: str, port: int, user: str, password: str) -> tuple[bool, str]:
    """Verify connectivity to an external MariaDB/MySQL server with plain-language result."""
    try:
        import pymysql  # type: ignore
    except ImportError:
        return False, "Database connector is not available in this environment."
    conn = None
    try:
        conn = pymysql.connect(
            host=host.strip(),
            port=int(port),
            user=user.strip(),
            password=password,
            connect_timeout=5,
            read_timeout=5,
            charset="utf8mb4",
        )
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION()")
            ver = cur.fetchone()[0]
        return True, f"Connected successfully ({ver})."
    except Exception as exc:
        msg = str(exc)
        if "Access denied" in msg:
            return False, "Connection rejected: please check username and password."
        if "timed out" in msg.lower() or "Can't connect" in msg:
            return False, "Could not reach the database server. Check host, port, and firewall."
        return False, f"Connection failed: {msg[:120]}"
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

