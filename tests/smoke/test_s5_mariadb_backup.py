"""Live Spike S5 test: Portable native Windows MariaDB 11.8 + utf8mb4 + backup/restore."""

from __future__ import annotations

import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pymysql

from compatibility import win_compat

HOST = "127.0.0.1"
PORT = 13306


def find_mariadb_root() -> pathlib.Path:
    base = ROOT / "runtime" / "mariadb"
    for p in base.rglob("mariadbd.exe"):
        return p.parent.parent
    raise FileNotFoundError(f"mariadbd.exe not found under {base}")


def wait_port(host: str, port: int, timeout: float = 30.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection((host, port), timeout=1):
                return
        except OSError:
            time.sleep(0.3)
    raise RuntimeError(f"MariaDB did not open {host}:{port} within {timeout}s")


def main() -> None:
    mroot = find_mariadb_root()
    bin_dir = mroot / "bin"
    install_db = bin_dir / "mariadb-install-db.exe"
    mariadbd = bin_dir / "mariadbd.exe"
    mariadb_cli = bin_dir / "mariadb.exe"
    dump_exe = win_compat.find_mariadb_dump(bin_dir)
    assert dump_exe, "mariadb-dump.exe not found"

    with tempfile.TemporaryDirectory(prefix="fwp s5 ") as td:
        td_path = pathlib.Path(td)
        datadir = td_path / "data"
        datadir.mkdir()

        # Initialize fresh portable datadir (no global service, no registry edits)
        subprocess.run(
            [str(install_db), f"--datadir={datadir}", f"--port={PORT}", "--silent"],
            check=True,
            capture_output=True,
            text=True,
        )
        print("PASS S5.1: Portable MariaDB datadir initialized")

        proc = subprocess.Popen(
            [
                str(mariadbd),
                f"--datadir={datadir}",
                f"--port={PORT}",
                f"--bind-address={HOST}",
                "--character-set-server=utf8mb4",
                "--collation-server=utf8mb4_unicode_ci",
                "--skip-name-resolve",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            wait_port(HOST, PORT, timeout=30.0)
            conf = win_compat.ensure_tcp_db_config({"unix_socket": "/tmp/ignore.sock", "db_port": PORT})
            conn = pymysql.connect(
                host=conf["db_host"],
                port=conf["db_port"],
                user="root",
                password="",
                charset="utf8mb4",
                autocommit=False,
            )
            with conn.cursor() as cur:
                cur.execute("SELECT VERSION()")
                ver = cur.fetchone()[0]
                cur.execute("CREATE DATABASE fwp_src CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                cur.execute("CREATE DATABASE fwp_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                cur.execute("USE fwp_src")
                cur.execute("CREATE TABLE tabInvoice (name VARCHAR(64) PRIMARY KEY, customer VARCHAR(128), total DECIMAL(18,2)) ENGINE=InnoDB")
                cur.execute("INSERT INTO tabInvoice VALUES (%s, %s, %s)", ("INV-001", "राम ट्रेडर्स ₹", 1250.50))
                conn.commit()
                cur.execute("INSERT INTO tabInvoice VALUES (%s, %s, %s)", ("INV-002", "Rollback Co", 99.00))
                conn.rollback()
                cur.execute("SELECT COUNT(*), customer, total FROM tabInvoice GROUP BY customer, total")
                rows = cur.fetchall()
                assert len(rows) == 1 and rows[0][1] == "राम ट्रेडर्स ₹"
            conn.close()
            print(f"PASS S5.2: MariaDB {ver} TCP utf8mb4 + InnoDB commit/rollback verified")

            # Backup via mariadb-dump.exe + pure-Python tar.gz adapter (LA-04 + LA-12)
            sql_file = td_path / "dump.sql"
            with open(sql_file, "wb") as out:
                subprocess.run(
                    [dump_exe, "-h", HOST, "-P", str(PORT), "-u", "root", "--single-transaction", "fwp_src"],
                    stdout=out,
                    check=True,
                )
            tgz = td_path / "fwp_backup.tgz"
            win_compat.create_tar_gz_archive(sql_file, tgz)
            restore_dir = td_path / "extracted"
            win_compat.extract_tar_gz_archive(tgz, restore_dir)
            restored_sql = restore_dir / "dump.sql"
            with open(restored_sql, "rb") as inp:
                subprocess.run(
                    [str(mariadb_cli), "-h", HOST, "-P", str(PORT), "-u", "root", "fwp_restore"],
                    stdin=inp,
                    check=True,
                )

            conn2 = pymysql.connect(host=HOST, port=PORT, user="root", password="", db="fwp_restore", charset="utf8mb4")
            with conn2.cursor() as cur:
                cur.execute("SELECT name, customer, total FROM tabInvoice")
                r2 = cur.fetchall()
                assert len(r2) == 1 and r2[0][1] == "राम ट्रेडर्स ₹" and float(r2[0][2]) == 1250.50
            conn2.close()
            print("PASS S5.3: Backup (mariadb-dump + pure-Python tar.gz) -> Restore exact Unicode match")
            print("ALL S5 LIVE CHECKS PASSED")
        finally:
            admin = bin_dir / "mariadb-admin.exe"
            if admin.is_file():
                subprocess.run([str(admin), "-h", HOST, "-P", str(PORT), "-u", "root", "shutdown"], capture_output=True)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()

