"""Live Spike S8 test: FwpSupervisor start -> crash auto-recovery -> zero-orphan stop."""

from __future__ import annotations

import pathlib
import socket
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.fwp.launcher import FwpSupervisor, ManagedService

HOST, PORT = "127.0.0.1", 16381


def is_port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def main() -> None:
    redis_exe = next((ROOT / "runtime" / "redis8").rglob("redis-server.exe"))
    svc = ManagedService(
        name="redis-cache",
        cmd=[str(redis_exe), "--port", str(PORT), "--bind", HOST, "--save", "", "--appendonly", "no"],
        host=HOST,
        port=PORT,
    )
    sup = FwpSupervisor([svc])
    try:
        sup.start_all()
        assert is_port_open(HOST, PORT)
        pid1 = svc.proc.pid
        print(f"PASS S8.1: Started managed service 'redis-cache' (PID {pid1}, no console popup)")

        # Simulate unexpected crash
        subprocess.run(["taskkill", "/F", "/PID", str(pid1)], capture_output=True)
        svc.proc.wait(timeout=5)
        recovered = sup.check_and_recover()
        assert recovered == ["redis-cache"] and svc.restarts == 1 and is_port_open(HOST, PORT)
        print(f"PASS S8.2: Auto-recovered crashed service (new PID {svc.proc.pid}, restarts={svc.restarts})")
    finally:
        sup.stop_all()

    assert not is_port_open(HOST, PORT), "Orphan process still holding port!"
    print("PASS S8.3: Clean shutdown — zero orphan processes holding port")
    print("ALL S8 LIVE CHECKS PASSED")


if __name__ == "__main__":
    main()

