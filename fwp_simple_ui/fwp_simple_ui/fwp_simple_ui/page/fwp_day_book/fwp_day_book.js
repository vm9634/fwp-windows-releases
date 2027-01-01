frappe.pages["fwp-day-book"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: "Day Book",
    single_column: false,
  });

  const $root = $('<div class="fwp-split-shell"></div>').appendTo(page.body);
  let lastRows = [];
  let modules = [];
  let statuses = [];
  let currency = "INR";
  let subHidden = false;
  let viewMode = "standard"; // "standard" | "leftright"
  let state = {
    from_date: frappe.datetime.month_start(),
    to_date: frappe.datetime.get_today(),
    module: "",
    status: "",
    search: "",
    group_by: "none",
    sort_by: "date",
    sort_dir: "desc",
  };

  function render() {
    const prevActive = document.activeElement;
    const keepFocus = prevActive && prevActive.id === "fwp-db-search";
    const selStart = keepFocus ? prevActive.selectionStart : null;
    const selEnd = keepFocus ? prevActive.selectionEnd : null;
    if (keepFocus) state.search = prevActive.value;

    const esc = window.fwp_ui.esc;
    const fmt = (v) => window.fwp_ui.fmtCurrency(v, currency);
    $root.toggleClass("fwp-sub-hidden", subHidden);

    const rowHtml = (r, idx) => `
      <tr class="fwp-clickable-row" data-dt="${esc(r.doctype)}" data-nm="${esc(r.name)}">
        <td>${esc(r.date)}</td>
        <td>${esc(r.module)}</td>
        <td>${esc(r.voucher_type)}</td>
        <td><a href="${esc(r.route)}" class="fwp-db-open" data-dt="${esc(r.doctype)}" data-nm="${esc(r.name)}" style="font-weight:600;color:#0284c7;">${esc(r.name)}</a></td>
        <td>${r.party ? esc(r.party) : "&mdash;"}</td>
        <td style="text-align:right;">${fmt(r.amount)}</td>
        <td><span class="fwp-badge">${esc(r.status)}</span></td>
      </tr>`;

    let tbodyHtml = "";
    if (!lastRows.length) {
      tbodyHtml = `<tr><td colspan="7" style="text-align:center;color:#4b7496;padding:24px;">No entries found.</td></tr>`;
    } else if (state.group_by === "none") {
      tbodyHtml = lastRows.map(rowHtml).join("");
    } else {
      const groups = {};
      lastRows.forEach((r) => {
        const k = r[state.group_by] || "Other";
        if (!groups[k]) groups[k] = [];
        groups[k].push(r);
      });
      tbodyHtml = Object.keys(groups)
        .sort()
        .map((g) => {
          const gSum = groups[g].reduce((acc, x) => acc + (x.docstatus === 2 ? 0 : Number(x.amount || 0)), 0);
          return `<tr class="fwp-group-row"><td colspan="5">${esc(g)} (${groups[g].length})</td><td style="text-align:right;">${fmt(gSum)}</td><td></td></tr>` + groups[g].map(rowHtml).join("");
        })
        .join("");
    }

    const activeMods = new Set(lastRows.map((r) => r.module).filter(Boolean)).size;
    const totalAmt = lastRows.reduce((a, r) => a + (r.docstatus === 2 ? 0 : Number(r.amount || 0)), 0);

    // Split entries into Inflows / Receipts vs Outflows / Payments for Left–Right View
    const isInflow = (r) => /sales|receipt|income|credit note|customer/i.test(`${r.module || ""} ${r.voucher_type || ""}`);
    const inflowRows = lastRows.filter((r) => r.docstatus !== 2 && isInflow(r));
    const outflowRows = lastRows.filter((r) => r.docstatus !== 2 && !isInflow(r));
    const inflowTotal = inflowRows.reduce((a, r) => a + Number(r.amount || 0), 0);
    const outflowTotal = outflowRows.reduce((a, r) => a + Number(r.amount || 0), 0);
    const lrRow = (r) => `
      <div class="fwp-tf-row is-drill" data-dt="${esc(r.doctype)}" data-nm="${esc(r.name)}" title="Open ${esc(r.doctype)} ${esc(r.name)}">
        <span class="fwp-tf-row-lbl">${esc(r.name)}<span class="fwp-tf-row-sub">${esc(r.voucher_type)}${r.party ? " &bull; " + esc(r.party) : ""}</span></span>
        <span class="fwp-tf-row-amt">${fmt(r.amount)}</span>
      </div>`;

    const tableSectionHtml =
      viewMode === "leftright"
        ? `<div class="fwp-tf-wrap">
            <div class="fwp-tf-head">
              <div><strong>Day Book</strong> &mdash; ${esc(state.from_date)} to ${esc(state.to_date)} (Left&ndash;Right View)</div>
            </div>
            <div class="fwp-tf-grid">
              <div class="fwp-tf-col">
                <div class="fwp-tf-col-hdr"><span>Inflow / Sales &amp; Receipts (${inflowRows.length})</span><span>Amount (${esc(currency)})</span></div>
                <div class="fwp-tf-rows">${inflowRows.length ? inflowRows.map(lrRow).join("") : `<div style="padding:14px;color:#64748b;font-size:12px;">No inflow entries.</div>`}</div>
                <div class="fwp-tf-total"><span>Total Inflow</span><span>${fmt(inflowTotal)}</span></div>
              </div>
              <div class="fwp-tf-col">
                <div class="fwp-tf-col-hdr"><span>Outflow / Purchase &amp; Others (${outflowRows.length})</span><span>Amount (${esc(currency)})</span></div>
                <div class="fwp-tf-rows">${outflowRows.length ? outflowRows.map(lrRow).join("") : `<div style="padding:14px;color:#64748b;font-size:12px;">No outflow entries.</div>`}</div>
                <div class="fwp-tf-total"><span>Total Outflow</span><span>${fmt(outflowTotal)}</span></div>
              </div>
            </div>
          </div>`
        : `<div class="fwp-table-wrap"><table class="fwp-table"><thead><tr>
            <th>Date</th><th>Module</th><th>Type</th><th>Document No.</th><th>Party</th><th style="text-align:right;">Amount</th><th>Status</th>
          </tr></thead><tbody>${tbodyHtml}</tbody></table></div>`;

    const tabs = [
      { id: "none", label: "All Entries" },
      { id: "date", label: "By Date" },
      { id: "module", label: "By Module" },
      { id: "status", label: "By Status" },
      { id: "party", label: "By Party" },
    ];

    $root.html(`
      <aside class="fwp-left-tabs">
        <div class="fwp-left-tab-hdr">
          <span>View</span>
          <button type="button" class="fwp-rail-hide-btn" id="fwp-db-hide-sub" title="Hide Tabs" style="width:22px;height:22px;font-size:12px;">&#8249;</button>
        </div>
        ${tabs
          .map(
            (t) => `<button type="button" class="fwp-left-tab ${state.group_by === t.id ? "active" : ""}" data-grp="${t.id}"><span>${t.label}</span></button>`
          )
          .join("")}
      </aside>
      <div class="fwp-split-main">
        <div class="fwp-toolbar">
          ${subHidden ? `<button type="button" class="fwp-show-sub-btn" id="fwp-db-show-sub">&#9776; Tabs</button>` : ""}
          <input type="date" id="fwp-db-from" value="${esc(state.from_date)}" />
          <input type="date" id="fwp-db-to" value="${esc(state.to_date)}" />
          <select id="fwp-db-module"><option value="">All Modules</option>${modules.map((m) => `<option value="${esc(m)}" ${m === state.module ? "selected" : ""}>${esc(m)}</option>`).join("")}</select>
          <select id="fwp-db-status"><option value="">All Statuses</option>${statuses.map((s) => `<option value="${esc(s)}" ${s === state.status ? "selected" : ""}>${esc(s)}</option>`).join("")}</select>
          <select id="fwp-db-sort">
            <option value="date:desc" ${state.sort_by + ":" + state.sort_dir === "date:desc" ? "selected" : ""}>Newest First</option>
            <option value="date:asc" ${state.sort_by + ":" + state.sort_dir === "date:asc" ? "selected" : ""}>Oldest First</option>
            <option value="amount:desc" ${state.sort_by + ":" + state.sort_dir === "amount:desc" ? "selected" : ""}>Highest Amount</option>
            <option value="amount:asc" ${state.sort_by + ":" + state.sort_dir === "amount:asc" ? "selected" : ""}>Lowest Amount</option>
            <option value="module:asc" ${state.sort_by + ":" + state.sort_dir === "module:asc" ? "selected" : ""}>Module (A-Z)</option>
            <option value="status:asc" ${state.sort_by + ":" + state.sort_dir === "status:asc" ? "selected" : ""}>Status (A-Z)</option>
            <option value="party:asc" ${state.sort_by + ":" + state.sort_dir === "party:asc" ? "selected" : ""}>Party (A-Z)</option>
          </select>
          <input type="text" id="fwp-db-search" value="${esc(state.search)}" placeholder="Search..." style="min-width:150px;flex:1;" />
          <button class="btn btn-default btn-sm" id="fwp-db-export">Export CSV</button>
        </div>
        <div class="fwp-kpi-grid">
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Entries</div><div class="fwp-kpi-value">${lastRows.length}</div></div>
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Total Value</div><div class="fwp-kpi-value">${fmt(totalAmt)}</div></div>
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Modules</div><div class="fwp-kpi-value">${activeMods}</div></div>
        </div>
        <div class="fwp-db-mode-bar">
          <div class="fwp-tf-toggle">
            <button type="button" class="fwp-tf-tab ${viewMode === "standard" ? "active" : ""}" data-dbmode="standard">Classic List</button>
            <button type="button" class="fwp-tf-tab ${viewMode === "leftright" ? "active" : ""}" data-dbmode="leftright">Left&ndash;Right View</button>
          </div>
          <span style="font-size:11.5px;color:#0369a1;font-weight:600;">Click any voucher to open directly</span>
        </div>
        ${tableSectionHtml}
      </div>
    `);

    $root.find("#fwp-db-hide-sub").on("click", () => {
      subHidden = true;
      render();
    });
    $root.find("#fwp-db-show-sub").on("click", () => {
      subHidden = false;
      render();
    });
    $root.find(".fwp-left-tab").on("click", function () {
      state.group_by = $(this).attr("data-grp");
      render();
    });
    $root.find(".fwp-db-open").on("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      frappe.set_route("Form", $(this).attr("data-dt"), $(this).attr("data-nm"));
    });
    $root.find(".fwp-clickable-row, .fwp-tf-row.is-drill").on("click", function (e) {
      if ($(e.target).closest("button, a").length) return;
      frappe.set_route("Form", $(this).attr("data-dt"), $(this).attr("data-nm"));
    });
    $root.find("[data-dbmode]").on("click", function () {
      viewMode = $(this).attr("data-dbmode");
      render();
    });
    $root.find("#fwp-db-from, #fwp-db-to, #fwp-db-sort, #fwp-db-module, #fwp-db-status").on("change", loadData);
    $root.find("#fwp-db-search").on("input", () => {
      clearTimeout(window._fwpDbSearchTimer);
      window._fwpDbSearchTimer = setTimeout(loadData, 300);
    });
    $root.find("#fwp-db-search").on("keydown", (e) => {
      if (e.key === "Enter") loadData();
    });
    $root.find("#fwp-db-export").on("click", () => {
      window.fwp_ui.downloadCsv(
        `day-book-${state.from_date}-to-${state.to_date}.csv`,
        ["Date", "Module", "Type", "Document No", "Party", "Amount", "Status"],
        lastRows.map((r) => [r.date, r.module, r.voucher_type, r.name, r.party, r.amount, r.status])
      );
    });

    if (keepFocus) {
      const inp = $root.find("#fwp-db-search")[0];
      if (inp) {
        inp.focus();
        try {
          if (selStart != null && selEnd != null) inp.setSelectionRange(selStart, selEnd);
        } catch (e) {}
      }
    }
  }

  let _dbReqSeq = 0;
  async function loadData() {
    const seq = ++_dbReqSeq;
    if ($root.find("#fwp-db-sort").length) {
      const [sb, sd] = ($root.find("#fwp-db-sort").val() || "date:desc").split(":");
      state.from_date = $root.find("#fwp-db-from").val();
      state.to_date = $root.find("#fwp-db-to").val();
      state.module = $root.find("#fwp-db-module").val();
      state.status = $root.find("#fwp-db-status").val();
      state.search = $root.find("#fwp-db-search").val();
      state.sort_by = sb;
      state.sort_dir = sd;
    }
    const r = await frappe.call({
      method: "fwp_simple_ui.api.get_day_book",
      args: {
        from_date: state.from_date,
        to_date: state.to_date,
        modules: state.module,
        statuses: state.status,
        search: state.search,
        sort_by: state.sort_by,
        sort_dir: state.sort_dir,
        limit: 400,
      },
    });
    if (seq !== _dbReqSeq) return; // Ignore stale response while typing!
    const d = r.message || {};
    lastRows = d.rows || [];
    if (Array.isArray(d.modules)) modules = d.modules;
    if (Array.isArray(d.statuses)) statuses = d.statuses;
    currency = d.currency || "INR";
    render();
  }

  page.set_primary_action("Refresh", loadData);
  loadData();
};
