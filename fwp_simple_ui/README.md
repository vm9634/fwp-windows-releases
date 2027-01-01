# fwp_simple_ui

Optional **Simple Business Mode** overlay app for **Frappe/ERPNext v15** on Windows.

- **Zero core edits:** Leaves upstream `frappe`, `erpnext`, `india_compliance`, `hrms`, and `exim` 100% untouched.
- **Default OFF per user:** Users toggle **Simple Business Mode** right from the top-right User Profile menu dropdown (tick/untick checkbox) or inside User Profile, with **3 Menu Levels (`Basic` / `Regular` / `Advance`)**.
- **Dedicated Modules:**
  - **Home** (KPIs + Quick Keyboard Entry `F4–F9`)
  - **Day Book** (all transactions across all modules & all statuses with Filter, Group By, Sort, Export)
  - **All Masters** (8 clean horizontal sub-tabs across `Basic` / `Regular` / `Advance`)
  - **All Reports** (Category Menu → Sub-Menu → Report hub with Filter, Group, Sort, Search)
- **Progressive Forms:** `+ More Details` and `+ Advanced Settings` collapsible sections on key daily forms without hiding mandatory fields or altering calculations.
- **Indian Starter Presets:** Common UOMs, Payment Modes, Payment Terms, Expense Claim Types, Landed Cost charge templates, and 4 COA preset definitions (Trading, Service, Manufacturing, Export/Import).
- **Setup Wizard Width Fix (`FWP-018`):** Clean centered container sizing on `/app/setup-wizard/0`.

