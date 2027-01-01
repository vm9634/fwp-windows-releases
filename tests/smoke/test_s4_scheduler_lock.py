"""Live Spike S4 test: Two-process singleton scheduler lock + hard-kill recovery on Windows."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import time


LOCK_HOLDER = r"""
import sys, time
from filelock import FileLock
lock = FileLock(sys.argv[1])
lock.acquire(blocking=False)
print("LOCKED", flush=True)
time.sleep(30)
"""

LOCK_PROBE = r"""
import sys
from filelock import FileLock, Timeout
lock = FileLock(sys.argv[1])
try:
    lock.acquire(blocking=False)
    lock.release()
    print("ACQUIRED")
except Timeout:
    print("BLOCKED")
"""


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="fwp s4 ") as td:
        lock_file = str(pathlib.Path(td) / "scheduler.lock")
        holder = subprocess.Popen(
            [sys.executable, "-c", LOCK_HOLDER, lock_file],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            line = holder.stdout.readline().strip()
            assert line == "LOCKED", f"Expected LOCKED, got {line!r}"

            # Second process must be BLOCKED while holder is alive
            probe1 = subprocess.run(
                [sys.executable, "-c", LOCK_PROBE, lock_file],
                capture_output=True,
                text=True,
                check=True,
            )
            assert probe1.stdout.strip() == "BLOCKED", f"Expected BLOCKED, got {probe1.stdout!r}"
            print("PASS S4.1: Concurrent second scheduler blocked cleanly")

            # Hard-kill lock holder (simulates crash / power loss)
            subprocess.run(["taskkill", "/F", "/PID", str(holder.pid)], capture_output=True)
            holder.wait(timeout=5)
            time.sleep(0.3)

            # Fresh scheduler must immediately re-acquire lock
            probe2 = subprocess.run(
                [sys.executable, "-c", LOCK_PROBE, lock_file],
                capture_output=True,
                text=True,
                check=True,
            )
            assert probe2.stdout.strip() == "ACQUIRED", f"Expected ACQUIRED after crash, got {probe2.stdout!r}"
            print("PASS S4.2: Immediate lock recovery after hard kill (taskkill /F)")
            print("ALL S4 LIVE CHECKS PASSED")
        finally:
            if holder.poll() is None:
                holder.kill()


if __name__ == "__main__":
    main()

