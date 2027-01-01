"""Live Spike S2 & S3 contract test: Microsoft Garnet + Redis-py + rq SimpleWorker on Windows."""

from __future__ import annotations

import os
import pathlib
import socket
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import redis
from rq import Queue
from rq.job import Job

from compatibility.win_rq_worker import FwpWindowsWorker
from tests.smoke.s3_jobs import sample_add, sample_fail

HOST = "127.0.0.1"
PORT = 16379


def wait_port(host: str, port: int, timeout: float = 15.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection((host, port), timeout=1):
                return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError(f"Service did not open {host}:{port} within {timeout}s")


def main() -> None:
    garnet_exe = ROOT / "runtime" / "garnet" / "net10.0" / "GarnetServer.exe"
    if not garnet_exe.is_file():
        hits = list((ROOT / "runtime" / "garnet").rglob("GarnetServer.exe"))
        if not hits:
            raise FileNotFoundError(f"GarnetServer.exe not found under {ROOT / 'runtime' / 'garnet'}")
        garnet_exe = hits[0]

    proc = subprocess.Popen(
        [str(garnet_exe), "--port", str(PORT), "--bind", HOST, "--lua"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        wait_port(HOST, PORT, timeout=20.0)
        r = redis.Redis(host=HOST, port=PORT, db=0)

        # S2.1 PING / SET / GET / TTL
        assert r.ping() is True
        r.set("fwp:k", "नमस्ते-₹100", ex=30)
        assert r.get("fwp:k").decode("utf-8") == "नमस्ते-₹100"
        assert 1 <= r.ttl("fwp:k") <= 30
        print("PASS S2.1: PING / SET / GET / UTF-8 / EXPIRE / TTL")

        # S2.2 Hash operations (Frappe cache)
        r.hset("fwp:h", mapping={"user": "admin", "role": "System Manager"})
        assert r.hget("fwp:h", "role").decode("utf-8") == "System Manager"
        print("PASS S2.2: HSET / HGET")

        # S2.3 List / Queue push-pop
        r.delete("fwp:q")
        r.lpush("fwp:q", "item1")
        popped = r.brpop("fwp:q", timeout=2)
        assert popped and popped[1] == b"item1"
        print("PASS S2.3: LPUSH / BRPOP")

        # S2.4 Pub/Sub (Socket.IO realtime contract)
        ps = r.pubsub()
        ps.subscribe("fwp:events")
        time.sleep(0.2)
        # Drain subscribe ack
        ps.get_message(timeout=1)
        r.publish("fwp:events", '{"event":"doc_update"}')
        msg = None
        for _ in range(10):
            m = ps.get_message(timeout=0.5)
            if m and m["type"] == "message":
                msg = m
                break
        assert msg and b"doc_update" in msg["data"], f"PubSub failed: {msg}"
        ps.close()
        print("PASS S2.4: PUBLISH / SUBSCRIBE")

        # S2.5 Lua script check (required by rq)
        lua_val = r.eval("return tonumber(ARGV[1]) + 40", 0, 2)
        assert lua_val == 42, f"Lua eval returned {lua_val}"
        print("PASS S2.5: Lua EVAL")

        # S3.1 Real rq non-fork SimpleWorker job execution + failure tracking
        r_bin = redis.Redis(host=HOST, port=PORT, db=0)
        q = Queue("fwp_test", connection=r_bin)
        job_ok = q.enqueue(sample_add, 19, 23)
        job_fail = q.enqueue(sample_fail)
        w = FwpWindowsWorker([q], connection=r_bin)
        w.work(burst=True)

        j1 = Job.fetch(job_ok.id, connection=r_bin)
        j2 = Job.fetch(job_fail.id, connection=r_bin)
        assert j1.get_status() == "finished" and j1.result == 42, f"j1={j1.get_status()} res={j1.result}"
        assert j2.get_status() == "failed", f"j2={j2.get_status()}"
        print("PASS S3.1: rq non-fork FwpWindowsWorker (finished=42, failed captured)")

        print("ALL S2 + S3 LIVE CHECKS PASSED")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
