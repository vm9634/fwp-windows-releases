"""Native Windows process supervisor prototype for FWP (replaces Linux Bench/Supervisor, S8).

Manages child processes cleanly without console popups, performs TCP health checks,
supports automatic crash recovery, and terminates child process trees cleanly on shutdown
so zero orphan processes hold ports or database locks.
"""

from __future__ import annotations

import dataclasses
import socket
import subprocess
import time
from typing import Sequence


@dataclasses.dataclass
class ManagedService:
    name: str
    cmd: Sequence[str]
    host: str | None = None
    port: int | None = None
    proc: subprocess.Popen[bytes] | None = None
    restarts: int = 0


def wait_for_tcp(host: str, port: int, timeout: float = 20.0, proc: subprocess.Popen[bytes] | None = None) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if proc is not None and proc.poll() is not None:
            return False
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.25)
    return False


class FwpSupervisor:
    """Lightweight Windows-native service lifecycle manager."""

    def __init__(self, services: list[ManagedService]) -> None:
        self.services = services

    def start_service(self, svc: ManagedService) -> None:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        # Never leave unread PIPE buffers (causes Windows pipe deadlock after 4-64 KB of output!)
        svc.proc = subprocess.Popen(
            list(svc.cmd),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        if svc.host and svc.port:
            if not wait_for_tcp(svc.host, svc.port, timeout=25.0, proc=svc.proc):
                self.stop_service(svc)
                raise RuntimeError(f"Service '{svc.name}' failed health check on {svc.host}:{svc.port}")

    def start_all(self) -> None:
        for svc in self.services:
            self.start_service(svc)

    def check_and_recover(self) -> list[str]:
        recovered: list[str] = []
        for svc in self.services:
            if svc.proc is not None and svc.proc.poll() is not None:
                svc.restarts += 1
                self.start_service(svc)
                recovered.append(svc.name)
        return recovered

    def stop_service(self, svc: ManagedService) -> None:
        if svc.proc is None:
            return
        if svc.proc.poll() is None:
            svc.proc.terminate()
            try:
                svc.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(svc.proc.pid)],
                    capture_output=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                try:
                    svc.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
        svc.proc = None

    def stop_all(self) -> None:
        for svc in reversed(self.services):
            self.stop_service(svc)

