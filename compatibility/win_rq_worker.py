"""Windows non-fork RQ worker adapter for FWP (Spike S3, LA-02).

Upstream Frappe uses `rq.Worker` (POSIX os.fork) and `UnixSignalDeathPenalty`
(SIGALRM). This narrow adapter provides a thread-timer death penalty and runs
`rq.SimpleWorker` cleanly on native Windows without touching upstream source.
"""

from __future__ import annotations

import ctypes
import sys
import threading
from typing import Any

from rq.timeouts import BaseDeathPenalty, JobTimeoutException
from rq.worker import SimpleWorker


class WindowsTimerDeathPenalty(BaseDeathPenalty):
    """Per-job timeout guard replacing SIGALRM on native Windows without killing the worker loop."""

    def __init__(self, timeout: int, exception: type[BaseException] = JobTimeoutException, **kwargs: Any) -> None:
        super().__init__(timeout, exception, **kwargs)
        self._timer: threading.Timer | None = None
        self._lock = threading.Lock()
        self._active = False
        self._main_tid = threading.get_ident()

    def _timeout_handler(self) -> None:
        with self._lock:
            if not self._active:
                return
            self._active = False
        # Inject JobTimeoutException ONLY into the executing worker thread (never KeyboardInterrupt!)
        exc_type = ctypes.py_object(self._exception)
        ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(self._main_tid), exc_type)

    def setup_death_penalty(self) -> None:
        if self._timeout and self._timeout > 0:
            with self._lock:
                self._active = True
                self._timer = threading.Timer(self._timeout, self._timeout_handler)
                self._timer.daemon = True
                self._timer.start()

    def cancel_death_penalty(self) -> None:
        with self._lock:
            self._active = False
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None

    def handle_death_penalty(self) -> None:
        raise self._exception(f"Job exceeded timeout of {self._timeout}s on Windows worker")


class _GarnetClientListShim:
    """Thin proxy ensuring Redis `CLIENT LIST` entries always contain `name` (RQ 1.15.1 compat)."""

    def __init__(self, conn: Any) -> None:
        self._conn = conn

    def client_list(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        entries = self._conn.client_list(*args, **kwargs)
        for item in entries:
            if isinstance(item, dict):
                item.setdefault("name", "")
        return entries

    def __getattr__(self, name: str) -> Any:
        return getattr(self._conn, name)


class FwpWindowsWorker(SimpleWorker):
    """Non-fork RQ worker safe on native Windows (`win32`) and Garnet."""

    death_penalty_class = WindowsTimerDeathPenalty if sys.platform == "win32" else SimpleWorker.death_penalty_class

    def __init__(self, queues: Any, *args: Any, connection: Any = None, **kwargs: Any) -> None:
        if connection is not None:
            connection = _GarnetClientListShim(connection)
        super().__init__(queues, *args, connection=connection, **kwargs)
