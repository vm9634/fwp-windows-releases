"""Portable path resolver for FWP ERPNext for Windows.

Works identically from source checkout OR compiled/installed EXE (`FWP-ERPNext-Setup.exe`)
with zero hardcoded drive letters or user-specific paths.
"""

from __future__ import annotations

import os
import pathlib
import shutil
import sys


def get_app_root() -> pathlib.Path:
    """Directory containing `src/`, `compatibility/`, `upstream/`, and `runtime/`."""
    env_root = os.environ.get("FWP_APP_ROOT")
    if env_root:
        return pathlib.Path(env_root).resolve()
    if getattr(sys, "frozen", False):
        return pathlib.Path(sys.executable).resolve().parent
    return pathlib.Path(__file__).resolve().parents[2]


def _is_writable_dir(path: pathlib.Path) -> bool:
    try:
        import threading

        path.mkdir(parents=True, exist_ok=True)
        probe = path / f".fwp_write_probe_{os.getpid()}_{threading.get_ident()}"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def get_data_root(app_root: pathlib.Path | None = None) -> pathlib.Path:
    """Writable location for `sites/`, `logs/`, `backups/`, and `mariadb-data/`.

    Priority:
    1. `FWP_DATA_ROOT` env var (explicit override)
    2. `{app_root}\\data_root.txt` (chosen by user during Setup wizard)
    3. `app_root` when writable (portable/dev mode)
    4. `%LOCALAPPDATA%\\FWP-ERPNext` fallback for read-only Program Files installs
    """
    root = app_root or get_app_root()
    env_data = os.environ.get("FWP_DATA_ROOT")
    if env_data:
        return pathlib.Path(env_data).resolve()
    cfg_file = root / "data_root.txt"
    if cfg_file.is_file():
        chosen = cfg_file.read_text(encoding="utf-8-sig").strip()
        if chosen:
            data = pathlib.Path(chosen).resolve()
            if _is_writable_dir(data):
                return data
    if _is_writable_dir(root):
        return root
    local_app = os.environ.get("LOCALAPPDATA") or str(pathlib.Path.home() / "AppData" / "Local")
    data = pathlib.Path(local_app) / "FWP-ERPNext"
    data.mkdir(parents=True, exist_ok=True)
    return data


def _read_path_override(app_root: pathlib.Path, filename: str, env_var: str, fallback: pathlib.Path) -> pathlib.Path:
    env_val = os.environ.get(env_var)
    if env_val:
        p = pathlib.Path(env_val).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p
    cfg = app_root / filename
    if cfg.is_file():
        chosen = cfg.read_text(encoding="utf-8-sig").strip()
        if chosen:
            p = pathlib.Path(chosen).resolve()
            if _is_writable_dir(p):
                return p
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def get_backups_root(app_root: pathlib.Path | None = None, data_root: pathlib.Path | None = None) -> pathlib.Path:
    """Writable folder for backups (supports custom `backups_root.txt` chosen at install time)."""
    root = app_root or get_app_root()
    data = data_root or get_data_root(root)
    return _read_path_override(root, "backups_root.txt", "FWP_BACKUPS_ROOT", data / "backups")


def get_logs_root(app_root: pathlib.Path | None = None, data_root: pathlib.Path | None = None) -> pathlib.Path:
    """Writable folder for logs (supports custom `logs_root.txt` chosen at install time)."""
    root = app_root or get_app_root()
    data = data_root or get_data_root(root)
    return _read_path_override(root, "logs_root.txt", "FWP_LOGS_ROOT", data / "logs")


def find_python_exe(app_root: pathlib.Path | None = None) -> pathlib.Path:
    root = app_root or get_app_root()
    for rel in (
        pathlib.Path("runtime/python/python.exe"),
        pathlib.Path("runtime/venv311/Scripts/python.exe"),
    ):
        cand = root / rel
        if cand.is_file():
            return cand
    found = shutil.which("python")
    if found:
        return pathlib.Path(found)
    raise FileNotFoundError("Embedded Python runtime not found.")


def find_site_packages(app_root: pathlib.Path | None = None) -> pathlib.Path | None:
    root = app_root or get_app_root()
    for rel in (
        pathlib.Path("runtime/site-packages"),
        pathlib.Path("runtime/venv311/Lib/site-packages"),
    ):
        cand = root / rel
        if cand.is_dir():
            return cand
    return None


def find_mariadb_bin(app_root: pathlib.Path | None = None) -> pathlib.Path:
    root = app_root or get_app_root()
    for p in (root / "runtime" / "mariadb").rglob("mariadbd.exe"):
        return p.parent
    raise FileNotFoundError("Database runtime (mariadbd.exe) not found.")


def find_redis_exe(app_root: pathlib.Path | None = None) -> pathlib.Path:
    root = app_root or get_app_root()
    for p in (root / "runtime" / "redis8").rglob("redis-server.exe"):
        return p
    raise FileNotFoundError("Cache/queue runtime (redis-server.exe) not found.")


def find_node_exe(app_root: pathlib.Path | None = None) -> str:
    root = app_root or get_app_root()
    bundled = root / "runtime" / "node" / "node.exe"
    if bundled.is_file():
        return str(bundled)
    return shutil.which("node") or "node"


def build_python_env(app_root: pathlib.Path | None = None, data_root: pathlib.Path | None = None) -> dict[str, str]:
    """Build portable PYTHONPATH/PATH env for child Python/Node processes (zero hardcoded paths)."""
    root = app_root or get_app_root()
    data = data_root or get_data_root(root)
    env = dict(os.environ)
    env["FWP_APP_ROOT"] = str(root)
    env["FWP_DATA_ROOT"] = str(data)
    env["FRAPPE_BENCH_ROOT"] = str(data)

    py_paths: list[str] = [
        str(root),
        str(root / "upstream" / "frappe"),
        str(root / "upstream" / "erpnext"),
    ]
    for extra in (
        root / "upstream" / "india_compliance",
        root / "upstream" / "hrms",
        root / "upstream" / "exim",
        root / "upstream" / "payments",
        root / "upstream" / "lending",
        root / "fwp_simple_ui",
    ):
        if extra.is_dir():
            py_paths.append(str(extra))
    sp = find_site_packages(root)
    if sp is not None:
        py_paths.append(str(sp))
    existing = env.get("PYTHONPATH", "")
    if existing:
        py_paths.append(existing)
    env["PYTHONPATH"] = os.pathsep.join(py_paths)

    path_parts: list[str] = []
    try:
        path_parts.append(str(find_mariadb_bin(root)))
    except FileNotFoundError:
        pass
    node_dir = root / "runtime" / "node"
    if node_dir.is_dir():
        path_parts.append(str(node_dir))
    if path_parts:
        env["PATH"] = os.pathsep.join(path_parts) + os.pathsep + env.get("PATH", "")
    return env


def bootstrap_sys_path(app_root: pathlib.Path | None = None) -> pathlib.Path:
    """Inject portable repo/upstream/site-packages paths into `sys.path`."""
    root = app_root or get_app_root()
    candidates: list[pathlib.Path] = [
        root,
        root / "upstream" / "frappe",
        root / "upstream" / "erpnext",
    ]
    for extra in (
        root / "upstream" / "india_compliance",
        root / "upstream" / "hrms",
        root / "upstream" / "exim",
        root / "upstream" / "payments",
        root / "upstream" / "lending",
        root / "fwp_simple_ui",
    ):
        if extra.is_dir():
            candidates.append(extra)
    sp = find_site_packages(root)
    if sp is not None:
        candidates.append(sp)
    for p in reversed(candidates):
        s = str(p)
        if s not in sys.path:
            sys.path.insert(0, s)
    return root

