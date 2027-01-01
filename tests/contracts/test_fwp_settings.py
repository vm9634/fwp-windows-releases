"""Unit tests for portable FWP Database & Network Access settings."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.fwp import settings as fwp_settings


class FwpSettingsTest(unittest.TestCase):
    def test_defaults_are_builtin_and_local_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg = fwp_settings.load_settings(pathlib.Path(td))
            self.assertEqual(cfg["db_mode"], "builtin")
            self.assertEqual(cfg["network_mode"], "local")
            self.assertEqual(fwp_settings.get_bind_host(cfg), "127.0.0.1")
            self.assertEqual(cfg["app_port"], 8000)

    def test_save_and_reload_external_db_and_network_mode(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            fwp_settings.save_settings(
                root,
                {
                    "db_mode": "external",
                    "db_host": "db.office.local",
                    "db_port": 3307,
                    "db_name": "company_erp",
                    "db_user": "erp_admin",
                    "db_password": "sample-only-value",
                    "network_mode": "network",
                    "app_port": 8080,
                    "public_url": "https://erp.example.com/",
                },
            )
            cfg = fwp_settings.load_settings(root)
            self.assertEqual(cfg["db_mode"], "external")
            self.assertEqual(cfg["db_host"], "db.office.local")
            self.assertEqual(cfg["db_port"], 3307)
            self.assertEqual(cfg["network_mode"], "network")
            self.assertEqual(fwp_settings.get_bind_host(cfg), "0.0.0.0")
            self.assertEqual(cfg["public_url"], "https://erp.example.com")

            urls = fwp_settings.get_access_urls(cfg)
            self.assertEqual(urls["local"], "http://127.0.0.1:8080")
            self.assertIn("lan", urls)
            self.assertEqual(urls["public"], "https://erp.example.com")

    def test_data_root_txt_overrides_default_storage_folder(self) -> None:
        from src.fwp import paths

        with tempfile.TemporaryDirectory() as app_td, tempfile.TemporaryDirectory() as data_td:
            app_root = pathlib.Path(app_td)
            data_root = pathlib.Path(data_td) / "CustomERPData"
            (app_root / "data_root.txt").write_text(str(data_root), encoding="utf-8")
            resolved = paths.get_data_root(app_root)
            self.assertEqual(resolved, data_root.resolve())
            self.assertTrue(data_root.is_dir())

    def test_backups_and_logs_root_overrides(self) -> None:
        from src.fwp import paths

        with tempfile.TemporaryDirectory() as app_td, tempfile.TemporaryDirectory() as extra_td:
            app_root = pathlib.Path(app_td)
            bkp_dir = pathlib.Path(extra_td) / "MyBackups"
            log_dir = pathlib.Path(extra_td) / "MyLogs"
            (app_root / "backups_root.txt").write_text(str(bkp_dir), encoding="utf-8")
            (app_root / "logs_root.txt").write_text(str(log_dir), encoding="utf-8")
            self.assertEqual(paths.get_backups_root(app_root, app_root), bkp_dir.resolve())
            self.assertEqual(paths.get_logs_root(app_root, app_root), log_dir.resolve())
            self.assertTrue(bkp_dir.is_dir())
            self.assertTrue(log_dir.is_dir())

    def test_control_center_progress_parser(self) -> None:
        from src.fwp.control_center import parse_progress_line

        p1, m1 = parse_progress_line("Updating DocTypes for frappe : [========] 40%")
        self.assertIsNotNone(p1)
        self.assertIn("40%", m1 or "")
        p2, m2 = parse_progress_line("Updating DocTypes for erpnext : [================] 80%")
        self.assertGreater(p2 or 0, p1 or 0)
        self.assertIn("80%", m2 or "")
        p3, m3 = parse_progress_line("Serving ERPNext (fwp.localhost) on http://127.0.0.1:8088 via Waitress...")
        self.assertEqual(p3, 100)
        self.assertIn("live", (m3 or "").lower())

    def test_control_center_boot_service_and_safe_stop_contracts(self) -> None:
        cc_src = (ROOT / "src" / "fwp" / "control_center.py").read_text(encoding="utf-8")
        iss_src = (ROOT / "packaging" / "fwp_installer.iss").read_text(encoding="utf-8")
        self.assertIn("def is_erpnext_healthy(", cc_src)
        self.assertIn("_BOOT_TASK_NAME = \"FWP-ERPNext-Server\"", cc_src)
        self.assertIn("def _kill_app_owned_port_pids(", cc_src)
        self.assertIn("CloseApplications=yes", iss_src)
        self.assertIn("StopExistingFwpProcesses", iss_src)
        self.assertIn("FWP-ERPNext-Server", iss_src)
        self.assertIn("PsEscape(", iss_src)

    def test_all_module_schema_auto_sync_contract(self) -> None:
        sr_src = (ROOT / "src" / "fwp" / "site_runner.py").read_text(encoding="utf-8")
        self.assertIn("def ensure_missing_schema_columns(", sr_src)
        self.assertIn("ensure_missing_schema_columns(frappe)", sr_src)
        self.assertIn("frappe_mod.db.updatedb(dt)", sr_src)

    def test_external_db_password_encrypted_at_rest_on_windows(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            raw_pw = "MySecretExternalPass#2026"
            fwp_settings.save_settings(root, {"db_mode": "external", "db_password": raw_pw})
            disk_json = json.loads(fwp_settings.get_settings_path(root).read_text(encoding="utf-8"))
            if sys.platform == "win32":
                self.assertTrue(str(disk_json["db_password"]).startswith("dpapi:"))
                self.assertNotIn(raw_pw, str(disk_json["db_password"]))
            loaded = fwp_settings.load_settings(root)
            self.assertEqual(loaded["db_password"], raw_pw)

            # Backward-compat: legacy plaintext values still load cleanly
            fwp_settings.get_settings_path(root).write_text(
                json.dumps({"db_mode": "external", "db_password": "legacy-plain-value"}), encoding="utf-8"
            )
            self.assertEqual(fwp_settings.load_settings(root)["db_password"], "legacy-plain-value")

    def test_assets_safe_join_allows_bundled_junction_targets(self) -> None:
        sr_src = (ROOT / "src" / "fwp" / "site_runner.py").read_text(encoding="utf-8")
        self.assertIn("assets_allowed_roots", sr_src)
        self.assertIn('(ROOT / "upstream").resolve()', sr_src)
        self.assertIn('(ROOT / "fwp_simple_ui").resolve()', sr_src)


if __name__ == "__main__":
    unittest.main()
