# Contributing to ERPNext for Windows

Thank you for contributing! We welcome bug reports, documentation improvements, compatibility adapters, and pull requests.

## Guidelines
1. **Keep upstream clean:** Do not modify core Frappe or ERPNext logic for OS quirks — isolate Windows adaptations inside `compatibility/` or `src/fwp/`.
2. **Native Windows only:** Changes must not require Docker, WSL, or Linux VMs at runtime.
3. **Never commit secrets or user data:** Do not commit `.env`, API keys, tokens, database files, backups, or installer binaries.
4. **Run tests before opening a PR:**
   ```powershell
   python -m unittest -v tests/contracts/test_win_compat_contracts.py tests/contracts/test_fwp_settings.py tests/contracts/test_fwp_simple_ui.py
   ```
5. **Keep PRs focused:** Include a clear description of the problem, root cause, fix, and test result.

## Reporting Bugs
Please open a GitHub Issue with:
- Windows version (e.g., Windows 11 23H2 / Server 2022)
- Installer version (e.g., `v0.6.9`)
- Steps to reproduce and any relevant error text from **Show Activity Log** (redact personal/company details and passwords first!).

