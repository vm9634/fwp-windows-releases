"""Live Spike S7 test: Native Windows Microsoft Edge headless PDF rendering with Hindi + ₹."""

from __future__ import annotations

import pathlib
import subprocess
import tempfile
import time

EDGE = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def main() -> None:
    if not EDGE.is_file():
        raise FileNotFoundError(f"Microsoft Edge not found at {EDGE}")
    with tempfile.TemporaryDirectory(prefix="fwp s7 ") as td:
        base = pathlib.Path(td)
        html = base / "invoice.html"
        pdf = base / "invoice.pdf"
        html.write_text(
            """<!doctype html>
<html lang="hi"><head><meta charset="utf-8"><title>ERPNext Sales Invoice</title>
<style>body{font-family:'Segoe UI','Nirmala UI',sans-serif;padding:24px;}h1{color:#1f2937;}</style>
</head><body>
<h1>Sales Invoice — SINV-0001</h1>
<p>Customer: राम ट्रेडर्स (Ram Traders)</p>
<p>Total Amount: <strong>₹12,500.50</strong></p>
</body></html>""",
            encoding="utf-8",
        )
        t0 = time.perf_counter()
        subprocess.run(
            [
                str(EDGE),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=30,
        )
        dt = time.perf_counter() - t0
        data = pdf.read_bytes()
        assert data.startswith(b"%PDF-"), "Output is not a valid PDF"
        assert len(data) > 5000, f"PDF suspiciously small: {len(data)} bytes"
        print(f"PASS S7.1: Edge headless PDF generated ({len(data)} bytes in {dt:.2f}s, valid %PDF header)")


if __name__ == "__main__":
    main()

