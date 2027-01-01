"""Live Spike S1 test: Native Windows Waitress WSGI server replacing gunicorn (LA-01)."""

from __future__ import annotations

import pathlib
import sys
import threading
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from waitress.server import create_server

from compatibility import win_compat


def wsgi_app(environ, start_response):
    start_response("200 OK", [("Content-Type", "application/json; charset=utf-8")])
    return [b'{"status":"ok","engine":"waitress-windows"}']


def main() -> None:
    # Verify LA-06 & LA-07 guards work cleanly on Windows
    assert win_compat.safe_register_faulthandler("SIGUSR1") is False
    assert win_compat.safe_register_faulthandler("SIGALRM") is False
    assert win_compat.get_process_rss_kb() > 0

    server = create_server(wsgi_app, host="127.0.0.1", port=18080, threads=4)
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    try:
        time.sleep(0.3)
        with urllib.request.urlopen("http://127.0.0.1:18080/", timeout=5) as resp:
            body = resp.read().decode("utf-8")
            assert resp.status == 200 and "waitress-windows" in body
            print(f"PASS S1.1: Waitress WSGI served HTTP 200 on Windows ({body})")
    finally:
        server.close()
        th.join(timeout=3)
    print("ALL S1 LIVE CHECKS PASSED")


if __name__ == "__main__":
    main()

