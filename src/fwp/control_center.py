"""Minimal native Windows Control Center for ERPNext (v0.5.1).

Clean, everyday language controls for non-technical business owners:
- Live progress bar & step-by-step activity status (never looks stuck!)
- Collapsible activity log box
- Open ERPNext in browser (Local, Office LAN, or Public URL)
- Start / Stop ERPNext (automatic first-time setup with real progress %)
- Backup Now & Open Backups Folder
- Settings: Built-in vs External Database Server + Local vs Network Access + App Port
"""

from __future__ import annotations

import os
import pathlib
import re
import socket
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
import webbrowser

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from src.fwp.paths import build_python_env, find_mariadb_bin, find_python_exe, get_app_root, get_backups_root, get_data_root
from src.fwp.settings import get_access_urls, load_settings, save_settings, test_db_connection

ROOT = get_app_root()
DATA_ROOT = get_data_root(ROOT)
SITE_RUNNER = ROOT / "src" / "fwp" / "site_runner.py"
BACKUP_SCRIPT = ROOT / "src" / "fwp" / "backup.py"
BACKUPS_DIR = get_backups_root(ROOT, DATA_ROOT)
SITE_NAME = os.environ.get("FWP_SITE", "fwp.localhost")

_FRAPPE_PCT_RE = re.compile(r"Updating DocTypes for frappe\s*:\s*\[[^\]]*\]\s*(\d+)%", re.I)
_ERPNEXT_PCT_RE = re.compile(r"Updating DocTypes for erpnext\s*:\s*\[[^\]]*\]\s*(\d+)%", re.I)
_EXTRA_APP_PCT_RE = re.compile(r"Updating DocTypes for (india_compliance|hrms|exim|fwp_simple_ui)\s*:\s*\[[^\]]*\]\s*(\d+)%", re.I)


def parse_progress_line(line: str) -> tuple[int | None, str | None]:
    """Translate runner stdout lines into plain-language (percent, status) updates."""
    text = line.strip()
    if not text:
        return None, None
    low = text.lower()
    # Ignore harmless multi-process Windows log-file rotation & internal check notices in user UI
    if "winerror 32" in low or "dorollover" in low or "logging error" in low:
        return None, None
    if "bundled_apps_check_warn" in low or "fetch_from_check_warn" in low or "schema_sync_warn" in low:
        return None, "Checking application modules — starting ERPNext..."
    m = _FRAPPE_PCT_RE.search(text)
    if m:
        pct = max(0, min(100, int(m.group(1))))
        return 15 + int(pct * 0.35), f"Setting up core system... {pct}%"
    m = _ERPNEXT_PCT_RE.search(text)
    if m:
        pct = max(0, min(100, int(m.group(1))))
        return 50 + int(pct * 0.40), f"Setting up ERPNext modules... {pct}%"
    m = _EXTRA_APP_PCT_RE.search(text)
    if m:
        app_map = {
            "india_compliance": ("India Compliance (GST)", 86),
            "hrms": ("HR & Payroll", 89),
            "exim": ("Export & Import", 92),
            "fwp_simple_ui": ("Simple Business Mode", 94),
        }
        lbl, base = app_map.get(m.group(1).lower(), (m.group(1), 88))
        pct = max(0, min(100, int(m.group(2))))
        return min(96, base + int(pct * 0.03)), f"Setting up {lbl}... {pct}%"
    if "installing_new_bundled_apps:" in low:
        return 84, "Installing new modules (GST, HR, EXIM, Simple UI)..."
    if "bundled_apps_upgrade_ok" in low:
        return 96, "New modules installed — starting web app..."
    if "starting database import" in low:
        return 12, "Preparing initial database tables..."
    if "created database" in low:
        return 8, "Created fresh company database..."
    if "services_up:" in low:
        return 5, "Services started — preparing ERPNext..."
    if "already exists" in low:
        return 85, "Existing company database found — starting web app..."
    if "site_created:" in low:
        return 92, "First-time setup finished — starting web app..."
    if "serving erpnext" in low:
        return 100, "ERPNext is live and ready to use!"
    if "error" in low or "traceback" in low or "exception" in low:
        return None, "Startup hit a temporary snag. Click 'Show Activity Log' to view."
    return None, None


def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.6):
            return True
    except OSError:
        return False


_BUILTIN_DB_PORT = int(os.environ.get("FWP_DB_PORT", "13306"))
_BUILTIN_REDIS_PORT = int(os.environ.get("FWP_REDIS_PORT", "16380"))
_BUILTIN_SOCKETIO_PORT = int(os.environ.get("FWP_SOCKETIO_PORT", "9000"))


def is_erpnext_healthy(app_port: int, settings: dict[str, object]) -> bool:
    """True only when web app port AND (for built-in DB) MariaDB port are both listening."""
    if not is_port_open(app_port):
        return False
    if str(settings.get("db_mode", "builtin")) != "external":
        return is_port_open(_BUILTIN_DB_PORT)
    return True


_BOOT_TASK_NAME = "FWP-ERPNext-Server"


def is_boot_service_installed() -> bool:
    if sys.platform != "win32":
        return False
    try:
        res = subprocess.run(
            ["schtasks", "/Query", "/TN", _BOOT_TASK_NAME],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=5,
        )
        return res.returncode == 0
    except Exception:
        return False


def set_boot_service(enabled: bool, port: int) -> tuple[bool, str]:
    """Install/remove a boot-time SYSTEM Scheduled Task so ERPNext runs even BEFORE any user logs in."""
    if sys.platform != "win32":
        return False, "Unsupported OS"
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if not enabled:
        subprocess.run(["schtasks", "/End", "/TN", _BOOT_TASK_NAME], capture_output=True, creationflags=flags, timeout=10)
        subprocess.run(["schtasks", "/Delete", "/TN", _BOOT_TASK_NAME, "/F"], capture_output=True, creationflags=flags, timeout=10)
        return True, "Removed"
    # Ensure data_root.txt is persisted so SYSTEM boot task resolves the exact same DB as the user!
    try:
        dr_file = ROOT / "data_root.txt"
        if not dr_file.is_file():
            dr_file.write_text(str(DATA_ROOT), encoding="utf-8")
    except OSError:
        pass
    py_exe = str(find_python_exe(ROOT)).replace("'", "''")
    runner = str(SITE_RUNNER).replace("'", "''")
    work_dir = str(ROOT).replace("'", "''")
    ps = (
        f"$q = [char]34; "
        f"$a = New-ScheduledTaskAction -Execute '{py_exe}' -Argument ('-u ' + $q + '{runner}' + $q + ' --serve') -WorkingDirectory '{work_dir}'; "
        f"$t = New-ScheduledTaskTrigger -AtStartup; "
        f"$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
        f"-ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -StartWhenAvailable; "
        f"$p = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest; "
        f"Register-ScheduledTask -TaskName '{_BOOT_TASK_NAME}' -Action $a -Trigger $t -Settings $s -Principal $p -Force | Out-Null"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
            capture_output=True,
            text=True,
            creationflags=flags,
            timeout=20,
        )
        return res.returncode == 0, (res.stderr or res.stdout or "").strip()
    except Exception as exc:
        return False, str(exc)


def _kill_app_owned_port_pids(ports: list[int], include_background_workers: bool = False) -> None:
    """Safely terminate ONLY processes running from inside ROOT that own the given TCP ports
    (and, when include_background_workers=True, also portless site_runner/worker_runner/scheduler_runner/
    redis-server/realtime processes strictly inside ROOT, excluding current PID and NEVER force-killing
    mariadbd.exe so Aria/InnoDB logs are never corrupted).
    Never touches unrelated Windows services or other installs."""
    if sys.platform != "win32":
        return
    root_prefix = str(ROOT.resolve()).lower().rstrip("\\") + "\\"
    port_csv = ",".join(str(int(p)) for p in ports if p > 0)
    if not port_csv and not include_background_workers:
        return
    esc_root = root_prefix.replace("'", "''")
    my_pid = int(os.getpid())
    worker_block = ""
    if include_background_workers:
        worker_block = (
            f"$bg = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {{ "
            f"  $_.ProcessId -ne {my_pid} -and $_.ExecutablePath -and $_.ExecutablePath.ToLower().StartsWith($rootPfx) -and ( "
            f"    $_.CommandLine -match 'site_runner\\.py|worker_runner\\.py|scheduler_runner\\.py|realtime[\\\\/]index\\.js' "
            f"    -or $_.Name -eq 'redis-server.exe' "
            f"  ) "
            f"}}; "
            f"foreach ($bp in $bg) {{ Stop-Process -Id $bp.ProcessId -Force -ErrorAction SilentlyContinue }}; "
        )
    port_block = ""
    if port_csv:
        port_block = (
            f"$pids = Get-NetTCPConnection -LocalPort {port_csv} -State Listen -ErrorAction SilentlyContinue | "
            f"Select-Object -ExpandProperty OwningProcess -Unique; "
            f"foreach ($procId in $pids) {{ "
            f"  if ($procId -eq {my_pid}) {{ continue }}; "
            f"  $p = Get-CimInstance Win32_Process -Filter \"ProcessId=$procId\" -ErrorAction SilentlyContinue; "
            f"  if ($p -and $p.ExecutablePath -and $p.ExecutablePath.ToLower().StartsWith($rootPfx) -and $p.Name -ne 'mariadbd.exe') {{ "
            f"    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue "
            f"  }} "
            f"}}; "
        )
    ps = f"$rootPfx = '{esc_root}'; {port_block}{worker_block}"
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=20,
        )
    except Exception:
        pass


def _read_root_secret() -> str | None:
    for p in (DATA_ROOT / "data" / "mariadb-root.secret", DATA_ROOT / "runtime" / "mariadb-root.secret"):
        if p.is_file():
            return p.read_text(encoding="utf-8").strip()
    return None


class SettingsDialog(tk.Toplevel):
    """Simple Database, Port & External Access settings dialog."""

    def __init__(self, parent: tk.Tk, on_saved: object) -> None:
        super().__init__(parent)
        self.on_saved = on_saved
        self.settings = load_settings(DATA_ROOT)
        self.title("Database, Port & Network Settings")
        self.geometry("460x535")
        self.resizable(False, False)
        self.configure(bg="#f8fafc")
        self.transient(parent)
        self.grab_set()

        tk.Label(self, text="Database Setup", font=("Segoe UI", 11, "bold"), bg="#f8fafc", fg="#0f172a").pack(
            anchor="w", padx=22, pady=(14, 4)
        )
        self.db_mode = tk.StringVar(value=self.settings["db_mode"])
        db_row = tk.Frame(self, bg="#f8fafc")
        db_row.pack(fill="x", padx=22)
        tk.Radiobutton(
            db_row, text="Built-in Database (Default)", variable=self.db_mode, value="builtin",
            bg="#f8fafc", command=self._toggle_fields, font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 14))
        tk.Radiobutton(
            db_row, text="External Database Server", variable=self.db_mode, value="external",
            bg="#f8fafc", command=self._toggle_fields, font=("Segoe UI", 9)
        ).pack(side="left")

        self.db_frame = tk.Frame(self, bg="#ffffff", highlightbackground="#cbd5e1", highlightthickness=1)
        self.db_frame.pack(fill="x", padx=22, pady=8, ipady=6)

        self.db_host = self._field(self.db_frame, "Server Host / IP", str(self.settings["db_host"]))
        self.db_port = self._field(self.db_frame, "Port", str(self.settings["db_port"]))
        self.db_name = self._field(self.db_frame, "Database Name", str(self.settings["db_name"]))
        self.db_user = self._field(self.db_frame, "Username", str(self.settings["db_user"]))
        self.db_pass = self._field(self.db_frame, "Password", str(self.settings["db_password"]), show="•")

        self.test_btn = tk.Button(
            self.db_frame, text="Test Database Connection", command=self._test_db,
            bg="#e2e8f0", fg="#1e293b", relief="flat", font=("Segoe UI", 9, "bold"), pady=4, cursor="hand2"
        )
        self.test_btn.pack(fill="x", padx=12, pady=(6, 2))

        tk.Label(self, text="Access Mode & Port", font=("Segoe UI", 11, "bold"), bg="#f8fafc", fg="#0f172a").pack(
            anchor="w", padx=22, pady=(10, 4)
        )
        self.net_mode = tk.StringVar(value=self.settings["network_mode"])
        net_row = tk.Frame(self, bg="#f8fafc")
        net_row.pack(fill="x", padx=22)
        tk.Radiobutton(
            net_row, text="This PC Only", variable=self.net_mode, value="local",
            bg="#f8fafc", font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 14))
        tk.Radiobutton(
            net_row, text="Office Network / External Access", variable=self.net_mode, value="network",
            bg="#f8fafc", font=("Segoe UI", 9)
        ).pack(side="left")

        net_frame = tk.Frame(self, bg="#ffffff", highlightbackground="#cbd5e1", highlightthickness=1)
        net_frame.pack(fill="x", padx=22, pady=8, ipady=6)
        self.app_port = self._field(net_frame, "App Port (1024-65535)", str(self.settings["app_port"]))
        self.public_url = self._field(net_frame, "Custom Public URL (optional)", str(self.settings["public_url"]))

        tk.Label(
            self,
            text="Tip: Change the default Administrator password before allowing external access.",
            font=("Segoe UI", 8), bg="#f8fafc", fg="#b45309", wraplength=410, justify="left"
        ).pack(anchor="w", padx=22, pady=(0, 10))

        btn_row = tk.Frame(self, bg="#f8fafc")
        btn_row.pack(fill="x", padx=22, pady=(2, 12))
        tk.Button(
            btn_row, text="Save Settings", command=self._save,
            bg="#16a34a", fg="#ffffff", relief="flat", font=("Segoe UI", 10, "bold"), pady=6, cursor="hand2"
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))
        tk.Button(
            btn_row, text="Cancel", command=self.destroy,
            bg="#e2e8f0", fg="#1e293b", relief="flat", font=("Segoe UI", 10, "bold"), pady=6, cursor="hand2"
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        self._toggle_fields()

    def _field(self, parent: tk.Widget, label: str, value: str, show: str = "") -> tk.Entry:
        row = tk.Frame(parent, bg="#ffffff")
        row.pack(fill="x", padx=12, pady=3)
        tk.Label(row, text=label, width=22, anchor="w", bg="#ffffff", fg="#334155", font=("Segoe UI", 9)).pack(side="left")
        entry = tk.Entry(row, font=("Segoe UI", 9), relief="solid", bd=1, show=show)
        entry.insert(0, value)
        entry.pack(side="left", expand=True, fill="x")
        return entry

    def _toggle_fields(self) -> None:
        state = "normal" if self.db_mode.get() == "external" else "disabled"
        for e in (self.db_host, self.db_port, self.db_name, self.db_user, self.db_pass, self.test_btn):
            e.configure(state=state)

    def _test_db(self) -> None:
        try:
            port = int(self.db_port.get().strip())
        except ValueError:
            messagebox.showerror("Invalid Port", "Please enter a valid port number.", parent=self)
            return
        ok, msg = test_db_connection(self.db_host.get(), port, self.db_user.get(), self.db_pass.get())
        if ok:
            messagebox.showinfo("Database Test", msg, parent=self)
        else:
            messagebox.showerror("Database Test", msg, parent=self)

    def _save(self) -> None:
        try:
            db_port = int(self.db_port.get().strip())
            app_port = int(self.app_port.get().strip())
            if not (1 <= db_port <= 65535 and 1024 <= app_port <= 65535):
                raise ValueError("port out of range")
        except ValueError:
            messagebox.showerror("Invalid Port", "Please enter valid port numbers (App Port: 1024–65535).", parent=self)
            return
        new_cfg = {
            "db_mode": self.db_mode.get(),
            "db_host": self.db_host.get().strip(),
            "db_port": db_port,
            "db_name": self.db_name.get().strip(),
            "db_user": self.db_user.get().strip(),
            "db_password": self.db_pass.get(),
            "network_mode": self.net_mode.get(),
            "app_port": app_port,
            "public_url": self.public_url.get().strip(),
        }
        save_settings(DATA_ROOT, new_cfg)
        self.on_saved()  # type: ignore[operator]
        messagebox.showinfo(
            "Settings Saved",
            "Settings saved successfully. If ERPNext is running, click Stop and then Start to apply the new port/settings.",
            parent=self,
        )
        self.destroy()


def _is_user_in_administrators_group() -> bool:
    """Return True if the interactive Windows user is in BUILTIN\\Administrators (S-1-5-32-544),
    including UAC split-token (non-elevated) Admin desktop sessions. Standard users return False."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        if ctypes.windll.shell32.IsUserAnAdmin():
            return True
    except Exception:
        pass
    try:
        import win32api
        import win32con
        import win32security

        tok = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
        try:
            admin_sid = win32security.ConvertStringSidToSid("S-1-5-32-544")
            try:
                groups = win32security.GetTokenInformation(tok, win32security.TokenGroups) or []
                for sid, _attr in groups:
                    try:
                        if win32security.ConvertSidToStringSid(sid) == "S-1-5-32-544":
                            return True
                    except Exception:
                        continue
            except Exception:
                pass
            try:
                linked = win32security.GetTokenInformation(tok, win32security.TokenLinkedToken)
                if linked:
                    try:
                        return bool(win32security.CheckTokenMembership(linked, admin_sid))
                    finally:
                        win32api.CloseHandle(linked)
            except Exception:
                pass
        finally:
            win32api.CloseHandle(tok)
    except Exception:
        pass
    try:
        cflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        out = subprocess.check_output(
            ["whoami", "/groups", "/fo", "csv", "/nh"],
            text=True,
            stderr=subprocess.DEVNULL,
            creationflags=cflags,
            timeout=5,
        )
        if "S-1-5-32-544" in (out or "").upper():
            return True
    except Exception:
        pass
    return False


def _autostart_supported() -> bool:
    return sys.platform == "win32"


def is_autostart_enabled() -> bool:
    if not _autostart_supported():
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, "FWP-ERPNext")
            return bool(val)
    except OSError:
        return False


def set_autostart_enabled(enabled: bool) -> bool:
    if not _autostart_supported():
        return False
    try:
        import winreg

        target = f'"{sys.executable}" --tray' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{pathlib.Path(__file__).resolve()}" --tray'
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
            if enabled:
                winreg.SetValueEx(k, "FWP-ERPNext", 0, winreg.REG_SZ, target)
            else:
                try:
                    winreg.DeleteValue(k, "FWP-ERPNext")
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


class _WinTrayIcon:
    """Native Windows System Tray icon (pywin32) with live Green/Amber/Red status dot,
    smart status menu, balloon notifications, and cross-instance restore support."""

    ID_STATUS = 1000
    ID_OPEN = 1001
    ID_SHOW = 1002
    ID_START = 1003
    ID_STOP = 1004
    ID_EXIT = 1005
    WM_SHOW_EXISTING = 0x8000 + 42  # WM_APP + 42

    def __init__(self, app: ControlCenterApp, icon_path: pathlib.Path | None) -> None:
        self.app = app
        self.icon_path = icon_path
        self.hwnd: int = 0
        self.available = False
        self._thread: threading.Thread | None = None
        self._wm_tray = 0
        self._state = "stopped"
        self._tip = "ERPNext for Windows"
        self._icons: dict[str, int] = {}
        self._hicon_fallback = 0
        if sys.platform != "win32":
            return
        # Show tray icon ONLY inside Windows Administrators-group sessions (S-1-5-32-544)
        if not _is_user_in_administrators_group():
            return
        try:
            import win32con  # noqa: F401
            import win32gui  # noqa: F401
        except ImportError:
            return
        self.available = True

    def start(self) -> None:
        if not self.available or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if not self.available or not self.hwnd:
            return
        try:
            import win32con
            import win32gui

            win32gui.PostMessage(self.hwnd, win32con.WM_CLOSE, 0, 0)
        except Exception:
            pass

    def _build_status_icon_file(self, state: str) -> pathlib.Path | None:
        """Render a crisp ERPNext icon with a Green/Amber/Red corner status dot (cached in temp)."""
        if not self.icon_path or not self.icon_path.is_file():
            return None
        color_map = {
            "running": (22, 163, 74, 255),     # Green
            "starting": (245, 158, 11, 255),   # Amber
            "stopped": (220, 38, 38, 255),     # Red
        }
        dot_rgba = color_map.get(state, color_map["stopped"])
        try:
            import tempfile

            from PIL import Image, ImageDraw

            out_path = pathlib.Path(tempfile.gettempdir()) / f"fwp_erpnext_tray_{state}.ico"
            base = Image.open(self.icon_path).convert("RGBA").resize((64, 64), Image.LANCZOS)
            draw = ImageDraw.Draw(base)
            # White outline + crisp colored status dot in bottom-right corner
            draw.ellipse((34, 34, 63, 63), fill=(255, 255, 255, 255))
            draw.ellipse((38, 38, 59, 59), fill=dot_rgba)
            base.save(out_path, format="ICO", sizes=[(32, 32), (16, 16)])
            return out_path
        except Exception:
            return self.icon_path

    def _get_hicon(self, state: str) -> int:
        import win32con
        import win32gui

        if state in self._icons and self._icons[state]:
            return self._icons[state]
        ico_file = self._build_status_icon_file(state) or self.icon_path
        hicon = 0
        if ico_file and ico_file.is_file():
            try:
                hicon = win32gui.LoadImage(
                    0, str(ico_file), win32con.IMAGE_ICON, 0, 0, win32con.LR_LOADFROMFILE | win32con.LR_DEFAULTSIZE
                )
            except Exception:
                hicon = 0
        if not hicon:
            hicon = self._hicon_fallback or win32gui.LoadIcon(0, win32con.IDI_APPLICATION)
        self._icons[state] = hicon
        return hicon

    def update_state(self, state: str, text: str) -> None:
        new_tip = text[:120]
        if state == self._state and new_tip == self._tip:
            return
        self._state = state
        self._tip = new_tip
        if not self.available or not self.hwnd:
            return
        try:
            import win32gui

            hicon = self._get_hicon(state)
            flags = win32gui.NIF_ICON | win32gui.NIF_TIP | win32gui.NIF_MESSAGE
            win32gui.Shell_NotifyIcon(win32gui.NIM_MODIFY, (self.hwnd, 0, flags, self._wm_tray, hicon, self._tip))
        except Exception:
            pass

    def notify(self, title: str, message: str) -> None:
        """Show a native Windows system tray balloon notification (no popups blocking work)."""
        if not self.available or not self.hwnd:
            return
        try:
            import win32gui

            hicon = self._get_hicon(self._state)
            flags = win32gui.NIF_INFO | win32gui.NIF_ICON | win32gui.NIF_TIP | win32gui.NIF_MESSAGE
            win32gui.Shell_NotifyIcon(
                win32gui.NIM_MODIFY,
                (self.hwnd, 0, flags, self._wm_tray, hicon, self._tip, message[:240], 10, title[:60], win32gui.NIIF_INFO),
            )
        except Exception:
            pass

    def _run(self) -> None:
        import win32api
        import win32con
        import win32gui

        wm_tray = win32con.WM_USER + 20
        self._wm_tray = wm_tray
        app = self.app

        def _show_menu(hwnd: int) -> None:
            port = int(app.settings["app_port"])
            st = self._state
            status_lbl = {
                "running": f"Status: ● Running (Port {port})",
                "starting": f"Status: ● Starting... (Port {port})",
                "stopped": f"Status: ● Stopped (Port {port})",
            }.get(st, f"Status: Port {port}")
            menu = win32gui.CreatePopupMenu()
            win32gui.AppendMenu(menu, win32con.MF_STRING | win32con.MF_GRAYED, self.ID_STATUS, status_lbl)
            win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
            open_flags = win32con.MF_STRING | (0 if st == "running" else win32con.MF_GRAYED)
            start_flags = win32con.MF_STRING | (win32con.MF_GRAYED if st in ("running", "starting") else 0)
            stop_flags = win32con.MF_STRING | (win32con.MF_GRAYED if st == "stopped" else 0)
            win32gui.AppendMenu(menu, open_flags, self.ID_OPEN, "Open ERPNext")
            win32gui.AppendMenu(menu, win32con.MF_STRING, self.ID_SHOW, "Show Control Center")
            win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
            win32gui.AppendMenu(menu, start_flags, self.ID_START, "Start ERPNext")
            win32gui.AppendMenu(menu, stop_flags, self.ID_STOP, "Stop ERPNext")
            win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
            win32gui.AppendMenu(menu, win32con.MF_STRING, self.ID_EXIT, "Exit")
            pos = win32gui.GetCursorPos()
            win32gui.SetForegroundWindow(hwnd)
            win32gui.TrackPopupMenu(menu, win32con.TPM_LEFTALIGN | win32con.TPM_BOTTOMALIGN, pos[0], pos[1], 0, hwnd, None)
            win32gui.PostMessage(hwnd, win32con.WM_NULL, 0, 0)

        def _wnd_proc(hwnd: int, msg: int, wparam: int, lparam: int) -> int:
            if msg == self.WM_SHOW_EXISTING:
                app.root.after(0, app.show_window)
                return 0
            if msg == wm_tray:
                if lparam in (win32con.WM_LBUTTONUP, win32con.WM_LBUTTONDBLCLK):
                    app.root.after(0, app.show_window)
                elif lparam == win32con.WM_RBUTTONUP:
                    _show_menu(hwnd)
            elif msg == win32con.WM_COMMAND:
                cmd = win32api.LOWORD(wparam)
                if cmd == self.ID_OPEN:
                    app.root.after(0, app.open_app)
                elif cmd == self.ID_SHOW:
                    app.root.after(0, app.show_window)
                elif cmd == self.ID_START:
                    app.root.after(0, app.start_app)
                elif cmd == self.ID_STOP:
                    app.root.after(0, app.stop_app)
                elif cmd == self.ID_EXIT:
                    app.root.after(0, app.quit_app)
            elif msg == win32con.WM_CLOSE:
                try:
                    win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, (hwnd, 0))
                except Exception:
                    pass
                win32gui.DestroyWindow(hwnd)
            elif msg == win32con.WM_DESTROY:
                win32gui.PostQuitMessage(0)
            return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

        wc = win32gui.WNDCLASS()
        wc.hInstance = win32api.GetModuleHandle(None)
        wc.lpszClassName = "FWPERPNextTrayClass"
        wc.lpfnWndProc = _wnd_proc
        try:
            class_atom = win32gui.RegisterClass(wc)
        except Exception:
            class_atom = wc.lpszClassName

        self.hwnd = win32gui.CreateWindow(
            class_atom, "FWPERPNextTray", 0, 0, 0, 0, 0, 0, 0, wc.hInstance, None
        )
        self._hicon_fallback = win32gui.LoadIcon(0, win32con.IDI_APPLICATION)
        hicon = self._get_hicon(self._state)

        port = int(app.settings["app_port"])
        self._tip = f"ERPNext for Windows (Port {port})"
        nid = (self.hwnd, 0, win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP, wm_tray, hicon, self._tip)
        win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, nid)
        win32gui.PumpMessages()


class ControlCenterApp:
    def __init__(self, root: tk.Tk, start_in_tray: bool = False) -> None:
        self.root = root
        self.proc: subprocess.Popen[str] | None = None
        self.settings = load_settings(DATA_ROOT)
        self.log_visible = False
        self.icon_path = self._find_icon_path()

        root.title("ERPNext for Windows")
        root.geometry("470x560")
        root.resizable(False, False)
        root.configure(bg="#f8fafc")
        self._set_window_icon(root)

        self._last_state: str = ""
        self.tray = _WinTrayIcon(self, self.icon_path)
        self.tray.start()
        root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        tk.Label(
            root, text="ERPNext for Windows",
            font=("Segoe UI", 16, "bold"), bg="#f8fafc", fg="#111827"
        ).pack(pady=(16, 2))

        self.status_var = tk.StringVar(value="Checking status...")
        self.status_lbl = tk.Label(
            root, textvariable=self.status_var,
            font=("Segoe UI", 10, "bold"), bg="#f8fafc", fg="#4b5563"
        )
        self.status_lbl.pack(pady=(0, 6))

        self.info_var = tk.StringVar(value="")
        tk.Label(
            root, textvariable=self.info_var,
            font=("Segoe UI", 9), bg="#e2e8f0", fg="#1e293b",
            justify="center", padx=12, pady=7, width=52
        ).pack(pady=(0, 8))

        # Progress container — hidden by default, shown ONLY when Start ERPNext is clicked!
        self.progress_visible = False
        self.progress_frame = tk.Frame(root, bg="#f8fafc")
        self.progress_var = tk.IntVar(value=0)
        self.progress_bar = ttk.Progressbar(
            self.progress_frame, orient="horizontal", length=365, mode="determinate", variable=self.progress_var, maximum=100
        )
        self.progress_bar.pack(pady=(0, 4))

        self.note_var = tk.StringVar(value="Ready.")
        self.note_lbl = tk.Label(
            root, textvariable=self.note_var,
            font=("Segoe UI", 9, "bold"), bg="#f8fafc", fg="#334155", wraplength=410
        )
        self.note_lbl.pack(pady=(0, 8))

        btn_frame = tk.Frame(root, bg="#f8fafc")
        btn_frame.pack(pady=0, fill="x", padx=52)

        self.open_btn = self._btn(btn_frame, "Open ERPNext", self.open_app, "#111827", "#ffffff")
        self.start_btn = self._btn(btn_frame, "Start ERPNext", self.start_app, "#16a34a", "#ffffff")
        self.stop_btn = self._btn(btn_frame, "Stop ERPNext", self.stop_app, "#dc2626", "#ffffff")
        self._btn(btn_frame, "Backup Now", self.run_backup, "#2563eb", "#ffffff")
        self._btn(btn_frame, "Settings (Database, Port & Network)", self.open_settings, "#475569", "#ffffff")

        row_tools = tk.Frame(btn_frame, bg="#f8fafc")
        row_tools.pack(fill="x", pady=4)
        tk.Button(
            row_tools, text="Open Backups Folder", command=self.open_backups,
            font=("Segoe UI", 9, "bold"), bg="#e2e8f0", fg="#1e293b", relief="flat", cursor="hand2", pady=5
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.log_btn = tk.Button(
            row_tools, text="Show Activity Log", command=self.toggle_log,
            font=("Segoe UI", 9, "bold"), bg="#e2e8f0", fg="#1e293b", relief="flat", cursor="hand2", pady=5
        )
        self.log_btn.pack(side="left", expand=True, fill="x", padx=(4, 0))

        self.log_box = scrolledtext.ScrolledText(
            root, height=8, width=54, font=("Consolas", 8), bg="#0f172a", fg="#e2e8f0", state="disabled"
        )

        self.autostart_var = tk.BooleanVar(value=is_autostart_enabled() or is_boot_service_installed())
        tk.Checkbutton(
            root,
            text="Auto-start on PC restart (runs without login + admin tray)",
            variable=self.autostart_var,
            command=self._toggle_autostart,
            bg="#f8fafc",
            fg="#334155",
            font=("Segoe UI", 8, "bold"),
            activebackground="#f8fafc",
        ).pack(pady=(2, 2))

        tk.Label(
            root,
            text="Closing this window keeps ERPNext running in the system tray.",
            font=("Segoe UI", 8), bg="#f8fafc", fg="#64748b"
        ).pack(pady=(0, 2))

        tk.Label(
            root,
            text="First-time default login: Administrator / Admin@Fwp123 (change after sign-in)",
            font=("Segoe UI", 8), bg="#f8fafc", fg="#94a3b8"
        ).pack(pady=(2, 8))

        self._refresh_info()
        self.refresh_status()
        if start_in_tray:
            self.root.after(150, self.hide_to_tray)
            self.root.after(500, self.start_app)

    def _btn(self, parent: tk.Widget, text: str, cmd: object, bg: str, fg: str) -> tk.Button:
        b = tk.Button(
            parent, text=text, command=cmd,  # type: ignore[arg-type]
            font=("Segoe UI", 10, "bold"), bg=bg, fg=fg,
            relief="flat", cursor="hand2", pady=6
        )
        b.pack(fill="x", pady=3)
        return b

    def _find_icon_path(self) -> pathlib.Path | None:
        for cand in (
            ROOT / "assets-manifest" / "erpnext.ico",
            ROOT / "packaging" / "erpnext.ico",
        ):
            if cand.is_file():
                return cand
        return None

    def _set_window_icon(self, root: tk.Tk) -> None:
        if self.icon_path:
            try:
                root.iconbitmap(str(self.icon_path))
            except Exception:
                pass

    def _toggle_autostart(self) -> None:
        want = bool(self.autostart_var.get())
        set_autostart_enabled(want)
        port = int(self.settings["app_port"])
        ok, _msg = set_boot_service(want, port)
        if not ok and want:
            messagebox.showinfo(
                "ERPNext Auto-Start",
                "Tray auto-start enabled. To also start BEFORE Windows login, run Control Center as Administrator once.",
            )
        self.autostart_var.set(is_autostart_enabled() or is_boot_service_installed())

    def show_window(self) -> None:
        self.root.deiconify()
        self.root.lift()
        try:
            self.root.focus_force()
        except Exception:
            pass

    def hide_to_tray(self) -> None:
        if self.tray.available:
            self.root.withdraw()
        else:
            self.root.iconify()

    def quit_app(self) -> None:
        port = int(self.settings["app_port"])
        if is_port_open(port):
            if not messagebox.askyesno("Exit ERPNext", "Stop ERPNext and exit Control Center?"):
                return
            self.stop_app()
            self.root.after(1200, self._final_exit)
            return
        self._final_exit()

    def _final_exit(self) -> None:
        self.tray.stop()
        self.root.destroy()

    def _show_progress(self, show: bool) -> None:
        if show and not self.progress_visible:
            self.progress_frame.pack(before=self.note_lbl, pady=(0, 2))
            self.progress_visible = True
            self.root.geometry("470x755" if self.log_visible else "470x590")
        elif not show and self.progress_visible:
            self.progress_frame.pack_forget()
            self.progress_visible = False
            self.root.geometry("470x730" if self.log_visible else "470x560")

    def toggle_log(self) -> None:
        extra_h = 30 if self.progress_visible else 0
        if self.log_visible:
            self.log_box.pack_forget()
            self.root.geometry(f"470x{560 + extra_h}")
            self.log_btn.configure(text="Show Activity Log")
            self.log_visible = False
        else:
            self.root.geometry(f"470x{730 + extra_h}")
            self.log_box.pack(fill="x", padx=22, pady=(4, 2))
            self.log_btn.configure(text="Hide Activity Log")
            self.log_visible = True

    def _append_log(self, line: str) -> None:
        clean = line.strip()
        if not clean:
            return
        self.log_box.configure(state="normal")
        self.log_box.insert("end", clean + "\n")
        self.log_box.see("end")
        # Keep log box bounded
        if int(self.log_box.index("end-1c").split(".")[0]) > 400:
            self.log_box.delete("1.0", "50.0")
        self.log_box.configure(state="disabled")

    def _refresh_info(self) -> None:
        self.settings = load_settings(DATA_ROOT)
        urls = get_access_urls(self.settings)
        db_lbl = "External Database" if self.settings["db_mode"] == "external" else "Built-in Database"
        lines = [f"Database: {db_lbl}  |  Port: {self.settings['app_port']}", f"Local URL: {urls['local']}"]
        if "lan" in urls:
            lines.append(f"Network URL: {urls['lan']}")
        if "public" in urls:
            lines.append(f"Public URL: {urls['public']}")
        self.info_var.set("\n".join(lines))

    def _sync_button_states(self, state: str) -> None:
        if state == "running":
            self.open_btn.configure(state="normal")
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
        elif state == "starting":
            self.open_btn.configure(state="disabled")
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
        else:
            self.open_btn.configure(state="disabled")
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")

    def refresh_status(self) -> None:
        port = int(self.settings["app_port"])
        cur_note = (self.note_var.get() or "").lower()
        if is_erpnext_healthy(port, self.settings):
            new_state = "running"
            self.status_var.set("● Running — Ready to Use")
            self.status_lbl.configure(fg="#15803d")
            self.tray.update_state("running", f"ERPNext Running (Port {port})")
            if self.progress_visible:
                self.progress_var.set(100)
                self.note_var.set("ERPNext is live and ready to use!")
                self._show_progress(False)
            elif any(k in cur_note for k in ("stopped", "stopping", "starting", "ready.", "ready to start", "issue detected", "temporary snag", "checking application")):
                self.note_var.set("ERPNext is live and ready to use.")
            if self._last_state and self._last_state != "running":
                self.tray.notify("ERPNext for Windows", f"ERPNext is Running (Port {port}) — Ready to use!")
        elif is_port_open(port) and str(self.settings.get("db_mode", "builtin")) != "external" and not is_port_open(_BUILTIN_DB_PORT):
            new_state = "stopped"
            self.status_var.set("● Stopped (Recovering port)")
            self.status_lbl.configure(fg="#b45309")
            self.tray.update_state("stopped", f"ERPNext Needs Restart (Port {port})")
        elif (self.proc is not None and self.proc.poll() is None) or (getattr(self, "_boot_starting_until", 0.0) > __import__("time").monotonic()):
            new_state = "starting"
            self.status_var.set("● Setting up / Starting...")
            self.status_lbl.configure(fg="#b45309")
            self.tray.update_state("starting", f"ERPNext Starting... (Port {port})")
        else:
            new_state = "stopped"
            self.status_var.set("● Stopped")
            self.status_lbl.configure(fg="#b91c1c")
            self.tray.update_state("stopped", f"ERPNext Stopped (Port {port})")
            if any(k in cur_note for k in ("live and ready", "already running", "starting erpnext", "starting background")):
                self.note_var.set("Ready to start.")
            if self._last_state == "running":
                self.tray.notify("ERPNext for Windows", "ERPNext stopped safely.")
        self._sync_button_states(new_state)
        self._last_state = new_state
        self.root.after(1500, self.refresh_status)

    def open_settings(self) -> None:
        SettingsDialog(self.root, self._refresh_info)

    def open_app(self) -> None:
        port = int(self.settings["app_port"])
        if not is_erpnext_healthy(port, self.settings):
            messagebox.showinfo("ERPNext", "Please click 'Start ERPNext' first.")
            return
        webbrowser.open(f"http://127.0.0.1:{port}")

    def _stream_process_output(self, proc: subprocess.Popen[str]) -> None:
        assert proc.stdout is not None
        for raw_line in iter(proc.stdout.readline, ""):
            line = raw_line.replace("\r", "\n")
            for part in line.split("\n"):
                if not part.strip():
                    continue
                pct, msg = parse_progress_line(part)
                self.root.after(0, lambda t=part: self._append_log(t))
                if pct is not None:
                    self.root.after(0, lambda v=pct: self.progress_var.set(max(self.progress_var.get(), v)))
                if msg:
                    self.root.after(0, lambda m=msg: self.note_var.set(m))
        rc = proc.wait()
        if rc != 0 and self.proc is proc:
            self.root.after(0, lambda: self.note_var.set("Startup stopped with an issue. Click 'Show Activity Log' to view."))

    def start_app(self) -> None:
        self._refresh_info()
        port = int(self.settings["app_port"])
        if is_erpnext_healthy(port, self.settings):
            self._show_progress(False)
            self.note_var.set(f"ERPNext is already running on port {port}.")
            return
        # Clean up any half-stopped orphaned web/worker/scheduler/redis/socket process left inside ROOT (FWP-019)
        if is_port_open(port) or not is_erpnext_healthy(port, self.settings):
            _kill_app_owned_port_pids([port, _BUILTIN_SOCKETIO_PORT, _BUILTIN_REDIS_PORT], include_background_workers=True)
        first_run = not (DATA_ROOT / "sites" / SITE_NAME / "site_config.json").is_file()
        self.progress_var.set(2)
        self._show_progress(True)
        self.tray.update_state("starting", f"ERPNext Starting... (Port {port})")
        self.tray.notify("ERPNext for Windows", f"Starting ERPNext on port {port}...")
        self.note_var.set(
            "Starting first-time setup (takes ~2–3 minutes)..." if first_run else "Starting ERPNext services..."
        )
        self._append_log("--- Starting ERPNext ---")
        # Prefer the Session-0 boot service task if installed (keeps running independently of tray/login!)
        if not first_run and is_boot_service_installed():
            try:
                res = subprocess.run(
                    ["schtasks", "/Run", "/TN", _BOOT_TASK_NAME],
                    capture_output=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    timeout=10,
                )
                if res.returncode == 0:
                    self._boot_starting_until = __import__("time").monotonic() + 90.0
                    self.note_var.set(f"Starting ERPNext background service on port {port}...")
                    return
            except Exception:
                pass
        try:
            py_exe = find_python_exe(ROOT)
            env = build_python_env(ROOT, DATA_ROOT)
            env["PYTHONUNBUFFERED"] = "1"
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self.proc = subprocess.Popen(
                [str(py_exe), "-u", str(SITE_RUNNER), "--serve", "--port", str(port)],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=flags,
            )
            threading.Thread(target=self._stream_process_output, args=(self.proc,), daemon=True).start()
        except Exception as exc:
            self.note_var.set("Could not start ERPNext. Check settings or disk space.")
            self._append_log(f"ERROR: {exc}")
            messagebox.showerror("ERPNext", "Could not start ERPNext. Please check installation.")

    def stop_app(self) -> None:
        self.note_var.set("Stopping ERPNext safely...")
        self._append_log("--- Stopping ERPNext ---")
        port = int(self.settings["app_port"])

        def _stop() -> None:
            import time

            # 1. Stop Session-0 boot service task if installed
            if is_boot_service_installed():
                try:
                    subprocess.run(
                        ["schtasks", "/End", "/TN", _BOOT_TASK_NAME],
                        capture_output=True, timeout=10,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                except Exception:
                    pass
            # 2. Gracefully shut down built-in MariaDB first (wait cleanly so Aria/InnoDB flush safely)
            if self.settings["db_mode"] != "external":
                secret = _read_root_secret()
                if secret:
                    try:
                        mbin = find_mariadb_bin(ROOT)
                        subprocess.run(
                            [str(mbin / "mariadb-admin.exe"), "-h", "127.0.0.1", "-P", str(_BUILTIN_DB_PORT), "-u", "root", f"-p{secret}", "shutdown"],
                            capture_output=True, timeout=15,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        )
                    except Exception:
                        pass
                for _ in range(20):
                    if not is_port_open(_BUILTIN_DB_PORT):
                        break
                    time.sleep(0.4)
            # 3. Terminate tracked child process tree (if started by this window)
            if self.proc is not None and self.proc.poll() is None:
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(self.proc.pid)],
                    capture_output=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            self.proc = None
            self._boot_starting_until = 0.0
            # 4. Terminate any orphaned non-DB processes owned by ROOT (never force-kill mariadbd.exe!)
            _kill_app_owned_port_pids(
                [port, _BUILTIN_SOCKETIO_PORT, _BUILTIN_REDIS_PORT],
                include_background_workers=True,
            )
            for _ in range(10):
                if not is_port_open(port):
                    break
                time.sleep(0.3)
            still_open = is_port_open(port)
            self.root.after(0, lambda: self.progress_var.set(0))
            self.root.after(0, lambda: self._show_progress(False))
            if still_open:
                self.root.after(0, lambda: self.note_var.set(f"Port {port} is still busy — please retry Stop."))
            else:
                self.root.after(0, lambda: self.note_var.set("ERPNext stopped safely."))

        threading.Thread(target=_stop, daemon=True).start()

    def run_backup(self) -> None:
        db_host = self.settings["db_host"] if self.settings["db_mode"] == "external" else "127.0.0.1"
        db_port = int(self.settings["db_port"]) if self.settings["db_mode"] == "external" else _BUILTIN_DB_PORT
        if not is_port_open(db_port, db_host):
            messagebox.showwarning("ERPNext Backup", "Please start ERPNext before taking a backup.")
            return
        self.note_var.set("Creating backup...")

        def _work() -> None:
            try:
                py_exe = find_python_exe(ROOT)
                env = build_python_env(ROOT, DATA_ROOT)
                res = subprocess.run(
                    [str(py_exe), str(BACKUP_SCRIPT)],
                    cwd=str(ROOT), env=env, capture_output=True, text=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                ok = res.returncode == 0
            except Exception:
                ok = False
            if ok:
                self.root.after(0, lambda: self.note_var.set("Backup saved safely."))
                self.root.after(0, lambda: messagebox.showinfo("ERPNext Backup", "Backup completed successfully."))
            else:
                self.root.after(0, lambda: self.note_var.set("Backup could not finish."))
                self.root.after(0, lambda: messagebox.showerror("ERPNext Backup", "Please try again after checking disk space."))

        threading.Thread(target=_work, daemon=True).start()

    def open_backups(self) -> None:
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(BACKUPS_DIR))  # type: ignore[attr-defined]


_INSTANCE_MUTEX = None


def _acquire_single_instance_or_restore(start_in_tray: bool) -> bool:
    """Ensure strictly ONE Control Center & tray icon per user session.
    If already running, restores the existing window (when launched interactively) and returns False."""
    global _INSTANCE_MUTEX
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        k32 = ctypes.windll.kernel32
        handle = k32.CreateMutexW(None, False, "Local\\FWPERPNextControlCenterMutex")
        err = k32.GetLastError()
        _INSTANCE_MUTEX = handle
        if err == 183:  # ERROR_ALREADY_EXISTS
            if not start_in_tray:
                try:
                    import win32gui

                    tray_hwnd = win32gui.FindWindow("FWPERPNextTrayClass", "FWPERPNextTray")
                    if tray_hwnd:
                        win32gui.PostMessage(tray_hwnd, _WinTrayIcon.WM_SHOW_EXISTING, 0, 0)
                except Exception:
                    pass
            return False
    except Exception:
        pass
    return True


def main() -> None:
    start_in_tray = "--tray" in sys.argv[1:]
    # Auto-start tray companion runs ONLY for Windows Administrators-group users (S-1-5-32-544)
    if start_in_tray and not _is_user_in_administrators_group():
        return
    if not _acquire_single_instance_or_restore(start_in_tray):
        return
    root = tk.Tk()
    ControlCenterApp(root, start_in_tray=start_in_tray)
    root.mainloop()


if __name__ == "__main__":
    main()
