"""Native Windows Frappe/ERPNext site bootstrapper & 5-service runner (portable).

Supports both:
- Built-in local database (default, zero setup) OR External database server (`fwp_settings.json`)
- Local PC only (`127.0.0.1`) OR Office Network / External access (`0.0.0.0` + optional public URL)
Runs 100% unmodified upstream Frappe v15.132.1 and ERPNext v15.129.5.
"""

from __future__ import annotations

import argparse
import http.client
import json
import mimetypes
import os
import pathlib
import secrets
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from src.fwp.paths import (
    bootstrap_sys_path,
    build_python_env,
    find_mariadb_bin,
    find_node_exe,
    find_python_exe,
    find_redis_exe,
    get_app_root,
    get_data_root,
)
from src.fwp.settings import get_bind_host, load_settings

ROOT = bootstrap_sys_path(get_app_root())
DATA_ROOT = get_data_root(ROOT)
SETTINGS = load_settings(DATA_ROOT)

from compatibility.win_runtime_shims import install_windows_shims

install_windows_shims()

from src.fwp.launcher import FwpSupervisor, ManagedService

SITES_DIR = DATA_ROOT / "sites"
MARIADB_DATA = DATA_ROOT / "data" / "mariadb-data" if DATA_ROOT != ROOT else DATA_ROOT / "runtime" / "mariadb-data"
ROOT_PW_FILE = DATA_ROOT / "data" / "mariadb-root.secret" if DATA_ROOT != ROOT else DATA_ROOT / "runtime" / "mariadb-root.secret"

IS_EXTERNAL_DB = SETTINGS["db_mode"] == "external"
DB_HOST = SETTINGS["db_host"] if IS_EXTERNAL_DB else "127.0.0.1"
DB_PORT = int(SETTINGS["db_port"]) if IS_EXTERNAL_DB else int(os.environ.get("FWP_DB_PORT", "13306"))
DB_ROOT_USER = SETTINGS["db_user"] if IS_EXTERNAL_DB else "root"
DB_ROOT_PASS = SETTINGS["db_password"] if IS_EXTERNAL_DB else ""
DB_NAME = SETTINGS["db_name"] if IS_EXTERNAL_DB else "fwp_erpnext"

REDIS_HOST = "127.0.0.1"
REDIS_PORT = int(os.environ.get("FWP_REDIS_PORT", "16380"))
SOCKETIO_PORT = int(os.environ.get("FWP_SOCKETIO_PORT", "9000"))
SITE_NAME = os.environ.get("FWP_SITE", "fwp.localhost")
ADMIN_PW = os.environ.get("FWP_ADMIN_PW", "Admin@Fwp123")


def get_or_create_root_pw() -> str:
    if IS_EXTERNAL_DB:
        return DB_ROOT_PASS
    if ROOT_PW_FILE.is_file():
        return ROOT_PW_FILE.read_text(encoding="utf-8").strip()
    pw = secrets.token_hex(12)
    ROOT_PW_FILE.parent.mkdir(parents=True, exist_ok=True)
    ROOT_PW_FILE.write_text(pw, encoding="utf-8")
    return pw


def ensure_mariadb_datadir(bin_dir: pathlib.Path) -> str:
    if IS_EXTERNAL_DB:
        return DB_ROOT_PASS
    root_pw = get_or_create_root_pw()
    if (MARIADB_DATA / "mysql").is_dir():
        return root_pw
    MARIADB_DATA.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(bin_dir / "mariadb-install-db.exe"),
            f"--datadir={MARIADB_DATA}",
            f"--port={DB_PORT}",
            f"--password={root_pw}",
            "--silent",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return root_pw


def _ensure_junction(link_path: pathlib.Path, target_path: pathlib.Path) -> None:
    if link_path.exists() or not target_path.exists():
        return
    link_path.parent.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link_path), str(target_path)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 and not link_path.exists():
        shutil.copytree(target_path, link_path)


def _bundled_extra_apps() -> list[tuple[str, pathlib.Path]]:
    """Return optional bundled FWP/India apps present on disk in install order."""
    candidates = [
        ("india_compliance", ROOT / "upstream" / "india_compliance"),
        ("payments", ROOT / "upstream" / "payments"),
        ("lending", ROOT / "upstream" / "lending"),
        ("hrms", ROOT / "upstream" / "hrms"),
        ("exim", ROOT / "upstream" / "exim"),
        ("fwp_simple_ui", ROOT / "fwp_simple_ui"),
    ]
    return [(name, p) for name, p in candidates if p.is_dir()]


def ensure_sites_layout(app_port: int) -> None:
    from src.fwp.paths import get_logs_root

    SITES_DIR.mkdir(parents=True, exist_ok=True)
    get_logs_root(ROOT, DATA_ROOT).mkdir(parents=True, exist_ok=True)
    (DATA_ROOT / "logs").mkdir(parents=True, exist_ok=True)
    (SITES_DIR / "assets").mkdir(parents=True, exist_ok=True)

    _ensure_junction(DATA_ROOT / "apps" / "frappe", ROOT / "upstream" / "frappe")
    _ensure_junction(DATA_ROOT / "apps" / "erpnext", ROOT / "upstream" / "erpnext")
    _ensure_junction(SITES_DIR / "assets" / "frappe", ROOT / "upstream" / "frappe" / "frappe" / "public")
    _ensure_junction(SITES_DIR / "assets" / "erpnext", ROOT / "upstream" / "erpnext" / "erpnext" / "public")

    extra_apps = _bundled_extra_apps()
    for name, app_dir in extra_apps:
        _ensure_junction(DATA_ROOT / "apps" / name, app_dir)
        pub_dir = app_dir / name / "public"
        if pub_dir.is_dir():
            _ensure_junction(SITES_DIR / "assets" / name, pub_dir)

    manifest_src = ROOT / "assets-manifest"
    if manifest_src.is_dir():
        for fname in ("assets.json", "assets-rtl.json"):
            src = manifest_src / fname
            dst = SITES_DIR / "assets" / fname
            if src.is_file() and (not dst.is_file() or src.read_bytes() != dst.read_bytes()):
                shutil.copy2(src, dst)

    apps_list = ["frappe", "erpnext"] + [name for name, _ in extra_apps]
    (SITES_DIR / "apps.txt").write_text("\n".join(apps_list) + "\n", encoding="utf-8", newline="\n")
    common = {
        "db_host": DB_HOST,
        "db_port": DB_PORT,
        "redis_cache": f"redis://{REDIS_HOST}:{REDIS_PORT}/0",
        "redis_queue": f"redis://{REDIS_HOST}:{REDIS_PORT}/1",
        "redis_socketio": f"redis://{REDIS_HOST}:{REDIS_PORT}/2",
        "socketio_port": SOCKETIO_PORT,
        "webserver_port": app_port,
        "serve_default_site": True,
        "default_site": SITE_NAME,
    }
    (SITES_DIR / "common_site_config.json").write_text(json.dumps(common, indent=2), encoding="utf-8")


def sync_site_runtime_config() -> None:
    """Keep site_config.json aligned with optional Public URL and external DB host/port."""
    cfg_path = SITES_DIR / SITE_NAME / "site_config.json"
    if not cfg_path.is_file():
        return
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    changed = False
    pub_url = SETTINGS.get("public_url") or ""
    if pub_url:
        if cfg.get("host_name") != pub_url:
            cfg["host_name"] = pub_url
            changed = True
    elif "host_name" in cfg:
        cfg.pop("host_name", None)
        changed = True
    if IS_EXTERNAL_DB:
        if cfg.get("db_host") != DB_HOST or int(cfg.get("db_port", 0)) != DB_PORT:
            cfg["db_host"] = DB_HOST
            cfg["db_port"] = DB_PORT
            changed = True
    if changed:
        tmp_cfg = cfg_path.with_suffix(".json.tmp")
        tmp_cfg.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
        tmp_cfg.replace(cfg_path)


def build_supervisor(include_workers: bool = False) -> FwpSupervisor:
    mbin = find_mariadb_bin(ROOT)
    if not IS_EXTERNAL_DB:
        ensure_mariadb_datadir(mbin)
    redis_exe = find_redis_exe(ROOT)
    py_exe = str(find_python_exe(ROOT))
    node_exe = find_node_exe(ROOT)
    os.environ.update(build_python_env(ROOT, DATA_ROOT))

    services: list[ManagedService] = []
    if not IS_EXTERNAL_DB:
        services.append(
            ManagedService(
                name="mariadb",
                cmd=[
                    str(mbin / "mariadbd.exe"),
                    f"--datadir={MARIADB_DATA}",
                    f"--port={DB_PORT}",
                    "--bind-address=127.0.0.1",
                    "--character-set-server=utf8mb4",
                    "--collation-server=utf8mb4_unicode_ci",
                    "--lower-case-table-names=2",
                    "--skip-name-resolve",
                ],
                host="127.0.0.1",
                port=DB_PORT,
            )
        )
    services.append(
        ManagedService(
            name="redis",
            cmd=[
                str(redis_exe),
                "--port",
                str(REDIS_PORT),
                "--bind",
                REDIS_HOST,
                "--save",
                "",
                "--appendonly",
                "no",
            ],
            host=REDIS_HOST,
            port=REDIS_PORT,
        )
    )
    if include_workers:
        services.extend(
            [
                ManagedService(
                    name="socketio",
                    cmd=[node_exe, str(ROOT / "upstream" / "frappe" / "realtime" / "index.js")],
                    host="127.0.0.1",
                    port=SOCKETIO_PORT,
                ),
                ManagedService(
                    name="worker",
                    cmd=[py_exe, "-u", str(ROOT / "src" / "fwp" / "worker_runner.py")],
                ),
                ManagedService(
                    name="scheduler",
                    cmd=[py_exe, "-u", str(ROOT / "src" / "fwp" / "scheduler_runner.py")],
                ),
            ]
        )
    return FwpSupervisor(services)


def ensure_missing_schema_columns(frappe_mod: object) -> list[str]:
    """Fast ALL-module schema integrity check & auto-sync (never deletes data).

    Detects any non-virtual DocField or Custom Field across ALL installed apps/modules
    whose backing MariaDB column is missing (e.g., after an interrupted upgrade) and
    runs `frappe.db.updatedb(doctype)` only on the affected DocTypes.
    """
    import frappe.model

    no_val = set(frappe.model.no_value_fields)
    existing_tables = {r[0].lower(): r[0] for r in frappe_mod.db.sql("SHOW TABLES")}
    singles = {
        d["name"]
        for d in frappe_mod.get_all("DocType", filters={"issingle": 1}, fields=["name"], limit_page_length=5000)
    }
    virtuals = {
        d["name"]
        for d in frappe_mod.get_all("DocType", filters={"is_virtual": 1}, fields=["name"], limit_page_length=5000)
    }
    cols_cache: dict[str, set[str] | None] = {}

    def _get_cols(dt: str) -> set[str] | None:
        if dt not in cols_cache:
            tn = f"tab{dt}".lower()
            actual = existing_tables.get(tn)
            if not actual:
                cols_cache[dt] = None
            else:
                cols_cache[dt] = {r[0].lower() for r in frappe_mod.db.sql(f"SHOW COLUMNS FROM `{actual}`")}
        return cols_cache[dt]

    to_sync: list[str] = []
    seen: set[str] = set()

    # 1. Check all standard DocFields (non-single, non-virtual DocTypes)
    for d in frappe_mod.get_all(
        "DocType", filters={"issingle": 0, "is_virtual": 0}, fields=["name"], limit_page_length=5000
    ):
        dt = d["name"]
        cols = _get_cols(dt)
        if cols is None:
            if dt not in seen:
                seen.add(dt)
                to_sync.append(dt)
            continue
        for f in frappe_mod.get_all(
            "DocField", filters={"parent": dt, "is_virtual": 0}, fields=["fieldname", "fieldtype"], limit_page_length=1000
        ):
            fn = (f.get("fieldname") or "").strip()
            if fn and f.get("fieldtype") not in no_val and fn.lower() not in cols:
                if dt not in seen:
                    seen.add(dt)
                    to_sync.append(dt)
                break

    # 2. Check all Custom Fields across ALL apps/modules (GST, HRMS, EXIM, Simple UI, etc.)
    for cf in frappe_mod.get_all(
        "Custom Field",
        filters={"is_virtual": 0},
        fields=["dt", "fieldname", "fieldtype"],
        limit_page_length=5000,
    ):
        dt = cf["dt"]
        if dt in singles or dt in virtuals or dt in seen:
            continue
        fn = (cf.get("fieldname") or "").strip()
        if not fn or cf.get("fieldtype") in no_val:
            continue
        cols = _get_cols(dt)
        if cols is None or fn.lower() not in cols:
            seen.add(dt)
            to_sync.append(dt)

    if not to_sync:
        fixed = []
    else:
        print(f"SCHEMA_SYNC_NEEDED: {len(to_sync)} DocType(s) — syncing missing columns safely...", flush=True)
        fixed = []
        for dt in sorted(to_sync):
            try:
                frappe_mod.clear_cache(doctype=dt)
                frappe_mod.db.updatedb(dt)
                frappe_mod.db.commit()
                fixed.append(dt)
            except Exception as exc:
                print(f"SCHEMA_SYNC_WARN ({dt}): {exc}", flush=True)

    # 3. Guard against broken upstream fetch_from Property Setters pointing to missing columns
    #    (e.g., exim's 'Sales Invoice Item.meis_rate -> item_code.meis_rate' breaks ALL Sales Invoices!)
    ps_fixed = 0
    try:
        for ps in frappe_mod.get_all(
            "Property Setter",
            filters={"property": "fetch_from"},
            fields=["name", "doc_type", "field_name", "value"],
            limit_page_length=1000,
        ):
            val = (ps.get("value") or "").strip()
            if "." not in val or not frappe_mod.db.exists("DocType", ps["doc_type"]):
                continue
            link_fn, src_fn = val.split(".", 1)
            meta = frappe_mod.get_meta(ps["doc_type"])
            link_df = meta.get_field(link_fn)
            if not link_df or link_df.fieldtype != "Link" or not link_df.options or not frappe_mod.db.exists("DocType", link_df.options):
                continue
            if not frappe_mod.get_meta(link_df.options).has_field(src_fn):
                frappe_mod.delete_doc("Property Setter", ps["name"], force=1, ignore_permissions=True)
                frappe_mod.clear_cache(doctype=ps["doc_type"])
                ps_fixed += 1
        # Relax exim's optional 'branch' Custom Field on Sales Invoice so single-branch businesses aren't blocked
        if frappe_mod.db.exists("Custom Field", "Sales Invoice-branch"):
            if int(frappe_mod.db.get_value("Custom Field", "Sales Invoice-branch", "reqd") or 0) == 1:
                frappe_mod.db.set_value("Custom Field", "Sales Invoice-branch", "reqd", 0)
                frappe_mod.clear_cache(doctype="Sales Invoice")
                ps_fixed += 1
        if ps_fixed:
            frappe_mod.db.commit()
            print(f"FETCH_FROM_FIX_OK: Cleared {ps_fixed} broken fetch_from Property Setter(s)", flush=True)
    except Exception as exc:
        print(f"FETCH_FROM_CHECK_WARN: {exc}", flush=True)

    if fixed or ps_fixed:
        frappe_mod.clear_cache()
        if fixed:
            print(f"SCHEMA_SYNC_OK: Synced {len(fixed)}/{len(to_sync)} DocType(s)", flush=True)
    return fixed


def ensure_site_created(root_pw: str) -> None:
    import frappe
    from frappe.installer import _new_site

    from compatibility.win_runtime_shims import install_frappe_db_restore_shim

    install_frappe_db_restore_shim()
    os.chdir(SITES_DIR)
    site_dir = SITES_DIR / SITE_NAME
    if (site_dir / "site_config.json").is_file():
        print(f"Site '{SITE_NAME}' already exists — checking bundled app upgrades.", flush=True)
        sync_site_runtime_config()
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                frappe.init(site=SITE_NAME, sites_path=str(SITES_DIR))
                frappe.connect()
                extra_names = [name for name, _ in _bundled_extra_apps()]
                if extra_names:
                    installed = set(frappe.get_installed_apps())
                    missing = [n for n in extra_names if n not in installed]
                    if missing:
                        from frappe.installer import add_to_installed_apps, install_app

                        # Safe self-healing resume ONLY for uninstalled bundled apps' own Module Def rows
                        # (never touches existing Frappe/ERPNext modules or any user/company/transaction data).
                        _app_module_defs = {
                            "india_compliance": ("GST India", "Income Tax India", "VAT India", "Audit Trail"),
                            "payments": ("Payments",),
                            "lending": ("Loan Management",),
                            "hrms": ("HR", "Payroll"),
                            "exim": ("Exim",),
                            "fwp_simple_ui": ("FWP Simple UI",),
                        }
                        print(f"INSTALLING_NEW_BUNDLED_APPS: {', '.join(missing)}", flush=True)
                        for app_name in missing:
                            for mod_name in _app_module_defs.get(app_name, ()):
                                if frappe.db.exists("Module Def", mod_name):
                                    owner = frappe.db.get_value("Module Def", mod_name, "app_name")
                                    if owner == app_name or not owner:
                                        frappe.db.delete("Module Def", {"name": mod_name})
                            frappe.db.commit()
                            install_app(app_name, set_as_patched=True, force=True)
                            if app_name not in set(frappe.get_installed_apps()):
                                add_to_installed_apps(app_name)
                            frappe.db.commit()
                        frappe.clear_cache()
                        print("BUNDLED_APPS_UPGRADE_OK", flush=True)
                # Always verify ALL modules' DocField/Custom Field DB columns exist (FWP-025)
                ensure_missing_schema_columns(frappe)
                frappe.destroy()
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc
                try:
                    frappe.destroy()
                except Exception:
                    pass
                msg_low = str(exc).lower()
                if attempt == 0 and ("2013" in msg_low or "2006" in msg_low or "lost connection" in msg_low or "can't connect" in msg_low):
                    time.sleep(2.0)
                    continue
                break
        if last_exc is not None:
            print(f"BUNDLED_APPS_CHECK_WARN: {last_exc}", flush=True)
        return

    db_pass = secrets.token_hex(12)
    t0 = time.perf_counter()
    install_apps = ["erpnext"] + [name for name, _ in _bundled_extra_apps()]
    frappe.init(site=SITE_NAME, sites_path=str(SITES_DIR), new_site=True)
    _new_site(
        db_name=DB_NAME,
        site=SITE_NAME,
        db_root_username=DB_ROOT_USER,
        db_root_password=root_pw,
        admin_password=ADMIN_PW,
        verbose=True,
        install_apps=install_apps,
        source_sql=None,
        force=True,
        db_password=db_pass,
        db_type="mariadb",
        db_host=DB_HOST,
        db_port=DB_PORT,
        mariadb_user_host_login_scope="%",
    )
    sync_site_runtime_config()
    try:
        ensure_missing_schema_columns(frappe)
    except Exception as exc:
        print(f"SCHEMA_SYNC_WARN: {exc}", flush=True)
    dt = time.perf_counter() - t0
    print(f"SITE_CREATED: {SITE_NAME} ({' + '.join(['frappe'] + install_apps)} installed in {dt:.1f}s)", flush=True)


def _wrap_static_assets(wsgi_app: object) -> object:
    """Serve /assets/, /files/, and proxy /socket.io/ directly via WSGI."""
    assets_root = SITES_DIR / "assets"
    files_root = SITES_DIR / SITE_NAME / "public" / "files"

    assets_allowed_roots = [
        assets_root.resolve(),
        (ROOT / "upstream").resolve(),
        (ROOT / "fwp_simple_ui").resolve(),
    ]

    def _safe_join(root_dir: pathlib.Path, rel: str, allowed_roots: list[pathlib.Path] | None = None) -> pathlib.Path | None:
        rel_clean = rel.replace("\\", "/").lstrip("/")
        parts = [p for p in rel_clean.split("/") if p]
        if ".." in parts or not parts:
            return None
        try:
            cand_res = root_dir.joinpath(*parts).resolve()
            roots = allowed_roots if allowed_roots is not None else [root_dir.resolve()]
            if not any(cand_res.is_relative_to(r) for r in roots):
                return None
            return cand_res if cand_res.is_file() else None
        except OSError:
            return None

    def _proxy_socketio(environ, start_response):
        path_info = environ.get("PATH_INFO", "/socket.io/")
        qs = environ.get("QUERY_STRING", "")
        full_path = f"{path_info}?{qs}" if qs else path_info
        method = environ.get("REQUEST_METHOD", "GET")
        try:
            clen = int(environ.get("CONTENT_LENGTH") or 0)
        except (TypeError, ValueError):
            clen = 0
        body = environ["wsgi.input"].read(clen) if clen > 0 else None
        fwd_headers = {}
        for k, v in environ.items():
            if k.startswith("HTTP_"):
                hk = k[5:].replace("_", "-").title()
                if hk.lower() not in ("content-length", "connection"):
                    fwd_headers[hk] = v
        # Ensure Socket.IO origin check matches local host cleanly
        req_host = environ.get("HTTP_HOST")
        if req_host:
            fwd_headers["Host"] = req_host
            fwd_headers.setdefault("X-Forwarded-Host", req_host)
        if environ.get("CONTENT_TYPE"):
            fwd_headers["Content-Type"] = environ["CONTENT_TYPE"]
        try:
            conn = http.client.HTTPConnection("127.0.0.1", SOCKETIO_PORT, timeout=15)
            conn.request(method, full_path, body=body, headers=fwd_headers)
            resp = conn.getresponse()
            data = resp.read()
            status_line = f"{resp.status} {resp.reason}"
            hop = {
                "transfer-encoding", "connection", "content-length", "keep-alive",
                "proxy-authenticate", "proxy-authorization", "te", "trailers", "upgrade",
            }
            resp_headers = [(hk, hv) for hk, hv in resp.getheaders() if hk.lower() not in hop]
            resp_headers.append(("Content-Length", str(len(data))))
            conn.close()
        except Exception:
            start_response("503 Service Unavailable", [("Content-Type", "application/json")])
            return [b'{"error":"realtime_unavailable"}']
        start_response(status_line, resp_headers)
        return [data]

    def _app(environ, start_response):
        path_info = environ.get("PATH_INFO", "")
        if path_info.startswith("/socket.io"):
            return _proxy_socketio(environ, start_response)
        target = None
        if path_info.startswith("/assets/frappe/node_modules/"):
            # Serve Frappe node_modules assets (e.g. ace.js for Code/HTML fields) directly from upstream/frappe/node_modules
            nm_root = ROOT / "upstream" / "frappe" / "node_modules"
            target = _safe_join(nm_root, path_info[len("/assets/frappe/node_modules/") :], [nm_root])
        elif path_info.startswith("/assets/"):
            target = _safe_join(assets_root, path_info[len("/assets/") :], assets_allowed_roots)
        elif path_info.startswith("/files/"):
            target = _safe_join(files_root, path_info[len("/files/") :])

        if target is not None:
            ctype, _ = mimetypes.guess_type(str(target))
            base_ctype = ctype or "application/octet-stream"
            if base_ctype.startswith("text/") or base_ctype in ("application/javascript", "application/json", "image/svg+xml"):
                if "charset=" not in base_ctype.lower():
                    base_ctype = f"{base_ctype}; charset=utf-8"
            fsize = target.stat().st_size
            cache_hdr = "no-cache, must-revalidate" if path_info.startswith("/assets/fwp_simple_ui/") else "public, max-age=3600"
            start_response(
                "200 OK",
                [
                    ("Content-Type", base_ctype),
                    ("Content-Length", str(fsize)),
                    ("Cache-Control", cache_hdr),
                ],
            )
            def _stream_file(fp: pathlib.Path):
                with fp.open("rb") as fh:
                    while True:
                        chunk = fh.read(65536)
                        if not chunk:
                            break
                        yield chunk
            return _stream_file(target)

        return wsgi_app(environ, start_response)  # type: ignore[operator]

    def _app_with_default_site(environ, start_response):
        environ["HTTP_X_FRAPPE_SITE_NAME"] = SITE_NAME
        return _app(environ, start_response)

    return _app_with_default_site


def serve_forever(bind_host: str, port: int) -> None:
    import frappe
    import frappe.app
    from waitress import serve

    from compatibility.win_runtime_shims import install_frappe_jinja_windows_shim

    install_frappe_jinja_windows_shim()
    os.chdir(SITES_DIR)
    app = _wrap_static_assets(frappe.app.application)
    print(f"Serving ERPNext ({SITE_NAME}) on http://{bind_host}:{port} via Waitress...", flush=True)
    serve(app, host=bind_host, port=port, threads=8)


def _try_repair_mariadb_aria(mbin: pathlib.Path) -> bool:
    """Auto-repair corrupted MariaDB Aria system logs after a sudden power cut/crash (never touches InnoDB ERPNext data)."""
    if IS_EXTERNAL_DB or not MARIADB_DATA.is_dir():
        return False
    aria_err = False
    for err_file in MARIADB_DATA.glob("*.err"):
        try:
            with err_file.open("rb") as fh:
                fh.seek(max(0, err_file.stat().st_size - 8192))
                tail = fh.read().decode("utf-8", errors="ignore").lower()
            if "aria recovery failed" in tail or "unknown storage engine 'aria'" in tail:
                aria_err = True
                break
        except OSError:
            continue
    if not aria_err:
        return False
    aria_chk = mbin / "aria_chk.exe"
    if not aria_chk.is_file():
        return False
    print("MARIADB_ARIA_RECOVERY: Repairing system tables after unexpected shutdown...", flush=True)
    for log_file in MARIADB_DATA.glob("aria_log*"):
        try:
            log_file.unlink(missing_ok=True)
        except OSError:
            pass
    mysql_dir = MARIADB_DATA / "mysql"
    if mysql_dir.is_dir():
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        for mai in mysql_dir.glob("*.MAI"):
            subprocess.run([str(aria_chk), "-r", "-o", str(mai)], capture_output=True, creationflags=flags, timeout=30)
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--init-only", action="store_true")
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()

    app_port = args.port if args.port > 0 else int(SETTINGS["app_port"])
    bind_host = get_bind_host(SETTINGS)

    mbin = find_mariadb_bin(ROOT)
    os.environ.update(build_python_env(ROOT, DATA_ROOT))
    root_pw = ensure_mariadb_datadir(mbin)
    ensure_sites_layout(app_port)
    sup = build_supervisor(include_workers=args.serve)
    try:
        try:
            sup.start_all()
        except RuntimeError as exc:
            if "mariadb" in str(exc).lower() and _try_repair_mariadb_aria(mbin):
                sup.stop_all()
                sup = build_supervisor(include_workers=args.serve)
                sup.start_all()
            else:
                raise
        mode_lbl = "External DB" if IS_EXTERNAL_DB else "Built-in DB"
        net_lbl = "Office Network" if bind_host == "0.0.0.0" else "This PC Only"
        print(f"SERVICES_UP: ERPNext ready ({mode_lbl} | {net_lbl})", flush=True)
        ensure_site_created(root_pw)
        if args.serve:
            serve_forever(bind_host, app_port)
    finally:
        if not IS_EXTERNAL_DB and any(s.name == "mariadb" and s.proc is not None for s in sup.services):
            subprocess.run(
                [str(mbin / "mariadb-admin.exe"), "-h", "127.0.0.1", "-P", str(DB_PORT), "-u", "root", f"-p{root_pw}", "shutdown"],
                capture_output=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        sup.stop_all()


if __name__ == "__main__":
    main()
