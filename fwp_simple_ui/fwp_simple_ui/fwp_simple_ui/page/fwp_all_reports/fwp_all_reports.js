frappe.pages["fwp-all-reports"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: "All Reports",
    single_column: false,
  });

  const $root = $('<div class="fwp-split-shell"></div>').appendTo(page.body);
  const urlParams = new URLSearchParams(window.location.search);
  let activeCategory = urlParams.get("category") || "All";
  let activeSubMenu = "All";
  let groupBy = "none";
  let sortBy = "default";
  let search = "";
  let subHidden = false;
  let lastCats = [];
  let lastItems = [];
  let favViews = [];

  function render() {
    const prevActive = document.activeElement;
    const keepFocus = prevActive && prevActive.id === "fwp-r-search";
    const selStart = keepFocus ? prevActive.selectionStart : null;
    const selEnd = keepFocus ? prevActive.selectionEnd : null;
    if (keepFocus) search = prevActive.value;

    const esc = window.fwp_ui.esc;
    const rank = { basic: 1, regular: 2, advance: 3 };
    const subMenus = Array.from(new Set(lastItems.map((x) => x.sub_menu))).sort();
    if (activeSubMenu !== "All" && !subMenus.includes(activeSubMenu)) activeSubMenu = "All";

    let rows = activeSubMenu === "All" ? lastItems.slice() : lastItems.filter((x) => x.sub_menu === activeSubMenu);
    if (sortBy === "sub_menu") rows.sort((a, b) => a.sub_menu.localeCompare(b.sub_menu) || a.name.localeCompare(b.name));
    else if (sortBy === "level") rows.sort((a, b) => (rank[a.level] || 1) - (rank[b.level] || 1) || a.name.localeCompare(b.name));
    else if (sortBy === "name") rows.sort((a, b) => a.name.localeCompare(b.name));
    else rows.sort((a, b) => (a.priority || 999) - (b.priority || 999) || (rank[a.level] || 3) - (rank[b.level] || 3) || a.name.localeCompare(b.name));

    let bodyHtml = "";
    if (activeCategory === "__favs__") {
      const qFav = (search || "").trim().toLowerCase();
      const filteredFavs = qFav ? favViews.filter((f) => (f.report_name || "").toLowerCase().includes(qFav) || (f.view_name || "").toLowerCase().includes(qFav)) : favViews;
      bodyHtml = filteredFavs.length
        ? `<div class="fwp-card-grid">${filteredFavs
            .map(
              (f) => `
            <a href="/app/query-report/${encodeURIComponent(f.report_name)}" class="fwp-card" style="text-decoration:none;color:inherit;gap:6px;">
              <div style="font-size:14px;font-weight:700;color:#0c4a6e;">&#9733; ${esc(f.report_name)}</div>
              <div style="font-size:12px;color:#4b7496;">Default View: ${esc(f.view_name)}</div>
            </a>`
            )
            .join("")}</div>`
        : `<div class="fwp-section-card" style="color:#4b7496;">No favorite saved views yet. Open any report and click <strong>+ Save Current View</strong>.</div>`;
    } else if (!rows.length) {
      bodyHtml = `<div class="fwp-section-card" style="color:#4b7496;">No reports found.</div>`;
    } else if (groupBy === "none") {
      bodyHtml = `
        <div class="fwp-table-wrap"><table class="fwp-table"><thead><tr>
          <th>Report</th><th>Category</th><th>Sub-Menu</th><th>Level</th><th></th>
        </tr></thead><tbody>
          ${rows
            .map(
              (x) => `<tr class="fwp-clickable-row" data-rep="${esc(x.name)}">
                <td style="font-weight:600;color:#0c4a6e;">${esc(x.name)}</td>
                <td>${esc(x.category)}</td>
                <td>${esc(x.sub_menu)}</td>
                <td><span class="fwp-badge fwp-badge-${esc(x.level)}">${esc(x.level)}</span></td>
                <td style="text-align:right;"><a class="btn btn-xs btn-primary fwp-rep-open" data-rep="${esc(x.name)}" href="/app/query-report/${encodeURIComponent(x.name)}">Open</a></td>
              </tr>`
            )
            .join("")}
        </tbody></table></div>`;
    } else {
      const groups = {};
      rows.forEach((x) => {
        const k = x[groupBy] || "Other";
        if (!groups[k]) groups[k] = [];
        groups[k].push(x);
      });
      bodyHtml = Object.keys(groups)
        .sort()
        .map(
          (g) => `
          <div class="fwp-section-card">
            <div class="fwp-section-title"><span>${esc(g)}</span><span class="fwp-badge">${groups[g].length}</span></div>
            <div class="fwp-card-grid">
              ${groups[g]
                .map(
                  (x) => `
                <a href="/app/query-report/${encodeURIComponent(x.name)}" class="fwp-card fwp-rep-open" data-rep="${esc(x.name)}" style="text-decoration:none;color:inherit;gap:8px;padding:13px 15px;">
                  <div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start;">
                    <span style="font-size:13px;font-weight:600;color:#0c4a6e;">${esc(x.name)}</span>
                    <span class="fwp-badge fwp-badge-${esc(x.level)}">${esc(x.level)}</span>
                  </div>
                  <div style="font-size:11px;color:#4b7496;">${esc(x.category)}</div>
                </a>`
                )
                .join("")}
            </div>
          </div>`
        )
        .join("");
    }

    $root.toggleClass("fwp-sub-hidden", subHidden);
    $root.html(`
      <aside class="fwp-left-tabs">
        <div class="fwp-left-tab-hdr">
          <span>Categories</span>
          <button type="button" class="fwp-rail-hide-btn" id="fwp-r-hide-sub" title="Hide Tabs" style="width:22px;height:22px;font-size:12px;">&#8249;</button>
        </div>
        <button type="button" class="fwp-left-tab ${activeCategory === "All" ? "active" : ""}" data-cat="All"><span>All</span></button>
        <button type="button" class="fwp-left-tab ${activeCategory === "__favs__" ? "active" : ""}" data-cat="__favs__"><span>&#9733; Favorites</span><span class="fwp-badge">${favViews.length}</span></button>
        ${lastCats
          .map(
            (c) =>
              `<button type="button" class="fwp-left-tab ${activeCategory === c.id ? "active" : ""}" data-cat="${esc(c.id)}"><span>${esc(c.label)}</span><span class="fwp-badge">${c.count}</span></button>`
          )
          .join("")}
      </aside>
      <div class="fwp-split-main">
        <div class="fwp-toolbar">
          ${subHidden ? `<button type="button" class="fwp-show-sub-btn" id="fwp-r-show-sub">&#9776; Tabs</button>` : ""}
          <select id="fwp-r-sub">
            <option value="All">All Sub-Menus</option>
            ${subMenus.map((s) => `<option value="${esc(s)}" ${s === activeSubMenu ? "selected" : ""}>${esc(s)}</option>`).join("")}
          </select>
          <select id="fwp-r-group">
            <option value="sub_menu" ${groupBy === "sub_menu" ? "selected" : ""}>Group: Sub-Menu</option>
            <option value="category" ${groupBy === "category" ? "selected" : ""}>Group: Category</option>
            <option value="module" ${groupBy === "module" ? "selected" : ""}>Group: Module</option>
            <option value="level" ${groupBy === "level" ? "selected" : ""}>Group: Level</option>
            <option value="none" ${groupBy === "none" ? "selected" : ""}>Flat Table</option>
          </select>
          <select id="fwp-r-sort">
            <option value="default" ${sortBy === "default" ? "selected" : ""}>Sort: Essential &amp; Basic First</option>
            <option value="name" ${sortBy === "name" ? "selected" : ""}>Sort: Name (A-Z)</option>
            <option value="sub_menu" ${sortBy === "sub_menu" ? "selected" : ""}>Sort: Sub-Menu</option>
            <option value="level" ${sortBy === "level" ? "selected" : ""}>Sort: Level</option>
          </select>
          <input type="text" id="fwp-r-search" value="${esc(search)}" placeholder="Search reports..." style="min-width:170px;flex:1;" />
          <button class="btn btn-default btn-sm" id="fwp-r-export">Export CSV</button>
        </div>
        ${bodyHtml}
      </div>
    `);

    $root.find("#fwp-r-hide-sub").on("click", () => {
      subHidden = true;
      render();
    });
    $root.find("#fwp-r-show-sub").on("click", () => {
      subHidden = false;
      render();
    });
    $root.find(".fwp-left-tab").on("click", function () {
      activeCategory = $(this).attr("data-cat");
      activeSubMenu = "All";
      loadReports();
    });
    $root.find(".fwp-rep-open").on("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      frappe.set_route("query-report", $(this).attr("data-rep"));
    });
    $root.find(".fwp-clickable-row").on("click", function (e) {
      if ($(e.target).closest("button, a").length) return;
      frappe.set_route("query-report", $(this).attr("data-rep"));
    });
    $root.find("#fwp-r-sub").on("change", function () {
      activeSubMenu = $(this).val();
      render();
    });
    $root.find("#fwp-r-group").on("change", function () {
      groupBy = $(this).val();
      render();
    });
    $root.find("#fwp-r-sort").on("change", function () {
      sortBy = $(this).val();
      render();
    });
    $root.find("#fwp-r-search").on(
      "input",
      frappe.utils.debounce(function () {
        search = $(this).val();
        loadReports();
      }, 220)
    );
    $root.find("#fwp-r-export").on("click", () => {
      window.fwp_ui.downloadCsv(
        "all-reports-catalog.csv",
        ["Report", "Category", "Sub-Menu", "Module", "Level"],
        rows.map((x) => [x.name, x.category, x.sub_menu, x.module, x.level])
      );
    });

    if (keepFocus) {
      const inp = $root.find("#fwp-r-search")[0];
      if (inp) {
        inp.focus();
        try {
          if (selStart != null && selEnd != null) inp.setSelectionRange(selStart, selEnd);
        } catch (e) {}
      }
    }
  }

  let _repReqSeq = 0;
  async function loadReports() {
    const seq = ++_repReqSeq;
    const reqSearch = search;
    const [r, fr] = await Promise.all([
      frappe.call({
        method: "fwp_simple_ui.api.get_reports_catalog",
        args: { category: activeCategory === "__favs__" ? "All" : activeCategory, level: "advance", search: reqSearch },
      }),
      frappe.call({ method: "fwp_simple_ui.api.get_all_favorite_reports" }),
    ]);
    if (seq !== _repReqSeq) return; // Ignore stale response while user keeps typing!
    const d = r.message || {};
    lastItems = d.items || [];
    lastCats = d.categories || [];
    favViews = (fr && fr.message) || [];
    render();
  }

  page.set_primary_action("Refresh", loadReports);
  $(wrapper).on("show", () => {
    const p = new URLSearchParams(window.location.search).get("category");
    if (p) {
      activeCategory = p;
      activeSubMenu = "All";
    }
    loadReports();
  });
  loadReports();
};
