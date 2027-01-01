frappe.pages["fwp-module"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: "Workspace",
    single_column: false,
  });

  const $root = $('<div class="fwp-split-shell"></div>').appendTo(page.body);
  let activeTabId = "";
  let subHidden = false;
  let viewMode = "list"; // Default: clean List Detail view
  let searchQuery = "";

  const _modCache = {};
  function getModId() {
    if (window.fwp_ui && window.fwp_ui._pendingModule) {
      const pm = window.fwp_ui._pendingModule;
      window.fwp_ui._pendingModule = null;
      return pm;
    }
    const params = new URLSearchParams(window.location.search);
    return params.get("module") || "sales";
  }

  let _modReqSeq = 0;
  async function render() {
    const seq = ++_modReqSeq;
    const prevActive = document.activeElement;
    const keepFocus = prevActive && prevActive.id === "fwp-mod-search";
    const selStart = keepFocus ? prevActive.selectionStart : null;
    const selEnd = keepFocus ? prevActive.selectionEnd : null;
    if (keepFocus) searchQuery = prevActive.value;

    const prefs = await window.fwp_ui.ensurePrefs();
    const modId = getModId();
    const mods = (prefs && prefs.modules) || [];
    const mod = mods.find((m) => m.id === modId) || mods.find((m) => m.id === "sales");
    if (!mod) {
      $root.html(`<div class="fwp-section-card" style="grid-column:1/-1;">Unable to load module. Click Refresh.</div>`);
      return;
    }

    page.set_title(mod.label);
    const tabs = mod.sub_tabs || [];
    if (!tabs.some((t) => t.id === activeTabId)) activeTabId = tabs[0] ? tabs[0].id : "";
    const curTab = tabs.find((t) => t.id === activeTabId);
    const esc = window.fwp_ui.esc;
    const isMastersTab = Boolean(curTab && (curTab.kind === "masters" || curTab.id === "masters"));
    const isReportsTab = Boolean(curTab && (curTab.kind === "reports" || curTab.id === "reports"));
    const q = (searchQuery || "").trim().toLowerCase();

    const cacheKey = `${mod.id}::${isMastersTab ? "m" : isReportsTab ? "r" : "c"}`;
    let counts = {};
    let modMasters = [];
    let modReports = [];
    try {
      if (_modCache[cacheKey]) {
        counts = _modCache[cacheKey].counts || {};
        modMasters = _modCache[cacheKey].modMasters || [];
        modReports = _modCache[cacheKey].modReports || [];
      } else if (isMastersTab) {
        const mr = await frappe.call({ method: "fwp_simple_ui.api.get_module_masters", args: { module_id: mod.id } });
        modMasters = mr.message || [];
        _modCache[cacheKey] = { modMasters };
      } else if (isReportsTab) {
        const rr = await frappe.call({ method: "fwp_simple_ui.api.get_module_reports", args: { module_id: mod.id } });
        modReports = rr.message || [];
        _modCache[cacheKey] = { modReports };
      } else {
        const cr = await frappe.call({ method: "fwp_simple_ui.api.get_module_counts", args: { module_id: mod.id } });
        counts = cr.message || {};
        _modCache[cacheKey] = { counts };
      }
    } catch (e) {}
    if (seq !== _modReqSeq) return; // Ignore stale response while typing!

    // Re-capture latest typed value after async fetch so zero characters are dropped!
    const liveInp = $root.find("#fwp-mod-search")[0];
    const nowFocused = liveInp && document.activeElement === liveInp;
    const finalKeepFocus = keepFocus || nowFocused;
    const finalStart = nowFocused ? liveInp.selectionStart : selStart;
    const finalEnd = nowFocused ? liveInp.selectionEnd : selEnd;
    if (nowFocused) searchQuery = liveInp.value;

    $root.toggleClass("fwp-sub-hidden", subHidden);

    let items = [];
    const matchFn = (txt) => (window.fwp_ui.searchMatch ? window.fwp_ui.searchMatch(q, txt) : (!q || String(txt).toLowerCase().includes(q)));
    if (isMastersTab) {
      items = modMasters
        .filter((m) => matchFn(`${m.label || ""} ${m.doctype || ""}`))
        .map((m) => ({
          label: m.label,
          doctype: m.doctype,
          level: m.level,
          single: m.single,
          count: m.count,
          kindLabel: m.single ? "Master Settings" : "Master",
        }));
    } else if (isReportsTab) {
      items = modReports
        .filter((r) => matchFn(`${r.name || ""} ${r.sub_menu || ""}`))
        .map((r) => ({
          label: r.name,
          report: r.name,
          level: r.level,
          subMenu: r.sub_menu,
          kindLabel: r.sub_menu || "Report",
        }));
    } else {
      const levelRank = { basic: 0, regular: 1, advance: 2 };
      items = ((curTab && curTab.links) || [])
        .filter((l) => matchFn(`${l.label || ""} ${l.doctype || ""} ${l.report || ""}`))
        .map((l) => {
          const isSingle = Boolean(l.single) || (l.doctype && counts[l.doctype] === -1);
          const cnt = l.doctype && !isSingle && counts[l.doctype] != null ? counts[l.doctype] : null;
          return {
            ...l,
            single: isSingle,
            count: cnt,
            kindLabel: l.report ? "Report" : isSingle ? "Tool / Settings" : "Transaction",
          };
        });
      // Preserve explicit step-by-step workflow order inside Sales/Purchase numbered tabs;
      // sort all other tabs consistently: Basic -> Regular -> Advance!
      const isNumberedWorkflow = curTab && /^\d+\./.test(curTab.label || "");
      if (!isNumberedWorkflow) {
        items.sort((a, b) => (levelRank[a.level] ?? 9) - (levelRank[b.level] ?? 9));
      }
    }

    const mainHtml = !items.length
      ? `<div class="fwp-section-card" style="color:#4b7496;">${q ? "No matching items found." : "No items available here."}</div>`
      : viewMode === "list"
      ? `<div class="fwp-table-wrap"><table class="fwp-table"><thead><tr>
          <th>Name</th><th>${isReportsTab ? "Category" : "Type"}</th><th>${isReportsTab ? "Level" : "Records / Status"}</th><th style="text-align:right;">Actions</th>
        </tr></thead><tbody>
          ${items
            .map((l, idx) => {
              const isSingle = Boolean(l.single);
              const openLabel = l.report ? "Open Report" : isSingle ? "Open Tool" : "Open List";
              const infoCol = isReportsTab
                ? `<span class="fwp-badge fwp-badge-${esc(l.level || "regular")}">${esc(l.level || "regular")}</span>`
                : l.count !== null && l.count !== undefined && l.count >= 0
                ? `${l.count} records`
                : isSingle
                ? "Single Screen"
                : "—";
              return `<tr class="fwp-clickable-row" data-idx="${idx}">
                <td style="font-weight:700;color:#0c4a6e;">${esc(l.label)}${l.shortcut ? ` <span class="fwp-badge">${esc(l.shortcut)}</span>` : ""}</td>
                <td><span class="fwp-badge fwp-badge-${esc(l.level || "basic")}">${esc(l.kindLabel)}</span></td>
                <td>${infoCol}</td>
                <td style="text-align:right;white-space:nowrap;">
                  <button type="button" class="btn btn-xs btn-default fwp-open-btn" data-idx="${idx}">${openLabel}</button>
                  ${l.doctype && !l.route && !l.report && !isSingle ? `<button type="button" class="btn btn-xs btn-primary fwp-new-btn" data-idx="${idx}" style="margin-left:6px;">+ New</button>` : ""}
                </td>
              </tr>`;
            })
            .join("")}
        </tbody></table></div>`
      : `<div class="fwp-card-grid">
          ${items
            .map((l, idx) => {
              const isSingle = Boolean(l.single);
              const openLabel = l.report ? "Open Report" : isSingle ? "Open Tool" : "Open List";
              const subText = isReportsTab
                ? esc(l.subMenu || "Report")
                : l.count !== null && l.count !== undefined && l.count >= 0
                ? `${l.count} records`
                : isSingle
                ? "Settings / Tool"
                : "";
              return `
                <div class="fwp-card fwp-clickable-row" data-idx="${idx}">
                  <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;">
                    <div>
                      <div style="font-size:15px;font-weight:700;color:#0c4a6e;">${esc(l.label)}</div>
                      ${subText ? `<div style="font-size:12px;color:#4b7496;margin-top:4px;">${subText}</div>` : ""}
                    </div>
                    ${l.shortcut ? `<span class="fwp-badge">${esc(l.shortcut)}</span>` : ""}
                  </div>
                  <div style="display:flex;gap:8px;">
                    <button type="button" class="btn btn-sm btn-default fwp-open-btn" data-idx="${idx}" style="flex:1;">${openLabel}</button>
                    ${l.doctype && !l.route && !l.report && !isSingle ? `<button type="button" class="btn btn-sm btn-primary fwp-new-btn" data-idx="${idx}" style="flex:1;">+ New</button>` : ""}
                  </div>
                </div>`;
            })
            .join("")}
        </div>`;

    $root.html(`
      <aside class="fwp-left-tabs">
        <div class="fwp-left-tab-hdr">
          <span>${esc(mod.label)}</span>
          <button type="button" class="fwp-rail-hide-btn" id="fwp-mod-hide-sub" title="Hide Tabs" style="width:22px;height:22px;font-size:12px;">&#8249;</button>
        </div>
        ${tabs
          .map(
            (t) =>
              `<button type="button" class="fwp-left-tab ${t.id === activeTabId ? "active" : ""}" data-tid="${esc(t.id)}"><span>${esc(t.label)}</span></button>`
          )
          .join("")}
      </aside>
      <div class="fwp-split-main">
        <div class="fwp-toolbar" style="justify-content:space-between;flex-wrap:wrap;gap:8px;">
          <div style="display:flex;align-items:center;gap:8px;">
            ${subHidden ? `<button type="button" class="fwp-show-sub-btn" id="fwp-mod-show-sub">&#9776; Tabs</button>` : ""}
            <span style="font-size:13px;font-weight:700;color:#0c4a6e;">${esc(curTab ? curTab.label : mod.label)}</span>
            <span class="fwp-badge">${items.length}</span>
          </div>
          <div style="display:flex;align-items:center;gap:6px;">
            <input type="text" class="form-control input-xs" id="fwp-mod-search" placeholder="Filter ${esc(curTab ? curTab.label : "items")}..." value="${esc(searchQuery)}" style="width:180px;" />
            <button type="button" class="btn btn-xs ${viewMode === "list" ? "btn-primary" : "btn-default"}" id="fwp-mod-v-list">List Detail</button>
            <button type="button" class="btn btn-xs ${viewMode === "cards" ? "btn-primary" : "btn-default"}" id="fwp-mod-v-cards">Cards</button>
          </div>
        </div>
        ${mainHtml}
      </div>
    `);

    $root.find("#fwp-mod-hide-sub").on("click", () => {
      subHidden = true;
      render();
    });
    $root.find("#fwp-mod-show-sub").on("click", () => {
      subHidden = false;
      render();
    });
    $root.find("#fwp-mod-v-list").on("click", () => {
      viewMode = "list";
      render();
    });
    $root.find("#fwp-mod-v-cards").on("click", () => {
      viewMode = "cards";
      render();
    });
    $root.find("#fwp-mod-search").on(
      "input",
      frappe.utils.debounce(function () {
        searchQuery = $(this).val() || "";
        render();
      }, 220)
    );
    $root.find("#fwp-mod-search").on("keydown", (e) => {
      if (e.key === "Enter") {
        searchQuery = e.currentTarget.value || "";
        render();
      }
    });
    if (finalKeepFocus) {
      const inp = $root.find("#fwp-mod-search")[0];
      if (inp) {
        inp.focus();
        try {
          if (finalStart != null && finalEnd != null) inp.setSelectionRange(finalStart, finalEnd);
        } catch (e) {}
      }
    }
    $root.find(".fwp-left-tab").on("click", function () {
      activeTabId = $(this).attr("data-tid");
      searchQuery = "";
      render();
    });
    const openModItem = (idx) => {
      const l = items[Number(idx)];
      if (!l) return;
      if (l.report) frappe.set_route("query-report", l.report);
      else if (l.single) frappe.set_route("Form", l.doctype, l.doctype);
      else if (l.route) window.location.href = l.route;
      else if (l.doctype) frappe.set_route("List", l.doctype);
    };
    $root.find(".fwp-open-btn").on("click", function (e) {
      e.stopPropagation();
      openModItem($(this).attr("data-idx"));
    });
    $root.find(".fwp-clickable-row").on("click", function (e) {
      if ($(e.target).closest("button, a").length) return;
      openModItem($(this).attr("data-idx"));
    });
    $root.find(".fwp-new-btn").on("click", function (e) {
      e.stopPropagation();
      const l = items[Number($(this).attr("data-idx"))];
      if (!l) return;
      if (l.defaults) frappe.new_doc(l.doctype, l.defaults);
      else if (l.filter) frappe.new_doc(l.doctype, l.filter);
      else frappe.new_doc(l.doctype);
    });
  }

  page.set_primary_action("Refresh", () => {
    Object.keys(_modCache).forEach((k) => delete _modCache[k]);
    render();
  });
  $(wrapper).on("show", () => {
    activeTabId = "";
    searchQuery = "";
    render();
  });
  document.addEventListener("fwp-route-change", () => {
    if (window.location.pathname === "/app/fwp-module") {
      activeTabId = "";
      searchQuery = "";
      render();
    }
  });
  document.addEventListener("fwp-prefs-loaded", () => {
    if (window.location.pathname === "/app/fwp-module") render();
  });
  render();
};
