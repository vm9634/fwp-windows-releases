# ERPNext for Windows

[![CI](https://github.com/vm9634/fwp-windows-releases/actions/workflows/ci.yml/badge.svg)](https://github.com/vm9634/fwp-windows-releases/actions/workflows/ci.yml)
[![Latest Release](https://img.shields.io/github/v/release/vm9634/fwp-windows-releases?label=Download%20Setup.exe)](https://github.com/vm9634/fwp-windows-releases/releases/latest)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

A **native Windows installer and runtime platform** for **Frappe Framework** and **ERPNext** — **zero Docker, zero WSL, zero Linux VM required**.

Designed for business owners, accountants, and Windows IT teams who want a one-click desktop installer, system tray service manager, automatic background boot startup, built-in backups, and an optional **Simple Business Mode** UI overlay tailored for everyday billing, GST, inventory, manufacturing, HR, and financial reporting.

---

## Highlights

- **100% Native Windows Runtime** — Runs unmodified upstream Frappe `v15.132.1` + ERPNext `v15.129.5` on native Python 3.11, MariaDB 11.8 LTS, Redis 8, Node Socket.IO, and Waitress.
- **One-Click Guided Installer (`Setup.exe`)** — Customizable program, data, backups, and log directories, configurable port (default `8000`), desktop shortcut, and safe upgrade handling.
- **Bundled Business Apps** — Supports **ERPNext**, **India Compliance (GST)**, **HR & Payroll (HRMS)**, **Payments**, **Lending**, **EXIM**, and the optional **Simple Business Mode** (`fwp_simple_ui`).
- **Simple Business Mode (`fwp_simple_ui`)** — Clean everyday navigation with **100% parity across all 34 ERPNext workspaces**, instant global option finder, mobile-friendly drawer, auto-filtering **Day Book**, universal **Print / Export / Email** bar, and drillable **Classic Format** & **Left–Right View** reports (including side-by-side Balance Sheet & Profit and Loss).
- **Windows Control Center & Tray Companion** — Live Green/Amber/Red status indicator, single-instance tray icon (Administrators group), progress bar during first-run setup, safe database shutdown, singleton background workers, and automatic MariaDB Aria-log crash recovery.
- **Built-In Backups & Flexible Access** — Built-in local database or External Database server (encrypted password storage on Windows), local-only or Office LAN / custom public URL mode.

---

## Download Installer (`Setup.exe`)

Pre-built Windows x64 installers are published on the official releases repository:

👉 **[Download Latest `FWP-ERPNext-Setup.exe`](https://github.com/vm9634/fwp-windows-releases/releases/latest)**

### Quick Start
1. Download and run `FWP-ERPNext-Setup-0.6.9.exe`.
2. Choose install/data/backup folders and port (default `8000`).
3. Click **Start ERPNext** in the Control Center (first-time setup takes ~2–3 minutes).
4. Click **Open ERPNext** to open `http://127.0.0.1:8000`.
5. Default first-time login: `Administrator` / `Admin@Fwp123` *(change immediately after sign-in!)*.

---

## Repository Structure

| Path | Description |
|---|---|
| `src/fwp/` | Control Center GUI, tray companion, Windows supervisor, site runner, singleton worker/scheduler, settings & backup utilities |
| `compatibility/` | Clean OS adapter layer (`win_compat.py`, `win_runtime_shims.py`, `win_rq_worker.py`, `win_esbuild_runner.js`) — keeps upstream repos untouched |
| `fwp_simple_ui/` | Optional Simple Business Mode Frappe app overlay (modules catalog, Day Book, report formatters, Print/Export/Email, mobile layout, optional AI helper) |
| `packaging/` | PyInstaller + Inno Setup installer builder (`build_exe.ps1`, `fwp_installer.iss`, app icon) |
| `tests/` | Contract & smoke test suites verifying Windows compatibility, settings, and Simple UI |
| `upstream/PINNED_VERSIONS.md` | Exact pinned upstream tags & commit SHAs |

---

## Running Tests

```powershell
python -m unittest -v tests/contracts/test_win_compat_contracts.py tests/contracts/test_fwp_settings.py tests/contracts/test_fwp_simple_ui.py
```

## Building the Installer from Source

Prerequisites on Windows x64:
- Python 3.11+ with `pyinstaller`, Node.js 20+, and [Inno Setup 6](https://jrsoftware.org/isinfo.php)
- Cloned upstream apps under `upstream/` matching `upstream/PINNED_VERSIONS.md`
- Portable runtimes (`runtime/python`, `runtime/venv311`, `runtime/mariadb`, `runtime/redis8`)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File packaging\build_exe.ps1
```

---

## Upstream Credits & Trademarks

Built on top of awesome open-source software:
- [Frappe Framework](https://github.com/frappe/frappe) & [ERPNext](https://github.com/frappe/erpnext) (GPLv3)
- [India Compliance](https://github.com/resilient-tech/india-compliance), [Frappe HR](https://github.com/frappe/hrms), [Payments](https://github.com/frappe/payments), [Lending](https://github.com/frappe/lending), and [EXIM](https://github.com/Finbyz/exim)
- MariaDB, Redis, Node.js, Waitress, PyInstaller, and Inno Setup

ERPNext® and Frappe® are registered trademarks of Frappe Technologies Pvt. Ltd. This is an independent community-maintained Windows packaging & UI project.

## License

Licensed under the [GNU General Public License v3.0](LICENSE) to stay fully compatible with Frappe and ERPNext.

