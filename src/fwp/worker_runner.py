"""Native Windows background worker runner for Frappe/ERPNext (portable)."""

from __future__ import annotations

import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from src.fwp.paths import bootstrap_sys_path, get_app_root, get_data_root

ROOT = bootstrap_sys_path(get_app_root())
DATA_ROOT = get_data_root(ROOT)

from compatibility.win_runtime_shims import install_windows_shims

install_windows_shims()

import frappe
from rq import Queue

from compatibility.win_rq_worker import FwpWindowsWorker

SITES_DIR = DATA_ROOT / "sites"
LOGS_DIR = DATA_ROOT / "logs"
DEFAULT_SITE = os.environ.get("FWP_SITE", "fwp.localhost")
_LOCK_FH = None


def _acquire_singleton_lock() -> bool:
    """Guarantee strictly ONE background worker process runs across all Windows sessions."""
    global _LOCK_FH
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    lock_path = LOGS_DIR / "worker.lock"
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
        print("WORKER_ALREADY_RUNNING: Exiting duplicate worker instance cleanly.", flush=True)
        return
    os.chdir(SITES_DIR)
    frappe.init(site=DEFAULT_SITE, sites_path=str(SITES_DIR))
    frappe.connect()

    from frappe.utils.background_jobs import get_redis_conn

    conn = get_redis_conn()
    queue_names = ["short", "default", "long"]
    queues = [Queue(q, connection=conn) for q in queue_names]
    print(f"WORKER_UP: FwpWindowsWorker listening on {queue_names}", flush=True)
    worker = FwpWindowsWorker(queues, connection=conn)
    worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
