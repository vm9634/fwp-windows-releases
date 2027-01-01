"""Native Windows singleton scheduler runner for Frappe/ERPNext (portable)."""

from __future__ import annotations

import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from src.fwp.paths import bootstrap_sys_path, get_app_root, get_data_root

ROOT = bootstrap_sys_path(get_app_root())
DATA_ROOT = get_data_root(ROOT)

from compatibility.win_runtime_shims import install_windows_shims

install_windows_shims()

from frappe.utils.scheduler import enqueue_events_for_all_sites

SITES_DIR = DATA_ROOT / "sites"
LOGS_DIR = DATA_ROOT / "logs"
TICK_SECONDS = int(os.environ.get("FWP_SCHEDULER_TICK", "60"))
_LOCK_FH = None


def _acquire_singleton_lock() -> bool:
    """Guarantee strictly ONE scheduler process runs across all Windows sessions."""
    global _LOCK_FH
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    lock_path = LOGS_DIR / "scheduler.lock"
    fh = open(lock_path, "a+b")
    try:
        fh.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fh.seek(0)
        fh.truncate()
        fh.write(str(os.getpid()).encode("ascii"))
        fh.flush()
        _LOCK_FH = fh
        return True
    except OSError:
        fh.close()
        return False


def main() -> None:
    if not _acquire_singleton_lock():
        print("SCHEDULER_ALREADY_RUNNING: Exiting duplicate scheduler instance cleanly.", flush=True)
        return
    os.chdir(SITES_DIR)
    print(f"SCHEDULER_UP: Singleton scheduler tick every {TICK_SECONDS}s", flush=True)
    while True:
        try:
            enqueue_events_for_all_sites()
        except Exception as exc:
            print(f"SCHEDULER_WARN: {exc}", flush=True)
        time.sleep(TICK_SECONDS)


if __name__ == "__main__":
    main()
