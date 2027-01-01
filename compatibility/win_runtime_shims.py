"""Process-level Windows compatibility shims for running untouched Frappe/ERPNext (M3).

Call `install_windows_shims()` BEFORE importing `frappe` or `erpnext`.
Keeps upstream source trees 100% unmodified while bridging POSIX-only calls:
- LA-05: strips `preexec_fn` in `subprocess.Popen` on Windows
- LA-06: provides minimal `resource` shim backed by `psutil` RSS
- LA-07: ignores unavailable POSIX signals in `faulthandler.register`
- LA-10: falls back from `os.symlink` to copy/junction when unprivileged on Windows
"""

from __future__ import annotations

import faulthandler
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

_INSTALLED = False


def install_windows_shims() -> dict[str, bool]:
    """Install minimal process-local shims on `win32`. Idempotent."""
    global _INSTALLED
    applied = {"resource": False, "popen": False, "symlink": False, "faulthandler": False}
    if sys.platform != "win32" or _INSTALLED:
        return applied

    # LA-06: Minimal `resource` module shim for `prepared_report.py`
    if "resource" not in sys.modules:
        res_mod = types.ModuleType("resource")
        res_mod.RUSAGE_SELF = 0  # type: ignore[attr-defined]
        res_mod.RUSAGE_CHILDREN = -1  # type: ignore[attr-defined]

        def _getrusage(_who: int) -> types.SimpleNamespace:
            rss_kb = 0
            try:
                import psutil  # type: ignore

                rss_kb = int(psutil.Process().memory_info().rss // 1024)
            except Exception:
                pass
            return types.SimpleNamespace(ru_maxrss=rss_kb)

        res_mod.getrusage = _getrusage  # type: ignore[attr-defined]
        sys.modules["resource"] = res_mod
        applied["resource"] = True

    # LA-07: Guard `faulthandler.register` and missing `signal.SIGUSR1`/`SIGALRM` attrs on Windows
    import signal

    for _sig_name, _fallback in (("SIGUSR1", 10), ("SIGALRM", 14)):
        if not hasattr(signal, _sig_name):
            setattr(signal, _sig_name, _fallback)
    orig_fh_reg = getattr(faulthandler, "register", None)
    if orig_fh_reg is None:
        faulthandler.register = lambda *args, **kwargs: None  # type: ignore[attr-defined]
    else:
        def _safe_fh_register(signum: int, *args: Any, **kwargs: Any) -> Any:
            try:
                return orig_fh_reg(signum, *args, **kwargs)
            except (ValueError, OSError, AttributeError):
                return None

        faulthandler.register = _safe_fh_register  # type: ignore[assignment]
    applied["faulthandler"] = True

    # LA-05: Strip POSIX-only `preexec_fn` and `/bin/bash` executable in `subprocess.Popen` on Windows
    orig_popen_init = subprocess.Popen.__init__

    def _safe_popen_init(self: subprocess.Popen[Any], *args: Any, **kwargs: Any) -> None:
        if "preexec_fn" in kwargs:
            kwargs.pop("preexec_fn")
            below_normal = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0x00004000)
            kwargs["creationflags"] = int(kwargs.get("creationflags", 0)) | below_normal
        exe = kwargs.get("executable")
        if isinstance(exe, str) and exe in ("/bin/bash", "/bin/sh"):
            kwargs.pop("executable", None)
        orig_popen_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = _safe_popen_init  # type: ignore[method-assign]
    applied["popen"] = True

    # LA-10: `os.symlink` fallback to copy when Windows denies symlink privilege (WinError 1314)
    orig_symlink = os.symlink

    def _safe_symlink(src: Any, dst: Any, target_is_directory: bool = False, *, dir_fd: Any = None) -> None:
        try:
            orig_symlink(src, dst, target_is_directory=target_is_directory, dir_fd=dir_fd)
        except OSError:
            s = Path(src)
            d = Path(dst)
            if not s.is_absolute():
                s = (d.parent / s).resolve()
            if d.exists() or d.is_symlink():
                import stat as _stat

                is_junction = False
                try:
                    is_junction = bool(os.lstat(d).st_file_attributes & _stat.FILE_ATTRIBUTE_REPARSE_POINT)
                except (OSError, AttributeError):
                    pass
                if is_junction or d.is_symlink():
                    try:
                        os.rmdir(d)
                    except OSError:
                        d.unlink(missing_ok=True)
                elif d.is_dir():
                    shutil.rmtree(d)
                else:
                    d.unlink()
            d.parent.mkdir(parents=True, exist_ok=True)
            if s.is_dir():
                shutil.copytree(s, d)
            else:
                shutil.copy2(s, d)

    os.symlink = _safe_symlink  # type: ignore[assignment]
    applied["symlink"] = True

    # Windows multi-process log rollover guard: RotatingFileHandler.rotate() raises
    # PermissionError [WinError 32] when another worker/scheduler process shares the log file.
    import logging.handlers

    orig_do_rollover = logging.handlers.RotatingFileHandler.doRollover

    def _safe_do_rollover(self: logging.handlers.RotatingFileHandler) -> None:
        try:
            orig_do_rollover(self)
        except OSError as exc:
            # Swallow Windows file-sharing locks (WinError 32/33) only; re-raise disk-full errors
            if getattr(exc, "winerror", None) not in (5, 32, 33) and exc.errno not in (13, 16):
                raise
            if self.stream is None:
                try:
                    self.stream = self._open()
                except OSError:
                    pass

    logging.handlers.RotatingFileHandler.doRollover = _safe_do_rollover  # type: ignore[method-assign]
    applied["log_rollover"] = True

    _INSTALLED = True
    return applied


def install_frappe_db_restore_shim() -> bool:
    """Replace bash/sed/gzip DB restore pipeline with pure-Python + mariadb.exe stdin on win32."""
    if sys.platform != "win32":
        return False
    import gzip
    import re

    import frappe
    from frappe.database import db_manager as _dbm
    from frappe.database import get_command

    sandbox_re = re.compile(rb"/\*M?\{0,1\}!999999\\- enable the sandbox mode \*/|/\*M?!999999\\- enable the sandbox mode \*/")
    definer_re = re.compile(rb"/\*![0-9]* DEFINER=[^ ]* SQL SECURITY DEFINER \*/")

    def _win_restore_database(verbose: bool, target: str, source: str, user: str, password: str) -> None:
        bin_exe, args, bin_name = get_command(
            socket=None,
            host=frappe.conf.db_host,
            port=frappe.conf.db_port,
            user=user,
            password=password,
            db_name=target,
        )
        if not bin_exe:
            raise FileNotFoundError(f"{bin_name} not found in PATH")
        cmd = [bin_exe, *args]
        opener = gzip.open if source.endswith(".gz") else open
        import tempfile

        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        with tempfile.TemporaryFile() as out_f, tempfile.TemporaryFile() as err_f:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=out_f, stderr=err_f, creationflags=flags)
            assert proc.stdin is not None
            try:
                with opener(source, "rb") as src:
                    for line in src:
                        if sandbox_re.search(line):
                            continue
                        line = definer_re.sub(b"", line)
                        proc.stdin.write(line)
            except BrokenPipeError:
                pass
            finally:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
            rc = proc.wait()
            out_f.seek(0)
            err_f.seek(0)
            out = out_f.read()
            err = err_f.read()
        if rc != 0:
            raise RuntimeError(f"Database restore failed (rc={rc}): {err.decode('utf-8', 'replace')}")
        if verbose and out:
            print(out.decode("utf-8", "replace"), flush=True)
        frappe.cache.delete_keys("")

    _dbm.DbManager.restore_database = staticmethod(_win_restore_database)  # type: ignore[assignment]
    return True


def install_frappe_jinja_windows_shim() -> bool:
    """LA-16: Normalize Windows backslashes in Jinja2 template paths (`www\\login.html` -> `www/login.html`)."""
    if sys.platform != "win32":
        return False
    import frappe

    orig_get_jloader = frappe.get_jloader

    def _win_get_jloader():
        loader = orig_get_jloader()
        if not getattr(loader, "_fwp_win_patched", False):
            orig_get_source = loader.get_source

            def _win_get_source(environment, template):
                if isinstance(template, str):
                    template = template.replace("\\", "/")
                return orig_get_source(environment, template)

            loader.get_source = _win_get_source
            loader._fwp_win_patched = True
        return loader

    frappe.get_jloader = _win_get_jloader
    return True

