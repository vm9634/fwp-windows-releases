# Changelog

All notable user-facing changes for **ERPNext for Windows** are listed in reverse chronological order.

## [0.6.9] — 2027-01-01
### Added
- **Full Workspace Parity (`fwp_simple_ui v0.9.19`):** Added all 36 remaining ERPNext workspace DocTypes (including a dedicated **Loans & Lending** tab, Tax Rule, Prospect, Plant Floor, Quality Goal/Procedure, Service Level Agreement, Project Type/Template, Leave Policy, Income Tax Slab, and more) — 100% coverage across all 34 public workspaces.
- **Improved Classic & Left–Right Reports (`v0.9.17`–`v0.9.18`):** Exact leaf-level Classic Format footer totals (zero double-counting on Balance Sheet, P&L, General Ledger, Stock Balance, and Bank Reconciliation), reliable auto-bar on slow direct report reloads, and clean BOM Variance side-by-side labels.

### Fixed
- **Singleton Background Workers & Clean Stop:** Enforced cross-session locks so restarts never leave duplicate background workers/schedulers running; Stop now cleans up all app-owned background processes safely.
- **Consistent Control Center Status & Smart Buttons:** Status headline and note always stay in sync; `Open`, `Start`, and `Stop` buttons automatically enable/disable based on real service health; raw technical startup notices are routed to Activity Log.
- **Safe Database Shutdown & Automatic Crash Recovery:** Always shuts down the built-in database gracefully and automatically repairs Aria system logs after unexpected power cuts or crashes without touching business data.

## [0.6.8] — 2027-01-01
### Added
- Universal **Print / Export / Email** header bar across forms, lists, hubs, settings, and reports.
- Universal drillable **Standard View | Classic Format | Left–Right View** switcher across applicable ERPNext reports and **Day Book** (with persistent mode across drill-downs and Back).
- Auto-apply **Day Book** filters (no separate Apply button required).
- Pure default ERPNext masters on fresh installations.

### Fixed
- Clean Print & CSV exports with interactive arrows removed.
- Fixed Qty vs currency formatting on Stock Ledger and BOM Variance, GST Balance column mappings, and GL vs PL comparison mappings.

## [0.6.7] — 2026-12-29
### Fixed
- Allowed bundled NTFS asset junctions during static serving when Program and Data folders are separate.

## [0.6.6] — 2026-12-29
### Added
- Encrypted at-rest password storage for external database connections on Windows.
- Bundled Payments and Lending apps alongside India Compliance, HRMS, and EXIM.

### Fixed
- Fixed Link dropdown item ordering bug across ERPNext forms.

## [0.6.5] — 2026-12-29
### Added
- Fast startup schema integrity check & auto-sync for missing Custom Field columns after interrupted upgrades.

## [0.6.4] — 2026-12-29
### Added
- Pre-login Windows boot service option (`Auto-start on PC restart`).
- Searchable global option finder (`Find Any Option`).
- Mobile-friendly responsive sidebar layout in Simple Business Mode.
- Direct top-level `Journal Entry` shortcut in Basic sidebar.

### Fixed
- Upgrade installer safely shuts down running app processes before updating files.
- Clean orphan port recovery on Start/Stop.

## [0.6.3] — 2026-12-28
### Added
- Single-instance Control Center & system tray icon with Green/Amber/Red status dot and native Windows balloon notifications.
- Safe self-healing resume for interrupted bundled app upgrades.

## [0.5.2] — 2026-12-27
### Added
- Initial self-contained native Windows installer with built-in database, live setup progress bar, collapsible activity log, backups, and settings dialog.

