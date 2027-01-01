"""Live Spike S2 & S3 contract test: Native Windows Redis 8 + redis-py + rq==1.15.1 FwpWindowsWorker."""

from __future__ import annotations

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
PORT = 16380


def find_redis_server() -> pathlib.Path:
    for p in (ROOT / "runtime" / "redis8").rglob("redis-server.exe"):
        return p
    raise FileNotFoundError("redis-server.exe not found under runtime/redis8/")


def wait_port(host: str, port: int, timeout: float = 15.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection((host, port), timeout=1):
                return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError(f"Redis did not open {host}:{port} within {timeout}s")


def main() -> None:
    redis_exe = find_redis_server()
    proc = subprocess.Popen(
        [str(redis_exe), "--port", str(PORT), "--bind", HOST, "--save", "", "--appendonly", "no"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        wait_port(HOST, PORT)
        r = redis.Redis(host=HOST, port=PORT, db=0)
        assert r.ping() is True
        ver = r.info()["redis_version"]

        r.set("fwp:k", "नमस्ते-₹100", ex=30)
        assert r.get("fwp:k").decode("utf-8") == "नमस्ते-₹100"
        assert 1 <= r.ttl("fwp:k") <= 30
        print(f"PASS S2.1 (Redis {ver}): PING / SET / GET / UTF-8 / EXPIRE / TTL")

        r.hset("fwp:h", mapping={"user": "admin", "role": "System Manager"})
        assert r.hget("fwp:h", "role").decode("utf-8") == "System Manager"
        print("PASS S2.2: HSET / HGET")

        r.delete("fwp:q")
        r.lpush("fwp:q", "item1")
        popped = r.brpop("fwp:q", timeout=2)
        assert popped and popped[1] == b"item1"
        print("PASS S2.3: LPUSH / BRPOP")

        ps = r.pubsub()
        ps.subscribe("fwp:events")
        time.sleep(0.2)
        ps.get_message(timeout=1)
        r.publish("fwp:events", '{"event":"doc_update"}')
        msg = None
        for _ in range(10):
            m = ps.get_message(timeout=0.5)
            if m and m["type"] == "message":
                msg = m
                break
        assert msg and b"doc_update" in msg["data"]
        ps.close()
        print("PASS S2.4: PUBLISH / SUBSCRIBE")

        assert r.eval("return tonumber(ARGV[1]) + 40", 0, 2) == 42
        print("PASS S2.5: Lua EVAL")

        sid = r.xadd("fwp:stream", {"ok": "1"})
        sr = r.xrevrange("fwp:stream", "+", "-", count=1)
        assert sid and sr and sr[0][1][b"ok"] == b"1"
        print("PASS S2.6: Redis Streams (XADD / XREVRANGE)")

        q = Queue("fwp_test", connection=r)
        job_ok = q.enqueue(sample_add, 19, 23)
        job_fail = q.enqueue(sample_fail)
        w = FwpWindowsWorker([q], connection=r)
        w.work(burst=True)

        j1 = Job.fetch(job_ok.id, connection=r)
        j2 = Job.fetch(job_fail.id, connection=r)
        assert j1.get_status() == "finished" and j1.result == 42
        assert j2.get_status() == "failed"
        print("PASS S3.1: rq==1.15.1 FwpWindowsWorker (finished=42, failed captured)")
        print("ALL S2 + S3 LIVE CHECKS PASSED ON REDIS 8 WINDOWS X64")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()

