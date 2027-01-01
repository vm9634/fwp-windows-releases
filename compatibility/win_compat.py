"""Minimal Windows compatibility adapters for Frappe Windows Platform (FWP).

Addresses verified Linux-only assumptions from docs/development/LINUX_ASSUMPTIONS.md
without modifying upstream Frappe or ERPNext source files.
"""

from __future__ import annotations

import faulthandler
import gzip
import os
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any


def is_windows(platform: str | None = None) -> bool:
    return (platform or sys.platform) == "win32"


def safe_register_faulthandler(sig_name: str, file_obj: Any = None) -> bool:
    """LA-07: Register faulthandler only when the OS exposes the signal."""
    sig = getattr(signal, sig_name, None)
    if sig is None:
        return False
    kwargs = {"file": file_obj} if file_obj is not None else {}
    faulthandler.register(sig, **kwargs)
    return True


def get_process_rss_kb() -> int:
    """LA-06: Cross-platform fallback replacing POSIX-only `resource.getrusage`."""
    try:
        res_mod = __import__("resource")
        return int(res_mod.getrusage(res_mod.RUSAGE_SELF).ru_maxrss)
    except ImportError:
        pass
    try:
        import psutil  # type: ignore

        return int(psutil.Process().memory_info().rss // 1024)
    except Exception:
        return 0


def safe_popen_kwargs(kwargs: dict[str, Any], *, low_priority: bool = False, platform: str | None = None) -> dict[str, Any]:
    """LA-05: Remove POSIX-only preexec_fn on Windows and apply creationflags instead."""
    out = dict(kwargs)
    if is_windows(platform):
        out.pop("preexec_fn", None)
        if low_priority:
            below_normal = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0x00004000)
            out["creationflags"] = int(out.get("creationflags", 0)) | below_normal
    return out


def make_temp_cookiejar_path(token: str, base_dir: str | Path | None = None) -> Path:
    """LA-08: Replace hardcoded /tmp/<hash>.jar with OS-native temp directory."""
    safe_token = "".join(ch for ch in token if ch.isalnum() or ch in ("-", "_")) or "session"
    root = Path(base_dir) if base_dir is not None else Path(tempfile.gettempdir())
    return root / f"fwp-{safe_token}.jar"


def create_tar_gz_archive(source_path: str | Path, dest_archive: str | Path) -> Path:
    """LA-04: Pure-Python tar.gz archive replacing bash `set -o pipefail; tar | gzip`."""
    src = Path(source_path)
    dst = Path(dest_archive)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + f".tmp.{os.getpid()}")
    try:
        with open(tmp, "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode="w|") as tf:
                    tf.add(src, arcname=src.name)
        os.replace(tmp, dst)
    except Exception:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise
    return dst


def extract_tar_gz_archive(archive_path: str | Path, dest_dir: str | Path) -> Path:
    """LA-04: Safe pure-Python tar.gz extraction with path-traversal guard."""
    dst = Path(dest_dir).resolve()
    dst.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, mode="r:gz") as tf:
        for member in tf.getmembers():
            target = (dst / member.name).resolve()
            if not str(target).startswith(str(dst) + os.sep) and target != dst:
                raise ValueError(f"Unsafe archive member path: {member.name}")
        tf.extractall(path=dst, filter="data")
    return dst


def safe_link_or_copy(target: str | Path, link_name: str | Path, *, force_copy: bool = False) -> str:
    """LA-10: Create symlink when permitted; fall back cleanly to copy on non-admin Windows."""
    src = Path(target)
    dst = Path(link_name)
    if dst.exists() or dst.is_symlink():
        import stat as _stat

        is_junction = False
        try:
            is_junction = bool(os.lstat(dst).st_file_attributes & _stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except (OSError, AttributeError):
            pass
        if is_junction or dst.is_symlink():
            try:
                os.rmdir(dst)
            except OSError:
                dst.unlink(missing_ok=True)
        elif dst.is_dir():
            shutil.rmtree(dst)
        else:
            dst.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)

    if not force_copy:
        try:
            os.symlink(src, dst, target_is_directory=src.is_dir())
            return "symlink"
        except OSError:
            pass

    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)
    return "copy"


def ensure_tcp_db_config(conf: dict[str, Any], *, platform: str | None = None) -> dict[str, Any]:
    """LA-11: Strip unix_socket and enforce TCP loopback on Windows."""
    out = dict(conf)
    if is_windows(platform):
        out.pop("unix_socket", None)
        out.pop("db_socket", None)
        out.setdefault("db_host", "127.0.0.1")
        out.setdefault("db_port", 3306)
    return out


def find_mariadb_dump(bundled_bin_dir: str | Path | None = None) -> str | None:
    """LA-12: Locate mariadb-dump/mysqldump in bundled Windows directory before PATH."""
    candidates = ["mariadb-dump.exe", "mysqldump.exe", "mariadb-dump", "mysqldump"]
    if bundled_bin_dir is not None:
        bdir = Path(bundled_bin_dir)
        for name in candidates:
            p = bdir / name
            if p.is_file():
                return str(p)
    for name in ("mariadb-dump", "mysqldump"):
        hit = shutil.which(name)
        if hit:
            return hit
    return None

