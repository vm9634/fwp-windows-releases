frappe.pages["fwp-all-masters"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: "All Masters",
    single_column: false,
  });

  const $root = $('<div class="fwp-split-shell"></div>').appendTo(page.body);
  let activeTab = "all";
  let modFilter = "";
  let groupBy = "none";
  let sortBy = "default";
  let viewMode = "list"; // Default: clean List Detail view
  let search = "";
  let subHidden = false;
  let lastData = { tabs: [], modules: [], items: [] };

  function render() {
    const prevActive = document.activeElement;
    const keepFocus = prevActive && prevActive.id === "fwp-m-search";
    const selStart = keepFocus ? prevActive.selectionStart : null;
    const selEnd = keepFocus ? prevActive.selectionEnd : null;
    if (keepFocus) search = prevActive.value;

    const esc = window.fwp_ui.esc;
    const tabs = lastData.tabs || [];
    const modules = lastData.modules || [];
    let items = (lastData.items || []).slice();

    if (activeTab !== "all") items = items.filter((i) => i.tab === activeTab);
    if (modFilter) items = items.filter((i) => i.module === modFilter);

    const rank = { basic: 1, regular: 2, advance: 3 };
    if (sortBy === "count") items.sort((a, b) => (b.record_count || 0) - (a.record_count || 0) || a.label.localeCompare(b.label));
    else if (sortBy === "module") items.sort((a, b) => (a.module || "").localeCompare(b.module || "") || a.label.localeCompare(b.label));
    else if (sortBy === "level") items.sort((a, b) => (rank[a.level] || 1) - (rank[b.level] || 1) || a.label.localeCompare(b.label));
    else if (sortBy === "label") items.sort((a, b) => a.label.localeCompare(b.label));
    else items.sort((a, b) => (a.priority || 999) - (b.priority || 999) || (rank[a.level] || 3) - (rank[b.level] || 3) || a.label.localeCompare(b.label));

    $root.toggleClass("fwp-sub-hidden", subHidden);
    const totalCount = (lastData.items || []).length;

    const cardHtml = (m) => `
      <div class="fwp-card fwp-clickable-row" data-dt="${esc(m.doctype)}">
        <div style="display:flex;justify-content:space-between;gap:10px;align-items:flex-start;">
          <div>
            <a href="${esc(m.route)}" style="font-size:15px;font-weight:700;color:#0c4a6e;text-decoration:none;">${esc(m.label)}</a>
            <div style="font-size:12px;color:#4b7496;margin-top:4px;">${m.record_count} records &bull; ${esc(m.module)}</div>
          </div>
          <span class="fwp-badge fwp-badge-${esc(m.level)}">${esc(m.level)}</span>
        </div>
        <div style="display:flex;gap:8px;">
          <a class="btn btn-sm btn-default" style="flex:1;" href="${esc(m.route)}">Open List</a>
          <a class="btn btn-sm btn-primary" style="flex:1;" href="${esc(m.new_route)}">+ New</a>
        </div>
      </div>`;

    let bodyHtml = "";
    if (!items.length) {
      bodyHtml = `<div class="fwp-section-card" style="color:#4b7496;">No masters found.</div>`;
    } else if (viewMode === "list" && groupBy === "none") {
      bodyHtml = `<div class="fwp-table-wrap"><table class="fwp-table"><thead><tr>
        <th>Master Name</th><th>Module</th><th>Category</th><th>Level</th><th style="text-align:right;">Records</th><th style="text-align:right;">Actions</th>
      </tr></thead><tbody>
        ${items
          .map(
            (m) => `<tr class="fwp-clickable-row" data-dt="${esc(m.doctype)}">
              <td style="font-weight:700;color:#0c4a6e;">${esc(m.label)}</td>
              <td>${esc(m.module)}</td>
              <td>${esc(m.tab_label)}</td>
              <td><span class="fwp-badge fwp-badge-${esc(m.level)}">${esc(m.level)}</span></td>
              <td style="text-align:right;">${m.record_count}</td>
              <td style="text-align:right;white-space:nowrap;">
                <a class="btn btn-xs btn-default fwp-mst-open" data-dt="${esc(m.doctype)}" href="${esc(m.route)}">Open List</a>
                <a class="btn btn-xs btn-primary" href="${esc(m.new_route)}" style="margin-left:5px;">+ New</a>
              </td>
            </tr>`
          )
          .join("")}
      </tbody></table></div>`;
    } else if (groupBy === "none") {
      bodyHtml = `<div class="fwp-card-grid">${items.map(cardHtml).join("")}</div>`;
    } else {
      const groups = {};
      items.forEach((m) => {
        const key = groupBy === "tab" ? m.tab_label : groupBy === "level" ? m.level : m.module;
        if (!groups[key]) groups[key] = [];
        groups[key].push(m);
      });
      bodyHtml = Object.keys(groups)
        .sort()
        .map(
          (g) => `
          <div class="fwp-section-card">
            <div class="fwp-section-title"><span>${esc(g)}</span><span class="fwp-badge">${groups[g].length}</span></div>
            <div class="fwp-card-grid">${groups[g].map(cardHtml).join("")}</div>
          </div>`
        )
        .join("");
    }

    $root.html(`
      <aside class="fwp-left-tabs">
        <div class="fwp-left-tab-hdr">
          <span>Categories</span>
          <button type="button" class="fwp-rail-hide-btn" id="fwp-m-hide-sub" title="Hide Tabs" style="width:22px;height:22px;font-size:12px;">&#8249;</button>
        </div>
        <button type="button" class="fwp-left-tab ${activeTab === "all" ? "active" : ""}" data-tab="all"><span>All</span><span class="fwp-badge">${totalCount}</span></button>
        ${tabs
          .map(
            (t) =>
              `<button type="button" class="fwp-left-tab ${t.id === activeTab ? "active" : ""}" data-tab="${esc(t.id)}"><span>${esc(t.label)}</span><span class="fwp-badge">${t.count}</span></button>`
          )
          .join("")}
      </aside>
      <div class="fwp-split-main">
        <div class="fwp-toolbar">
          ${subHidden ? `<button type="button" class="fwp-show-sub-btn" id="fwp-m-show-sub">&#9776; Tabs</button>` : ""}
          <select id="fwp-m-mod">
            <option value="">All Modules</option>
            ${modules.map((m) => `<option value="${esc(m)}" ${m === modFilter ? "selected" : ""}>${esc(m)}</option>`).join("")}
          </select>
          <select id="fwp-m-group">
            <option value="module" ${groupBy === "module" ? "selected" : ""}>Group: Module</option>
            <option value="tab" ${groupBy === "tab" ? "selected" : ""}>Group: Category</option>
            <option value="level" ${groupBy === "level" ? "selected" : ""}>Group: Level</option>
            <option value="none" ${groupBy === "none" ? "selected" : ""}>No Grouping</option>
          </select>
          <select id="fwp-m-sort">
            <option value="default" ${sortBy === "default" ? "selected" : ""}>Sort: Essential &amp; Basic First</option>
            <option value="label" ${sortBy === "label" ? "selected" : ""}>Sort: Name (A-Z)</option>
            <option value="module" ${sortBy === "module" ? "selected" : ""}>Sort: Module</option>
            <option value="count" ${sortBy === "count" ? "selected" : ""}>Sort: Records</option>
            <option value="level" ${sortBy === "level" ? "selected" : ""}>Sort: Level</option>
          </select>
          <input type="text" id="fwp-m-search" value="${esc(search)}" placeholder="Search masters..." style="min-width:160px;flex:1;" />
          <button type="button" class="btn btn-xs ${viewMode === "list" ? "btn-primary" : "btn-default"}" id="fwp-m-v-list">List Detail</button>
          <button type="button" class="btn btn-xs ${viewMode === "cards" ? "btn-primary" : "btn-default"}" id="fwp-m-v-cards">Cards</button>
          <button class="btn btn-default btn-sm" id="fwp-m-coa-btn">COA Preset</button>
        </div>
        ${bodyHtml}
      </div>
    `);

    $root.find("#fwp-m-hide-sub").on("click", () => {
      subHidden = true;
      render();
    });
    $root.find("#fwp-m-show-sub").on("click", () => {
      subHidden = false;
      render();
    });
    $root.find("#fwp-m-v-list").on("click", () => {
      viewMode = "list";
      render();
    });
    $root.find("#fwp-m-v-cards").on("click", () => {
      viewMode = "cards";
      render();
    });
    $root.find(".fwp-mst-open").on("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      frappe.set_route("List", $(this).attr("data-dt"));
    });
    $root.find(".fwp-clickable-row").on("click", function (e) {
      if ($(e.target).closest("button, a").length) return;
      frappe.set_route("List", $(this).attr("data-dt"));
    });
    $root.find(".fwp-left-tab").on("click", function () {
      activeTab = $(this).attr("data-tab");
      render();
    });
    $root.find("#fwp-m-mod").on("change", function () {
      modFilter = $(this).val();
      render();
    });
    $root.find("#fwp-m-group").on("change", function () {
      groupBy = $(this).val();
      render();
    });
    $root.find("#fwp-m-sort").on("change", function () {
      sortBy = $(this).val();
      render();
    });
    $root.find("#fwp-m-search").on(
      "input",
      frappe.utils.debounce(function () {
        search = $(this).val();
        loadMasters();
      }, 220)
    );
    $root.find("#fwp-m-coa-btn").on("click", () => {
      const dlg = new frappe.ui.Dialog({
        title: "Indian COA Preset",
        fields: [
          { fieldname: "company", label: "Company", fieldtype: "Link", options: "Company", reqd: 1, default: frappe.defaults.get_user_default("Company") },
          { fieldname: "preset", label: "Preset", fieldtype: "Select", options: "trading\nservice\nmanufacturing\nexim", default: "trading", reqd: 1 },
        ],
        primary_action_label: "Apply",
        async primary_action(vals) {
          const res = await frappe.call({ method: "fwp_simple_ui.api.apply_india_starter_preset", args: vals });
          dlg.hide();
          frappe.msgprint(`Added ${((res.message || {}).created || []).length} ledgers.`);
          loadMasters();
        },
      });
      dlg.show();
    });

    if (keepFocus) {
      const inp = $root.find("#fwp-m-search")[0];
      if (inp) {
        inp.focus();
        try {
          if (selStart != null && selEnd != null) inp.setSelectionRange(selStart, selEnd);
        } catch (e) {}
      }
    }
  }

  let _mstReqSeq = 0;
  async function loadMasters() {
    const seq = ++_mstReqSeq;
    const reqSearch = search;
    const r = await frappe.call({
      method: "fwp_simple_ui.api.get_all_masters_catalog",
      args: { level: "advance", search: reqSearch },
    });
    if (seq !== _mstReqSeq) return; // Ignore stale response while typing!
    lastData = r.message || { tabs: [], modules: [], items: [] };
    render();
  }

  page.set_primary_action("Refresh", loadMasters);
  loadMasters();
};
