"""One-click native Windows backup tool for FWP ERPNext (portable)."""

from __future__ import annotations

import datetime as _dt
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from src.fwp.paths import bootstrap_sys_path, find_mariadb_bin, get_app_root, get_backups_root, get_data_root

ROOT = bootstrap_sys_path(get_app_root())
DATA_ROOT = get_data_root(ROOT)

from compatibility import win_compat

SITES_DIR = DATA_ROOT / "sites"
BACKUPS_DIR = get_backups_root(ROOT, DATA_ROOT)
SITE_NAME = os.environ.get("FWP_SITE", "fwp.localhost")


def create_backup(site: str = SITE_NAME) -> pathlib.Path:
    site_dir = SITES_DIR / site
    cfg_path = site_dir / "site_config.json"
    if not cfg_path.is_file():
        raise FileNotFoundError("Please start ERPNext once before creating a backup.")

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    common = json.loads((SITES_DIR / "common_site_config.json").read_text(encoding="utf-8"))
    host = cfg.get("db_host") or common.get("db_host") or "127.0.0.1"
    port = int(cfg.get("db_port") or common.get("db_port") or 13306)
    db_name = cfg["db_name"]
    db_user = cfg.get("db_user") or db_name
    db_pass = cfg["db_password"]

    mbin = find_mariadb_bin(ROOT)
    dump_exe = win_compat.find_mariadb_dump(mbin)
    if not dump_exe:
        raise FileNotFoundError("Backup utility not found.")

    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    ts = _dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:19]
    out_archive = BACKUPS_DIR / f"fwp-{site}-{ts}.tgz"

    with tempfile.TemporaryDirectory(prefix="fwp-bkp-") as td:
        stage = pathlib.Path(td) / f"fwp-backup-{ts}"
        stage.mkdir(parents=True)
        sql_path = stage / f"{db_name}.sql"
        with open(sql_path, "wb") as out_f:
            res = subprocess.run(
                [
                    dump_exe,
                    "-h",
                    host,
                    "-P",
                    str(port),
                    "-u",
                    db_user,
                    f"-p{db_pass}",
                    "--single-transaction",
                    db_name,
                ],
                stdout=out_f,
                stderr=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        if res.returncode != 0:
            err_txt = (res.stderr or b"").decode("utf-8", "replace").strip()[:220]
            raise RuntimeError(f"Database backup could not finish: {err_txt or 'unknown error'}")

        shutil.copy2(cfg_path, stage / "site_config.json")
        for rel in ("public/files", "private/files"):
            src = site_dir / rel
            if src.is_dir():
                shutil.copytree(src, stage / rel.replace("/", "_"))

        win_compat.create_tar_gz_archive(stage, out_archive)

    print(f"BACKUP_OK: {out_archive} ({out_archive.stat().st_size:,} bytes)", flush=True)
    return out_archive


if __name__ == "__main__":
    create_backup()
