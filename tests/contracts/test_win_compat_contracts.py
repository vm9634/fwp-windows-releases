"""Contract & Windows feasibility tests for FWP compatibility adapters (S1, S4, S5, S9)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from compatibility import win_compat


class WinCompatContractsTest(unittest.TestCase):
    def test_la07_signal_registration_safe_on_windows(self) -> None:
        self.assertFalse(win_compat.safe_register_faulthandler("SIGUSR1_NONEXISTENT"))
        if sys.platform == "win32":
            self.assertFalse(win_compat.safe_register_faulthandler("SIGUSR1"))
            self.assertFalse(win_compat.safe_register_faulthandler("SIGALRM"))

    def test_la06_process_rss_returns_non_negative_int(self) -> None:
        rss = win_compat.get_process_rss_kb()
        self.assertIsInstance(rss, int)
        self.assertGreaterEqual(rss, 0)

    def test_la05_popen_kwargs_strips_preexec_fn_on_windows(self) -> None:
        kw = win_compat.safe_popen_kwargs({"preexec_fn": lambda: None, "cwd": "."}, low_priority=True, platform="win32")
        self.assertNotIn("preexec_fn", kw)
        self.assertIn("creationflags", kw)
        self.assertGreater(kw["creationflags"], 0)

    def test_la08_temp_cookiejar_uses_native_temp_not_slash_tmp(self) -> None:
        p = win_compat.make_temp_cookiejar_path("abc../123")
        self.assertNotEqual(str(p).startswith("/tmp/"), True)
        self.assertTrue(p.name.startswith("fwp-abc123"))

    def test_la04_backup_tar_gz_roundtrip_with_spaces_and_hindi_paths(self) -> None:
        with tempfile.TemporaryDirectory(prefix="fwp space ") as td:
            base = pathlib.Path(td) / "साइट डेटा हिंदी"
            src = base / "site files"
            src.mkdir(parents=True)
            (src / "invoice_₹.txt").write_text("Bill Total: ₹1,250.50", encoding="utf-8")
            archive = base / "backups" / "backup.tgz"
            win_compat.create_tar_gz_archive(src, archive)
            self.assertTrue(archive.is_file())
            self.assertGreater(archive.stat().st_size, 0)

            restore = base / "restored"
            win_compat.extract_tar_gz_archive(archive, restore)
            restored_file = restore / "site files" / "invoice_₹.txt"
            self.assertEqual(restored_file.read_text(encoding="utf-8"), "Bill Total: ₹1,250.50")

    def test_la10_safe_link_or_copy_works_without_admin(self) -> None:
        with tempfile.TemporaryDirectory(prefix="fwp link ") as td:
            src = pathlib.Path(td) / "src_assets"
            src.mkdir()
            (src / "app.js").write_text("console.log('ok');", encoding="utf-8")
            dst = pathlib.Path(td) / "out" / "assets_link"
            mode = win_compat.safe_link_or_copy(src, dst)
            self.assertIn(mode, ("symlink", "copy"))
            self.assertEqual((dst / "app.js").read_text(encoding="utf-8"), "console.log('ok');")

    def test_la11_tcp_db_config_removes_unix_socket_on_windows(self) -> None:
        conf = win_compat.ensure_tcp_db_config({"unix_socket": "/var/run/mysqld.sock"}, platform="win32")
        self.assertNotIn("unix_socket", conf)
        self.assertEqual(conf["db_host"], "127.0.0.1")
        self.assertEqual(conf["db_port"], 3306)

    def test_la12_find_mariadb_dump_prefers_bundled_dir(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_bin = pathlib.Path(td) / "mariadb-dump.exe"
            fake_bin.write_bytes(b"")
            self.assertEqual(win_compat.find_mariadb_dump(td), str(fake_bin))

    def test_s9_upstream_has_no_case_collisions_in_assets_or_py(self) -> None:
        upstream = ROOT / "upstream"
        for repo in ("frappe", "erpnext"):
            rdir = upstream / repo
            if not rdir.exists():
                self.skipTest(f"{repo} not cloned locally")
            seen: dict[str, str] = {}
            collisions: list[tuple[str, str]] = []
            for p in rdir.rglob("*"):
                parts = p.parts
                if ".git" in parts or "node_modules" in parts or "dist" in parts:
                    continue
                if not p.is_file():
                    continue
                rel = p.relative_to(rdir).as_posix()
                low = rel.lower()
                if low in seen and seen[low] != rel:
                    collisions.append((seen[low], rel))
                seen[low] = rel
            self.assertEqual(collisions, [], f"NTFS case collisions in {repo}: {collisions[:5]}")

    def test_control_center_progress_line_hides_raw_internal_errors(self) -> None:
        from src.fwp import control_center

        self.assertEqual(
            control_center.parse_progress_line("PermissionError: [WinError 32] The process cannot access the file"),
            (None, None),
        )
        pct, msg = control_center.parse_progress_line(
            "BUNDLED_APPS_CHECK_WARN: (2013, 'Lost connection to MySQL server during query')"
        )
        self.assertIsNone(pct)
        self.assertIsNotNone(msg)
        self.assertNotIn("2013", msg or "")
        self.assertNotIn("BUNDLED_APPS_CHECK_WARN", msg or "")
        pct2, msg2 = control_center.parse_progress_line("Traceback (most recent call last): Exception")
        self.assertIsNone(pct2)
        self.assertIsNotNone(msg2)
        self.assertNotIn("Traceback", msg2 or "")


if __name__ == "__main__":
    unittest.main()

