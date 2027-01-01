/* FWP Simple UI — Sky Blue Bordered Left-Rail + Official Frappe Logo + ⋮ Feature Guide (v0.6.7)
 * Default OFF per User. Unticking cleanly restores 100% pure original ERPNext view.
 */
(function () {
  "use strict";

  const FRAPPE_LOGO = "/assets/frappe/images/frappe-framework-logo.svg";

  window.fwp_ui = window.fwp_ui || {
    prefs: { simple_mode: false, menu_level: "advance", sidebar_groups: [], modules: [], progressive_forms: {} },
    loaded: false,
    sidebarHidden: false,
    compactForms: true,
    railScrollTop: 0,
    // Only Basic stays open by default; Regular, Advance, Setup & Extra start collapsed
    collapsedGroups: { basic: false, regular: true, advance: true, setup: true, extra: true },
  };

  function isVisibleAtLevel() {
    return true;
  }

  function esc(val) {
    return frappe.utils.escape_html(String(val == null ? "" : val));
  }

  function fmtCurrency(num, currency) {
    try {
      return format_currency(Number(num || 0), currency || "INR");
    } catch (e) {
      return (currency || "INR") + " " + Number(num || 0).toFixed(2);
    }
  }

  function downloadCsv(filename, headers, rows) {
    const clean = (v) => `"${String(v == null ? "" : v).replace(/"/g, '""')}"`;
    const lines = [headers.map(clean).join(",")];
    rows.forEach((r) => lines.push(r.map(clean).join(",")));
    const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async function ensurePrefs() {
    if (window.fwp_ui.loaded && (window.fwp_ui.prefs.modules || []).length) {
      return window.fwp_ui.prefs;
    }
    try {
      const r = await frappe.call({ method: "fwp_simple_ui.api.get_user_ui_prefs" });
      if (r && r.message) {
        window.fwp_ui.prefs = r.message;
        window.fwp_ui.prefs.menu_level = "advance";
        window.fwp_ui.loaded = true;
        document.dispatchEvent(new CustomEvent("fwp-prefs-loaded", { detail: r.message }));
      }
    } catch (e) { }
    return window.fwp_ui.prefs;
  }

  async function loadPrefs() {
    if (!frappe.session || frappe.session.user === "Guest") return;
    await ensurePrefs();
    applyMode();
    injectProfileDropdownToggle();
    maybeRedirectHome();
    if (window.fwp_ui.prefs.simple_mode) {
      const scheduleInject = () => {
        injectUniversalActionButtons();
        if (window.location.pathname.startsWith("/app/query-report/")) {
          attachSavedReportBar();
          injectTFormatSwitcher();
        }
      };
      setTimeout(scheduleInject, 200);
      setTimeout(scheduleInject, 900);
      setTimeout(scheduleInject, 2000);
    }
  }

  function maybeRedirectHome() {
    if (!window.fwp_ui.prefs.simple_mode) return;
    const p = window.location.pathname;
    if (p === "/app" || p === "/app/" || p === "/app/home" || p === "/app/Home") {
      frappe.set_route("fwp-home");
    }
  }

  async function savePrefs(simpleMode) {
    const prevMode = Boolean(window.fwp_ui.prefs.simple_mode);
    const chk = document.getElementById("fwp-simple-mode-chk");
    try {
      const r = await frappe.call({
        method: "fwp_simple_ui.api.save_user_ui_prefs",
        args: { simple_mode: simpleMode ? 1 : 0, menu_level: "Advance" },
      });
      if (r && r.message) {
        window.fwp_ui.prefs.simple_mode = Boolean(r.message.simple_mode);
        window.fwp_ui.prefs.menu_level = "advance";
        applyMode();
        injectProfileDropdownToggle();
        if (window.fwp_ui.prefs.simple_mode && !prevMode) {
          frappe.set_route("fwp-home");
        } else if (!window.fwp_ui.prefs.simple_mode && prevMode) {
          document.querySelectorAll(".fwp-hidden-section").forEach((el) => el.classList.remove("fwp-hidden-section"));
          document.querySelectorAll(".fwp-opt-hidden").forEach((el) => el.classList.remove("fwp-opt-hidden"));
          document.querySelectorAll(".fwp-progressive-bars, .fwp-saved-rep-bar, .fwp-form-more-bar").forEach((el) => el.remove());
          const onFwpPage = window.location.pathname.includes("/fwp-");
          window.location.href = onFwpPage ? "/app/home" : window.location.href;
        }
      }
    } catch (e) {
      if (chk) chk.checked = prevMode;
      frappe.show_alert({ message: __("Unable to save UI mode preference. Please try again."), indicator: "red" });
    }
  }

  // Auto-collapse sidebar on mobile/tablet so the screen starts clean & readable!
  if (typeof window.fwp_ui.sidebarHidden !== "boolean" || (window.innerWidth <= 900 && !window.fwp_ui._mobileInitDone)) {
    window.fwp_ui.sidebarHidden = window.innerWidth <= 900;
    window.fwp_ui._mobileInitDone = true;
  }

  function ensureMobileBackdrop() {
    let bd = document.getElementById("fwp-mobile-backdrop");
    if (!bd) {
      bd = document.createElement("div");
      bd.id = "fwp-mobile-backdrop";
      bd.addEventListener("click", () => toggleSidebarHidden(true));
      document.body.appendChild(bd);
    }
    const show = Boolean(window.fwp_ui.prefs.simple_mode && !window.fwp_ui.sidebarHidden && window.innerWidth <= 900);
    bd.classList.toggle("show", show);
  }

  function toggleSidebarHidden(forceVal) {
    window.fwp_ui.sidebarHidden = typeof forceVal === "boolean" ? forceVal : !window.fwp_ui.sidebarHidden;
    document.body.classList.toggle("fwp-sidebar-collapsed", window.fwp_ui.sidebarHidden);
    const showBtn = document.getElementById("fwp-nav-menu-btn");
    if (showBtn) {
      showBtn.style.display = window.fwp_ui.sidebarHidden ? "inline-flex" : "none";
    }
    ensureMobileBackdrop();
  }

  window.addEventListener("resize", () => {
    if (!window.fwp_ui.prefs.simple_mode) return;
    const isMob = window.innerWidth <= 900;
    if (window.fwp_ui._lastIsMobile !== isMob) {
      window.fwp_ui._lastIsMobile = isMob;
      toggleSidebarHidden(isMob);
    } else {
      ensureMobileBackdrop();
    }
  });

  function injectNavbarControls() {
    const navbarContainer = document.querySelector("header.navbar .container");
    if (!navbarContainer) return;
    let menuBtn = document.getElementById("fwp-nav-menu-btn");
    let backBtn = document.getElementById("fwp-nav-back-btn");

    if (!window.fwp_ui.prefs.simple_mode) {
      if (menuBtn) menuBtn.remove();
      if (backBtn) backBtn.remove();
      return;
    }

    if (!backBtn) {
      backBtn = document.createElement("button");
      backBtn.id = "fwp-nav-back-btn";
      backBtn.type = "button";
      backBtn.className = "fwp-nav-ctrl-btn";
      backBtn.innerHTML = "&#8592; Back";
      backBtn.addEventListener("click", () => {
        if (window.history.length > 1) window.history.back();
        else frappe.set_route("fwp-home");
      });
      navbarContainer.insertBefore(backBtn, navbarContainer.firstElementChild);
    }

    if (!menuBtn) {
      menuBtn = document.createElement("button");
      menuBtn.id = "fwp-nav-menu-btn";
      menuBtn.type = "button";
      menuBtn.className = "fwp-nav-ctrl-btn";
      menuBtn.innerHTML = "&#9776; Menu";
      menuBtn.style.display = window.fwp_ui.sidebarHidden ? "inline-flex" : "none";
      menuBtn.addEventListener("click", () => toggleSidebarHidden(false));
      navbarContainer.insertBefore(menuBtn, navbarContainer.firstElementChild);
    } else {
      menuBtn.style.display = window.fwp_ui.sidebarHidden ? "inline-flex" : "none";
    }
  }

  function applyMode() {
    const prefs = window.fwp_ui.prefs;
    document.body.classList.toggle("fwp-simple-mode", Boolean(prefs.simple_mode));
    document.body.classList.toggle("fwp-compact-form", Boolean(prefs.simple_mode && window.fwp_ui.compactForms));
    document.body.classList.toggle("fwp-sidebar-collapsed", Boolean(prefs.simple_mode && window.fwp_ui.sidebarHidden));
    ["fwp-simple-bar", "fwp-navbar-level"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.remove();
    });
    injectNavbarControls();
    renderAppSidebar();
    ensureMobileBackdrop();
  }

  async function openFeatureGuideModal() {
    const res = await frappe.call({ method: "fwp_simple_ui.api.get_feature_guide_summary" });
    const data = res.message || {};
    const groups = data.groups || [];
    const expanded = {};
    const dlg = new frappe.ui.Dialog({ title: "Modules, Masters & Starter Guide", size: "large" });

    function renderGuide() {
      dlg.$body.html(`
        <div style="padding:2px;">
          <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;border-bottom:2px solid #b6d6ec;padding-bottom:10px;margin-bottom:12px;">
            <div style="display:flex;align-items:center;gap:10px;">
              <img src="${FRAPPE_LOGO}" alt="Logo" style="width:28px;height:28px;" />
              <div>
                <div style="font-size:15px;font-weight:700;color:#0c4a6e;">${esc(data.title || "Included Modules & Starter Guide")}</div>
                <div style="font-size:12px;color:#4b7496;">Date: ${esc(data.generated_on || "")}</div>
              </div>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:6px;">
              <button type="button" class="btn btn-xs btn-default" id="fwp-guide-expand-all">Expand All</button>
              <button type="button" class="btn btn-xs btn-default" id="fwp-guide-collapse-all">Collapse All</button>
              <button type="button" class="btn btn-xs btn-default" id="fwp-guide-csv-btn">Download Excel (CSV)</button>
              <button type="button" class="btn btn-xs btn-primary" id="fwp-guide-print-btn">Print / PDF</button>
            </div>
          </div>
          ${groups
            .map(
              (grp, gi) => `
            <div style="margin-bottom:14px;">
              <div style="font-size:13px;font-weight:700;color:#0369a1;margin-bottom:6px;">${esc(grp.title)}</div>
              ${(grp.items || [])
                .map((it, ii) => {
                  const key = `${gi}:${ii}`;
                  const isOpen = Boolean(expanded[key]);
                  return `
                    <div class="fwp-acc-card">
                      <div class="fwp-acc-hdr" data-key="${key}">
                        <span>${esc(it.name)}</span>
                        <span>${isOpen ? "&#9662;" : "&#9656;"}</span>
                      </div>
                      ${
                        isOpen
                          ? `<div class="fwp-acc-body"><div class="fwp-chip-list">${(it.details || []).map((d) => `<span class="fwp-info-chip">${esc(d)}</span>`).join("")}</div></div>`
                          : ""
                      }
                    </div>`;
                })
                .join("")}
            </div>`
            )
            .join("")}
        </div>
      `);
      dlg.$body.find(".fwp-acc-hdr").on("click", function () {
        const k = $(this).data("key");
        expanded[k] = !expanded[k];
        renderGuide();
      });
      dlg.$body.find("#fwp-guide-expand-all").on("click", () => {
        groups.forEach((g, gi) => (g.items || []).forEach((_, ii) => (expanded[`${gi}:${ii}`] = true)));
        renderGuide();
      });
      dlg.$body.find("#fwp-guide-collapse-all").on("click", () => {
        Object.keys(expanded).forEach((k) => delete expanded[k]);
        renderGuide();
      });
      dlg.$body.find("#fwp-guide-csv-btn").on("click", () => {
        const flat = [];
        groups.forEach((g) => (g.items || []).forEach((it) => (it.details || []).forEach((d) => flat.push([g.title, it.name, d]))));
        downloadCsv("erpnext-modules-masters-and-starters.csv", ["Category", "Item / Preset", "Included Detail"], flat);
      });
      dlg.$body.find("#fwp-guide-print-btn").on("click", () => {
        const w = window.open("", "_blank", "width=920,height=720");
        if (!w) return;
        w.document.write(`<html><head><title>Modules & Starter Guide</title><style>body{font-family:Segoe UI,Arial,sans-serif;padding:24px;color:#0f2942;}h2{color:#0c4a6e;margin:0 0 4px;}h3{background:#eaf5fc;color:#0369a1;padding:6px 10px;border:1px solid #b6d6ec;margin:14px 0 6px;font-size:14px;}table{width:100%;border-collapse:collapse;margin-bottom:10px;}td{border:1px solid #b6d6ec;padding:7px 10px;font-size:12.5px;vertical-align:top;}</style></head><body>`);
        w.document.write(`<h2>${esc(data.title || "Included Modules & Starter Guide")}</h2><div style="font-size:12px;color:#4b7496;margin-bottom:12px;">Date: ${esc(data.generated_on || "")}</div>`);
        groups.forEach((g) => {
          w.document.write(`<h3>${esc(g.title)}</h3><table>`);
          (g.items || []).forEach((it) => w.document.write(`<tr><td style="width:240px;font-weight:600;">${esc(it.name)}</td><td>${esc((it.details || []).join(", "))}</td></tr>`));
          w.document.write(`</table>`);
        });
        w.document.write(`</body></html>`);
        w.document.close();
        w.focus();
        w.print();
      });
    }

    renderGuide();
    dlg.show();
  }

  function injectProfileDropdownToggle() {
    const menu = document.querySelector("#toolbar-user");
    if (!menu) return;
    const existing = menu.querySelector(".fwp-profile-toggle-box");
    const prefs = window.fwp_ui.prefs;
    if (existing) {
      const chk = existing.querySelector("#fwp-simple-mode-chk");
      if (chk) chk.checked = Boolean(prefs.simple_mode);
      return;
    }

    const box = document.createElement("div");
    box.className = "fwp-profile-toggle-box";
    box.addEventListener("click", (e) => e.stopPropagation());
    box.innerHTML = `
      <div class="fwp-profile-toggle-row">
        <label class="fwp-profile-toggle-label">
          <input type="checkbox" id="fwp-simple-mode-chk" ${prefs.simple_mode ? "checked" : ""} />
          <span>Simple Business Mode</span>
        </label>
        <button type="button" class="fwp-more-dot-btn" id="fwp-more-dot-btn" title="More options">&#8942;</button>
      </div>
      <div class="fwp-dot-popover" id="fwp-dot-popover" style="display:none;">
        <button type="button" id="fwp-open-ai-btn">&#10024; Ask AI Assistant</button>
        <button type="button" id="fwp-open-ai-settings-btn">&#9881; AI Settings</button>
        <button type="button" id="fwp-open-finder-btn">&#128269; Find Any Option (Where Is It?)</button>
        <button type="button" id="fwp-open-guide-btn">Open Modules &amp; Starter Guide</button>
      </div>
    `;
    box.querySelector("#fwp-simple-mode-chk").addEventListener("change", (e) => savePrefs(e.currentTarget.checked));
    const pop = box.querySelector("#fwp-dot-popover");
    box.querySelector("#fwp-more-dot-btn").addEventListener("click", () => {
      pop.style.display = pop.style.display === "none" ? "block" : "none";
    });
    box.querySelector("#fwp-open-ai-btn").addEventListener("click", () => {
      pop.style.display = "none";
      openAskAiModal();
    });
    box.querySelector("#fwp-open-ai-settings-btn").addEventListener("click", () => {
      pop.style.display = "none";
      openAiSettingsModal();
    });
    box.querySelector("#fwp-open-finder-btn").addEventListener("click", () => {
      pop.style.display = "none";
      openOptionFinderModal();
    });
    box.querySelector("#fwp-open-guide-btn").addEventListener("click", () => {
      pop.style.display = "none";
      openFeatureGuideModal();
    });
    const firstChild = menu.firstElementChild;
    if (firstChild) menu.insertBefore(box, firstChild);
    else menu.appendChild(box);
  }

  function renderAppSidebar(scrollToGroupId) {
    let rail = document.getElementById("fwp-app-sidebar");
    if (!window.fwp_ui.prefs.simple_mode) {
      if (rail) rail.remove();
      return;
    }
    const prevScrollEl = rail ? rail.querySelector(".fwp-rail-scroll") : null;
    if (prevScrollEl) {
      window.fwp_ui.railScrollTop = prevScrollEl.scrollTop;
    }
    if (!rail) {
      rail = document.createElement("aside");
      rail.id = "fwp-app-sidebar";
      document.body.appendChild(rail);
    }

    const groups = window.fwp_ui.prefs.sidebar_groups || [
      { id: "basic", label: "Basic" },
      { id: "regular", label: "Regular" },
      { id: "advance", label: "Advance" },
      { id: "setup", label: "Setup & Admin" },
      { id: "extra", label: "Extra" },
    ];
    const mods = window.fwp_ui.prefs.modules || [];
    const curPath = window.location.pathname;
    const curModParam = new URLSearchParams(window.location.search).get("module");

    const groupsHtml = groups
      .map((g) => {
        const items = mods.filter((m) => (m.group || "basic") === g.id);
        if (!items.length) return "";
        const collapsed = Boolean(window.fwp_ui.collapsedGroups[g.id]);
        let inner = "";
        if (!collapsed) {
          // Group consecutive items with the same "cluster" inside a thicker bordered box!
          const parts = [];
          let i = 0;
          while (i < items.length) {
            const cur = items[i];
            const linkHtml = (m) => {
              let isAct = false;
              if (m.route && m.route.includes("?module=")) {
                const mMod = new URLSearchParams(m.route.split("?")[1]).get("module");
                isAct = curPath === "/app/fwp-module" && curModParam === mMod;
              } else {
                isAct = curPath === m.route;
              }
              return `<a class="fwp-rail-link ${isAct ? "active" : ""}" href="${esc(m.route)}"><span>${esc(m.label)}</span></a>`;
            };
            if (cur.cluster) {
              const clusterName = cur.cluster;
              const clusterItems = [];
              while (i < items.length && items[i].cluster === clusterName) {
                clusterItems.push(linkHtml(items[i]));
                i++;
              }
              parts.push(`<div class="fwp-rail-cluster">${clusterItems.join("")}</div>`);
            } else {
              parts.push(linkHtml(cur));
              i++;
            }
          }
          inner = `<div class="fwp-rail-items">${parts.join("")}</div>`;
        }
        return `
          <div class="fwp-rail-group" data-gid-wrap="${esc(g.id)}" data-open="${collapsed ? "0" : "1"}">
            <div class="fwp-rail-group-hdr" data-gid="${esc(g.id)}">
              <span>${esc(g.label)}</span>
              <span class="fwp-rail-arrow">${collapsed ? "&#9656;" : "&#9662;"}</span>
            </div>
            ${inner}
          </div>
        `;
      })
      .join("");

    rail.innerHTML = `
      <div class="fwp-rail-brand">
        <a class="fwp-rail-brand-left" href="/app/fwp-home">
          <img class="fwp-rail-brand-img" src="${FRAPPE_LOGO}" alt="Frappe" />
          <span class="fwp-rail-title">ERPNext</span>
        </a>
        <button type="button" class="fwp-rail-hide-btn" id="fwp-rail-hide-btn" title="Hide Sidebar">&#8249;</button>
      </div>
      <div style="padding:8px 10px 4px;display:flex;flex-direction:column;gap:5px;">
        <button type="button" class="fwp-rail-finder-btn" id="fwp-rail-finder-btn">&#128269; Find Any Option...</button>
        <button type="button" class="fwp-rail-ai-btn" id="fwp-rail-ai-btn">&#10024; Ask AI Assistant</button>
      </div>
      <div class="fwp-rail-scroll">${groupsHtml}</div>
      <div class="fwp-rail-footer">
        <button type="button" class="fwp-rail-exit" id="fwp-rail-exit-btn">Standard ERPNext View</button>
      </div>
    `;

    const newScrollEl = rail.querySelector(".fwp-rail-scroll");
    if (newScrollEl) {
      newScrollEl.scrollTop = window.fwp_ui.railScrollTop || 0;
      newScrollEl.addEventListener("scroll", () => {
        window.fwp_ui.railScrollTop = newScrollEl.scrollTop;
      });
    }
    if (scrollToGroupId) {
      const safeId = window.CSS && CSS.escape ? CSS.escape(scrollToGroupId) : scrollToGroupId.replace(/"/g, "");
      const grpEl = rail.querySelector(`.fwp-rail-group[data-gid-wrap="${safeId}"]`);
      if (grpEl && grpEl.scrollIntoView) {
        setTimeout(() => grpEl.scrollIntoView({ behavior: "smooth", block: "end" }), 30);
      }
    }

    rail.querySelector("#fwp-rail-hide-btn").addEventListener("click", () => toggleSidebarHidden(true));
    rail.querySelector("#fwp-rail-finder-btn").addEventListener("click", () => {
      if (window.innerWidth <= 900) toggleSidebarHidden(true);
      openOptionFinderModal();
    });
    rail.querySelector("#fwp-rail-ai-btn").addEventListener("click", () => {
      if (window.innerWidth <= 900) toggleSidebarHidden(true);
      openAskAiModal();
    });
    rail.querySelectorAll(".fwp-rail-group-hdr").forEach((hdr) => {
      hdr.addEventListener("click", () => {
        const gid = hdr.dataset.gid;
        const willOpen = Boolean(window.fwp_ui.collapsedGroups[gid]);
        window.fwp_ui.collapsedGroups[gid] = !willOpen;
        renderAppSidebar(willOpen ? gid : null);
      });
    });
    rail.querySelectorAll(".fwp-rail-link").forEach((lnk) => {
      lnk.addEventListener("click", (e) => {
        if (window.innerWidth <= 900) toggleSidebarHidden(true);
        const href = lnk.getAttribute("href") || "";
        if (href.startsWith("/app/fwp-module?module=")) {
          e.preventDefault();
          const modParam = new URLSearchParams(href.split("?")[1]).get("module");
          if (window.location.pathname === "/app/fwp-module") {
            window.history.pushState({}, "", href);
            document.dispatchEvent(new CustomEvent("fwp-route-change"));
            renderAppSidebar();
          } else {
            window.fwp_ui._pendingModule = modParam;
            frappe.set_route("fwp-module");
            setTimeout(() => {
              if (window.location.pathname === "/app/fwp-module") {
                window.history.replaceState({}, "", href);
                document.dispatchEvent(new CustomEvent("fwp-route-change"));
                renderAppSidebar();
              }
            }, 60);
          }
        }
      });
    });
    rail.querySelector("#fwp-rail-exit-btn").addEventListener("click", () => savePrefs(false));
  }

  // Safe Progressive Form Disclosure (+ More / + Advanced)
  // STRICTLY only hides explicit Section Break wrappers (never Tab Break panes or primary fields!)
  function applyProgressiveForm(frm) {
    if (!window.fwp_ui.prefs.simple_mode) return;
    const cfg = (window.fwp_ui.prefs.progressive_forms || {})[frm.doctype];
    if (!cfg || !frm.$wrapper || !frm.meta) return;
    const wrapper = frm.$wrapper[0];
    const body = wrapper.querySelector(".form-layout");
    if (!body) return;

    const fieldTypeMap = {};
    (frm.meta.fields || []).forEach((f) => {
      fieldTypeMap[f.fieldname] = f.fieldtype;
    });
    const isSafeSection = (fn) => fieldTypeMap[fn] === "Section Break";
    const moreFields = (cfg.more || []).filter(isSafeSection);
    const advFields = (cfg.advanced || []).filter(isSafeSection);
    if (!moreFields.length && !advFields.length) return;

    const setGroupHidden = (fieldnames, hidden) => {
      fieldnames.forEach((fn) => {
        const fld = frm.fields_dict && frm.fields_dict[fn];
        if (fld && fld.wrapper && fld.wrapper.classList.contains("form-section")) {
          fld.wrapper.classList.toggle("fwp-hidden-section", hidden);
        }
      });
    };

    const existing = wrapper.querySelector(".fwp-progressive-bars");
    if (existing) existing.remove();
    let moreOpen = false;
    let advOpen = false;
    setGroupHidden(moreFields, true);
    setGroupHidden(advFields, true);

    const bars = document.createElement("div");
    bars.className = "fwp-progressive-bars";
    bars.innerHTML = `
      ${moreFields.length ? `<button type="button" class="fwp-prog-btn" data-grp="more">+ More</button>` : ""}
      ${advFields.length ? `<button type="button" class="fwp-prog-btn" data-grp="adv">+ Advanced</button>` : ""}
    `;
    const mBtn = bars.querySelector('[data-grp="more"]');
    if (mBtn) {
      mBtn.addEventListener("click", (e) => {
        moreOpen = !moreOpen;
        setGroupHidden(moreFields, !moreOpen);
        e.currentTarget.classList.toggle("open", moreOpen);
        e.currentTarget.textContent = moreOpen ? "− Hide More" : "+ More";
      });
    }
    const aBtn = bars.querySelector('[data-grp="adv"]');
    if (aBtn) {
      aBtn.addEventListener("click", (e) => {
        advOpen = !advOpen;
        setGroupHidden(advFields, !advOpen);
        e.currentTarget.classList.toggle("open", advOpen);
        e.currentTarget.textContent = advOpen ? "− Hide Advanced" : "+ Advanced";
      });
    }
    body.appendChild(bars);
  }

  // Saved Custom Report Views + ★ Favorite Default on EVERY Query Report (STRICTLY Simple Mode only!)
  const _favApplied = {};
  async function attachSavedReportBar() {
    if (!window.fwp_ui.prefs.simple_mode) return;
    if (!window.frappe || !frappe.query_report || !frappe.query_report.report_name) return;
    const qr = frappe.query_report;
    const repName = qr.report_name;
    const host = document.querySelector("#page-query-report .layout-main-section") || document.querySelector(".page-body .layout-main-section");
    if (!host) return;

    const r = await frappe.call({ method: "fwp_simple_ui.api.get_saved_report_views", args: { report_name: repName } });
    if (!window.fwp_ui.prefs.simple_mode || !frappe.query_report || frappe.query_report.report_name !== repName) return;
    const views = r.message || [];

    // Auto-apply ★ Favorite default once per fresh report visit (if user didn't pass explicit filters in URL)
    const fav = views.find((v) => v.is_favorite);
    const hasUrlFilters = window.location.search && window.location.search.includes("=");
    if (fav && !_favApplied[repName] && !hasUrlFilters && qr.filters && qr.filters.length) {
      _favApplied[repName] = true;
      try {
        qr.set_filter_value(fav.filters || {});
      } catch (e) {}
    }

    let bar = host.querySelector(".fwp-saved-rep-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "fwp-saved-rep-bar";
      host.prepend(bar);
    }

    bar.innerHTML = `
      <span style="font-size:12px;font-weight:700;color:#0369a1;">Saved Views:</span>
      ${
        views.length
          ? views
              .map(
                (v, i) => `
            <span class="fwp-saved-rep-chip" data-idx="${i}">
              <button type="button" class="fwp-load-view-btn" title="Load this saved report">${esc(v.name)}</button>
              <button type="button" class="fwp-star-btn ${v.is_favorite ? "is-fav" : ""}" title="${v.is_favorite ? "Default favorite (auto-opens)" : "Set as favorite default"}">${v.is_favorite ? "&#9733;" : "&#9734;"}</button>
              <button type="button" class="fwp-del-view-btn" title="Delete saved view">&times;</button>
            </span>`
              )
              .join("")
          : `<span style="font-size:12px;color:#4b7496;">None saved yet</span>`
      }
      <button type="button" class="btn btn-xs btn-primary" id="fwp-save-rep-view-btn" style="margin-left:auto;">+ Save Current View</button>
    `;

    bar.querySelectorAll(".fwp-saved-rep-chip").forEach((chip) => {
      const v = views[Number(chip.dataset.idx)];
      if (!v) return;
      chip.querySelector(".fwp-load-view-btn").addEventListener("click", () => {
        try {
          qr.set_filter_value(v.filters || {});
        } catch (_) {
          Object.entries(v.filters || {}).forEach(([k, val]) => {
            try { qr.set_filter_value(k, val); } catch (__) {}
          });
          qr.refresh && qr.refresh();
        }
      });
      chip.querySelector(".fwp-star-btn").addEventListener("click", async () => {
        await frappe.call({
          method: "fwp_simple_ui.api.set_favorite_report_view",
          args: { report_name: repName, view_name: v.name, is_favorite: v.is_favorite ? 0 : 1 },
        });
        attachSavedReportBar();
      });
      chip.querySelector(".fwp-del-view-btn").addEventListener("click", async () => {
        await frappe.call({
          method: "fwp_simple_ui.api.delete_report_view",
          args: { report_name: repName, view_name: v.name },
        });
        attachSavedReportBar();
      });
    });

    bar.querySelector("#fwp-save-rep-view-btn").addEventListener("click", () => {
      const dlg = new frappe.ui.Dialog({
        title: `Save View: ${repName}`,
        fields: [
          { fieldname: "view_name", label: "View Name", fieldtype: "Data", reqd: 1, placeholder: "e.g. This Month GST" },
          { fieldname: "is_favorite", label: "Set as Favorite Default (auto-open this view)", fieldtype: "Check", default: 0 },
        ],
        primary_action_label: "Save",
        async primary_action(vals) {
          const curFilters = qr.get_filter_values ? qr.get_filter_values() : {};
          await frappe.call({
            method: "fwp_simple_ui.api.save_report_view",
            args: {
              report_name: repName,
              view_name: vals.view_name,
              filters_json: JSON.stringify(curFilters || {}),
              is_favorite: vals.is_favorite ? 1 : 0,
            },
          });
          dlg.hide();
          attachSavedReportBar();
        },
      });
      dlg.show();
    });
  }

  // Keep navbar Workspace breadcrumbs inside Simple Business Mode (never dump back to old ERPNext!)
  const BREADCRUMB_MAP = {
    accounting: "/app/fwp-module?module=sales",
    selling: "/app/fwp-module?module=sales",
    buying: "/app/fwp-module?module=purchase",
    stock: "/app/fwp-module?module=stock",
    hr: "/app/fwp-module?module=hr_payroll",
    payroll: "/app/fwp-module?module=hr_payroll",
    manufacturing: "/app/fwp-module?module=manufacturing",
    assets: "/app/fwp-module?module=assets_projects",
    projects: "/app/fwp-module?module=assets_projects",
    crm: "/app/fwp-module?module=crm",
    exim: "/app/fwp-module?module=exim",
    "gst-india": "/app/fwp-module?module=gst_tax",
    support: "/app/fwp-module?module=support_quality",
    quality: "/app/fwp-module?module=support_quality",
    home: "/app/fwp-home",
  };

  document.addEventListener(
    "click",
    (e) => {
      if (!window.fwp_ui.prefs.simple_mode) return;
      const a = e.target && e.target.closest && e.target.closest("#navbar-breadcrumbs a");
      if (!a) return;
      const href = (a.getAttribute("href") || "").toLowerCase();
      const seg = href.replace(/^\/app\//, "").split(/[/?#]/)[0];
      if (BREADCRUMB_MAP[seg]) {
        e.preventDefault();
        e.stopPropagation();
        const target = BREADCRUMB_MAP[seg];
        if (target.includes("?module=")) {
          if (window.location.pathname === "/app/fwp-module") {
            window.history.pushState({}, "", target);
            document.dispatchEvent(new CustomEvent("fwp-route-change"));
            renderAppSidebar();
          } else {
            frappe.set_route("fwp-module");
            setTimeout(() => {
              window.history.replaceState({}, "", target);
              document.dispatchEvent(new CustomEvent("fwp-route-change"));
              renderAppSidebar();
            }, 60);
          }
        } else {
          frappe.set_route(target.replace(/^\/app\//, ""));
        }
      }
    },
    true
  );

  // Reorder Form Tabs for SMB priority & expand abbreviated names (e.g. "Exim" -> "Export & Import (EXIM)")
  const FORM_TAB_PRIORITY = {
    "details": 1,
    "address & contact": 2,
    "address and contact": 2,
    "payments": 3,
    "e-way bill & e-invoice": 4,
    "terms": 5,
    "connections": 6,
    "more info": 7,
    "exim": 99,
    "export & import (exim)": 99,
  };

  function reorderFormTabs(frm) {
    if (!window.fwp_ui.prefs.simple_mode || !frm || !frm.$wrapper) return;
    const ul = frm.$wrapper[0].querySelector(".form-tabs-list ul, .form-tabs");
    if (!ul) return;
    const items = Array.from(ul.children).filter((el) => el.matches("li.nav-item"));
    if (!items.length) return;
    items.forEach((li) => {
      const a = li.querySelector("a, .nav-link");
      if (!a) return;
      const raw = (a.textContent || "").trim();
      if (raw.toLowerCase() === "exim") {
        a.textContent = "Export & Import (EXIM)";
      }
      const key = (a.textContent || "").trim().toLowerCase();
      li.dataset.fwpTabOrder = String(FORM_TAB_PRIORITY[key] || 50);
    });
    items.sort((a, b) => Number(a.dataset.fwpTabOrder) - Number(b.dataset.fwpTabOrder));
    items.forEach((li) => ul.appendChild(li));
  }

  // Dedicated native inline "e-Way Bill & e-Invoice" tab on GST transaction forms (NO popup modal!)
  function renderEwayPaneContent(frm, pane) {
    const d = frm.doc || {};
    const ewayFields = [
      ["e-Waybill Status", d.e_waybill_status || "Not Applicable"],
      ["e-Waybill No.", d.ewaybill || "—"],
      ["Transporter", d.transporter_name || d.transporter || "—"],
      ["Vehicle No.", d.vehicle_no || "—"],
      ["LR / Receipt No.", d.lr_no || "—"],
      ["Transport Mode", d.mode_of_transport || "—"],
      ["Distance (km)", d.distance != null && d.distance !== "" ? d.distance : "—"],
    ];
    const einvFields = [
      ["e-Invoice IRN", d.irn || "—"],
      ["e-Invoice Status", d.einvoice_status || "—"],
      ["Ack No.", d.ack_no || "—"],
      ["Ack Date", d.ack_date || "—"],
    ];
    pane.innerHTML = `
      <div style="padding:14px 10px 8px;">
        <div class="fwp-mf-group-title" style="margin-top:0;">e-Way Bill Details</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;margin-bottom:14px;">
          ${ewayFields
            .map(
              ([k, v]) => `
            <div style="background:#f8fcff;border:1px solid #d8ecfa;border-radius:8px;padding:9px 12px;">
              <div style="font-size:11.5px;font-weight:600;color:#4b7496;margin-bottom:2px;">${esc(k)}</div>
              <div style="font-size:13.5px;font-weight:700;color:#0c4a6e;word-break:break-word;">${esc(v)}</div>
            </div>`
            )
            .join("")}
        </div>
        <div class="fwp-mf-group-title">e-Invoice Details</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;margin-bottom:16px;">
          ${einvFields
            .map(
              ([k, v]) => `
            <div style="background:#f8fcff;border:1px solid #d8ecfa;border-radius:8px;padding:9px 12px;">
              <div style="font-size:11.5px;font-weight:600;color:#4b7496;margin-bottom:2px;">${esc(k)}</div>
              <div style="font-size:13.5px;font-weight:700;color:#0c4a6e;word-break:break-word;">${esc(v)}</div>
            </div>`
            )
            .join("")}
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:8px;padding-top:8px;border-top:1px solid #e6f1f8;">
          <button type="button" class="btn btn-sm btn-default" id="fwp-ew-open-log">Open e-Waybill Log</button>
          <button type="button" class="btn btn-sm btn-default" id="fwp-ei-open-log">Open e-Invoice Log</button>
        </div>
      </div>
    `;
    const ewBtn = pane.querySelector("#fwp-ew-open-log");
    const eiBtn = pane.querySelector("#fwp-ei-open-log");
    if (ewBtn) {
      if (frappe.model.can_read("e-Waybill Log")) ewBtn.addEventListener("click", () => frappe.set_route("List", "e-Waybill Log"));
      else ewBtn.style.display = "none";
    }
    if (eiBtn) {
      if (frappe.model.can_read("e-Invoice Log")) eiBtn.addEventListener("click", () => frappe.set_route("List", "e-Invoice Log"));
      else eiBtn.style.display = "none";
    }
  }

  function ensureEwayButtonOrTab(frm) {
    const gstDts = new Set(["Sales Invoice", "Purchase Invoice", "Delivery Note", "Purchase Receipt"]);
    if (!window.fwp_ui.prefs.simple_mode || !frm || !gstDts.has(frm.doctype) || !frm.$wrapper) return;
    const root = frm.$wrapper[0];
    const ul = root.querySelector(".form-tabs-list ul, .form-tabs");
    const tabContent = root.querySelector(".form-tab-content");
    if (!ul || !tabContent) return;

    const safeId = `fwp-eway-pane-${frm.doctype.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
    let pane = tabContent.querySelector(".fwp-eway-tab-pane");
    if (!pane) {
      pane = document.createElement("div");
      pane.id = safeId;
      pane.className = "tab-pane fade fwp-eway-tab-pane";
      pane.setAttribute("role", "tabpanel");
      pane.setAttribute("aria-labelledby", `${safeId}-tab`);
      pane.setAttribute("data-fieldname", "fwp_eway_tab");
      tabContent.appendChild(pane);
    }
    renderEwayPaneContent(frm, pane);

    let li = ul.querySelector(".fwp-eway-tab-item");
    if (!li) {
      li = document.createElement("li");
      li.className = "nav-item fwp-eway-tab-item";
      li.dataset.fwpTabOrder = "4";
      li.innerHTML = `<button type="button" class="nav-link" id="${safeId}-tab" data-toggle="tab" data-target="#${safeId}" role="tab" aria-controls="${safeId}" aria-selected="false">e-Way Bill &amp; e-Invoice</button>`;
      const btn = li.querySelector("button");
      $(btn).on("shown.bs.tab", () => {
        renderEwayPaneContent(frm, pane);
      });
      ul.appendChild(li);
    }
  }

  // Default-hidden clutter rules for clean SMB start across ALL forms & tabs
  // (Empty mandatory reqd=1 fields are NEVER hidden, regardless of rules!)
  const FWP_DEFAULT_HIDDEN_FIELDS = new Set([
    "posting_time",
    "due_date",
    "is_pos",
    "is_return",
    "is_debit_note",
    "is_rate_adjustment_entry",
    "out_of_scope_of_gst",
    "is_out_of_scope",
    "update_stock",
    "e_waybill_status",
    "ewaybill",
    "use_company_roundoff_cost_center",
    "disable_rounded_total",
    "total_advance",
  ]);
  const FWP_DEFAULT_HIDDEN_SECTIONS = new Set([
    "accounting_dimensions_section",
    "currency_and_price_list",
  ]);
  const FWP_SKIP_FIELD_TYPES = new Set(["Tab Break", "Section Break", "Column Break", "HTML", "Button", "Fold"]);

  function getFormMetaMap(frm) {
    const map = {};
    if (frm && frm.meta && Array.isArray(frm.meta.fields)) {
      frm.meta.fields.forEach((f) => {
        if (f && f.fieldname) map[f.fieldname] = f;
      });
    }
    return map;
  }

  function isInGrid(el) {
    return Boolean(el && el.closest && el.closest('.form-grid, .grid-row-open, .grid-body, .grid-heading-row'));
  }

  function isSectionCollapsible(secEl) {
    return Boolean(secEl && (secEl.classList.contains("collapsible") || secEl.querySelector(".section-head.collapsible")));
  }

  function getEmptyReqdSet(frm) {
    const emptyReqd = new Set();
    if (frm && frm.meta && Array.isArray(frm.meta.fields) && frm.doc) {
      frm.meta.fields.forEach((f) => {
        const liveDf = (frm.fields_dict && frm.fields_dict[f.fieldname] && frm.fields_dict[f.fieldname].df) || f;
        if (!liveDf.reqd) return;
        const val = frm.doc[f.fieldname];
        if (val == null || val === "" || (Array.isArray(val) && val.length === 0)) {
          emptyReqd.add(f.fieldname);
        }
      });
    }
    return emptyReqd;
  }

  function niceLabel(fn, meta, el) {
    if (meta && meta.label) return String(meta.label).trim();
    if (el) {
      const lbl = el.querySelector(".control-label, .section-head");
      const txt = lbl ? (lbl.textContent || "").replace(/\s+/g, " ").trim() : "";
      if (txt) return txt;
    }
    return String(fn || "").replace(/_/g, " ").replace(/\b\w/g, (m) => m.toUpperCase());
  }

  function getActiveTabInfo(frm) {
    const root = frm.$wrapper[0];
    const layout = root.querySelector(".form-page .form-layout") || root.querySelector(".form-layout") || root;
    const activePane = layout.querySelector(".form-tab-content .tab-pane.active");
    if (activePane) {
      const tabKey =
        activePane.getAttribute("data-fieldname") ||
        activePane.getAttribute("id") ||
        "__main__";
      const activeNav = layout.querySelector(".form-tabs-list .nav-link.active");
      const tabLabel = activeNav ? (activeNav.textContent || "").trim() : "Details";
      return { tabKey, tabLabel, pane: activePane, layout, root };
    }
    return { tabKey: "__main__", tabLabel: "Form", pane: layout, layout, root };
  }

  function getStateKey(doctype, tabKey) {
    return `${doctype}::${tabKey || "__main__"}`;
  }

  function getSavedTabState(doctype, tabKey) {
    const all = window.fwp_ui.prefs.form_tab_states || {};
    const s = all[getStateKey(doctype, tabKey)] || {};
    return {
      hidden_sections: Array.isArray(s.hidden_sections) ? s.hidden_sections : [],
      shown_sections: Array.isArray(s.shown_sections) ? s.shown_sections : [],
      hidden_fields: Array.isArray(s.hidden_fields) ? s.hidden_fields : [],
      shown_fields: Array.isArray(s.shown_fields) ? s.shown_fields : [],
      expanded_sections: Array.isArray(s.expanded_sections) ? s.expanded_sections : [],
      collapsed_sections: Array.isArray(s.collapsed_sections) ? s.collapsed_sections : [],
    };
  }

  function setSavedTabStateLocal(doctype, tabKey, state) {
    if (!window.fwp_ui.prefs.form_tab_states) window.fwp_ui.prefs.form_tab_states = {};
    const key = getStateKey(doctype, tabKey);
    const hasAny = Object.values(state).some((arr) => Array.isArray(arr) && arr.length > 0);
    if (hasAny) window.fwp_ui.prefs.form_tab_states[key] = state;
    else delete window.fwp_ui.prefs.form_tab_states[key];
  }

  function isSectionDefaultHidden(secEl) {
    if (!secEl) return false;
    const fn = secEl.getAttribute("data-fieldname") || "";
    if (FWP_DEFAULT_HIDDEN_SECTIONS.has(fn)) return true;
    if (secEl.classList.contains("fwp-discount-section")) return true;
    if (isSectionCollapsible(secEl)) return true;
    return false;
  }

  // Reorder Additional Discount (when shown) ABOVE Taxes & classic Totals order:
  // Items -> Subtotal -> Additional Discount -> Taxes -> Round Off -> Grand Total -> Amount in Words
  function reorderTotalsSection(frm) {
    if (!window.fwp_ui.prefs.simple_mode || !frm || !frm.$wrapper) return;
    const root = frm.$wrapper[0];

    // Tag Additional Discount section & position it cleanly ABOVE Taxes and Charges
    // (visibility is controlled by per-user More Fields state; hidden by default!)
    const discCtrl =
      root.querySelector('.frappe-control[data-fieldname="discount_amount"]') ||
      root.querySelector('.frappe-control[data-fieldname="additional_discount_percentage"]');
    const discSec = discCtrl && !isInGrid(discCtrl) ? discCtrl.closest(".form-section") : null;
    if (discSec) {
      discSec.classList.add("fwp-discount-section");
      const taxesSec = root.querySelector('.form-section[data-fieldname="taxes_section"]');
      if (taxesSec && taxesSec.parentElement === discSec.parentElement && discSec !== taxesSec && taxesSec.previousElementSibling !== discSec) {
        taxesSec.insertAdjacentElement("beforebegin", discSec);
      }
    }

    // Classic Totals order inside Totals column: Taxes -> Round Off -> Grand Total / Rounded Total -> Amount in Words
    const gtEl = root.querySelector('.frappe-control[data-fieldname="grand_total"]');
    if (!gtEl || !gtEl.parentElement || isInGrid(gtEl)) return;
    const parent = gtEl.parentElement;
    const taxEl = root.querySelector('.frappe-control[data-fieldname="total_taxes_and_charges"]');
    const raEl = root.querySelector('.frappe-control[data-fieldname="rounding_adjustment"]');
    if (raEl && raEl.parentElement === parent && gtEl.previousElementSibling !== raEl) {
      gtEl.insertAdjacentElement("beforebegin", raEl);
    }
    if (taxEl && taxEl.parentElement === parent) {
      const taxAnchor = raEl && raEl.parentElement === parent ? raEl : gtEl;
      if (taxAnchor.previousElementSibling !== taxEl) taxAnchor.insertAdjacentElement("beforebegin", taxEl);
    }
    const iwEl = root.querySelector('.frappe-control[data-fieldname="in_words"]');
    if (iwEl && iwEl.parentElement === parent) {
      const rtEl = root.querySelector('.frappe-control[data-fieldname="rounded_total"]');
      const anchor = rtEl && rtEl.parentElement === parent ? rtEl : gtEl;
      if (anchor.nextElementSibling !== iwEl) anchor.insertAdjacentElement("afterend", iwEl);
    }
  }

  function findSectionObj(frm, fieldname) {
    if (!frm || !frm.layout || !Array.isArray(frm.layout.sections)) return null;
    return frm.layout.sections.find((s) => s.df && s.df.fieldname === fieldname) || null;
  }

  function setSectionCollapsed(frm, secEl, collapsed) {
    const fn = secEl.getAttribute("data-fieldname");
    const sObj = fn ? findSectionObj(frm, fn) : null;
    if (sObj && typeof sObj.collapse === "function") {
      sObj.collapse(collapsed);
      sObj.expanded_by_user = !collapsed;
    } else {
      secEl.classList.toggle("collapsed", collapsed);
      const sHead = secEl.querySelector(".section-head");
      if (sHead) sHead.classList.toggle("collapsed", collapsed);
      const sBody = secEl.querySelector(".section-body");
      if (sBody) sBody.classList.toggle("hide", collapsed);
    }
  }

  // Apply per-user, per-form, per-tab field/section visibility AND last open/closed section states
  function applyMoreFieldsPrefs(frm) {
    if (!window.fwp_ui.prefs.simple_mode || !frm || !frm.$wrapper) return;
    const { tabKey, pane, root } = getActiveTabInfo(frm);
    const state = getSavedTabState(frm.doctype, tabKey);
    const emptyReqd = getEmptyReqdSet(frm);
    const hiddenSec = new Set(state.hidden_sections);
    const shownSec = new Set(state.shown_sections);
    const hiddenFld = new Set(state.hidden_fields);
    const shownFld = new Set(state.shown_fields);
    const expandedSec = new Set(state.expanded_sections);
    const collapsedSec = new Set(state.collapsed_sections);

    // Clear old hides inside this tab + global timeline/bars
    pane.querySelectorAll(".fwp-opt-hidden").forEach((el) => el.classList.remove("fwp-opt-hidden"));
    root.querySelectorAll(".fwp-progressive-bars").forEach((el) => el.remove());
    root.querySelectorAll(".fwp-hidden-section").forEach((el) => el.classList.remove("fwp-hidden-section"));

    // 1. Sections inside active tab (skip sections nested inside child grid row editors!)
    const activeTabSections = [];
    let visibleSecCount = 0;
    const isPrimaryTab = tabKey === "details" || tabKey === "__default__" || tabKey === "main" || tabKey.includes("detail");
    pane.querySelectorAll(".form-section[data-fieldname]").forEach((secEl) => {
      if (isInGrid(secEl)) return;
      const fn = secEl.getAttribute("data-fieldname");
      if (!fn) return;
      activeTabSections.push({ secEl, fn });
      const hasEmptyReqdChild = Array.from(secEl.querySelectorAll(".frappe-control[data-fieldname]")).some(
        (c) => !isInGrid(c) && emptyReqd.has(c.getAttribute("data-fieldname"))
      );
      let shouldHide = isSectionDefaultHidden(secEl);
      // Safety rule: ALWAYS keep Company Address & Contact section visible!
      if (frm.doctype === "Company" && fn === "company_info") shouldHide = false;
      if (shownSec.has(fn)) shouldHide = false;
      if (hiddenSec.has(fn)) shouldHide = true;
      if (hasEmptyReqdChild) shouldHide = false; // Safety rule: never hide section with empty mandatory field!
      if (shouldHide) {
        secEl.classList.add("fwp-opt-hidden");
      } else {
        const hasVisibleCtrl =
          !secEl.classList.contains("empty-section") &&
          !secEl.classList.contains("hide-control") &&
          Array.from(secEl.querySelectorAll(".frappe-control[data-fieldname]")).some(
            (c) => !isInGrid(c) && !c.classList.contains("hide-control") && !c.classList.contains("fwp-opt-hidden")
          );
        if (hasVisibleCtrl) visibleSecCount++;
        // Restore user's last expanded/collapsed state
        if (expandedSec.has(fn)) {
          setSectionCollapsed(frm, secEl, false);
        } else if (collapsedSec.has(fn)) {
          setSectionCollapsed(frm, secEl, true);
        } else if (shownSec.has(fn) && isSectionCollapsible(secEl)) {
          // If user explicitly ticked a collapsible section (like Additional Discount) in More Fields, open it!
          setSectionCollapsed(frm, secEl, false);
        }
      }
    });
    // Anti-blank-tab safety net: on secondary tabs (More Info, Payments, etc.), never leave 100% of real sections hidden by default!
    if (!isPrimaryTab && visibleSecCount === 0 && activeTabSections.length > 0 && state.hidden_sections.length === 0) {
      activeTabSections.forEach(({ secEl }) => {
        if (secEl.classList.contains("empty-section")) return;
        secEl.classList.remove("fwp-opt-hidden");
        if (isSectionCollapsible(secEl)) setSectionCollapsed(frm, secEl, false);
      });
    }

    // 2. Individual fields inside active tab (NEVER hide controls inside child tables/grids!)
    pane.querySelectorAll(".frappe-control[data-fieldname]").forEach((ctrl) => {
      if (isInGrid(ctrl)) return;
      const fn = ctrl.getAttribute("data-fieldname");
      if (!fn) return;
      let shouldHide = FWP_DEFAULT_HIDDEN_FIELDS.has(fn);
      if (shownFld.has(fn)) shouldHide = false;
      if (hiddenFld.has(fn)) shouldHide = true;
      if (emptyReqd.has(fn)) shouldHide = false; // Safety rule: never hide empty required field!
      if (shouldHide) ctrl.classList.add("fwp-opt-hidden");
    });

    // 3. UI extras: table download button & comments/activity timeline (footer is a sibling of .form-page!)
    const dlBtns = pane.querySelectorAll(".grid-download");
    const hideDl = hiddenFld.has("__table_download") || !shownFld.has("__table_download");
    dlBtns.forEach((b) => b.classList.toggle("fwp-opt-hidden", hideDl));

    const timelineEls = root.querySelectorAll(".form-footer .comment-box, .form-footer .new-timeline, .form-page .comment-box, .form-page .new-timeline");
    const hideTimeline = hiddenFld.has("__comments_activity") || !shownFld.has("__comments_activity");
    timelineEls.forEach((t) => t.classList.toggle("fwp-opt-hidden", hideTimeline));
  }

  // Persist user's manual expand/collapse clicks on ANY collapsible section head per user + form + tab
  const _secSaveTimers = {};
  function attachSectionMemory(frm) {
    if (!window.fwp_ui.prefs.simple_mode || !frm || !frm.$wrapper) return;
    const root = frm.$wrapper[0];
    if (root.dataset.fwpSecMemBound === "1") return;
    root.dataset.fwpSecMemBound = "1";
    root.addEventListener("click", (e) => {
      if (!window.fwp_ui.prefs.simple_mode) return;
      const head = e.target && e.target.closest && e.target.closest(".form-section .section-head.collapsible");
      if (!head || isInGrid(head)) return;
      const secEl = head.closest(".form-section[data-fieldname]");
      if (!secEl) return;
      const fn = secEl.getAttribute("data-fieldname");
      if (!fn) return;
      const { tabKey } = getActiveTabInfo(frm);
      const timerKey = `${frm.doctype}::${tabKey}::${fn}`;
      clearTimeout(_secSaveTimers[timerKey]);
      _secSaveTimers[timerKey] = setTimeout(() => {
        const body = secEl.querySelector(".section-body");
        const isCollapsed = body ? body.classList.contains("hide") : head.classList.contains("collapsed");
        const state = getSavedTabState(frm.doctype, tabKey);
        const exp = new Set(state.expanded_sections);
        const col = new Set(state.collapsed_sections);
        if (isCollapsed) {
          col.add(fn);
          exp.delete(fn);
        } else {
          exp.add(fn);
          col.delete(fn);
        }
        state.expanded_sections = Array.from(exp);
        state.collapsed_sections = Array.from(col);
        setSavedTabStateLocal(frm.doctype, tabKey, state);
        frappe.call({
          method: "fwp_simple_ui.api.save_form_tab_state",
          args: { doctype: frm.doctype, tab_key: tabKey, state_json: JSON.stringify(state) },
        });
      }, 180);
    });
  }

  // Listen to Bootstrap shown.bs.tab (Frappe layout.js calls stopImmediatePropagation on click!)
  function attachTabSwitchHook(frm) {
    if (!window.fwp_ui.prefs.simple_mode || !frm || !frm.$wrapper) return;
    const root = frm.$wrapper[0];
    if (root.dataset.fwpTabHookBound === "1") return;
    root.dataset.fwpTabHookBound = "1";
    $(root).on("shown.bs.tab", ".form-tabs-list .nav-link", () => {
      setTimeout(() => {
        reorderTotalsSection(frm);
        applyMoreFieldsPrefs(frm);
        injectCompactFormToggle(frm);
      }, 40);
    });
  }

  function discoverTabChecklist(frm) {
    const { tabKey, tabLabel, pane, root } = getActiveTabInfo(frm);
    const metaMap = getFormMetaMap(frm);
    const emptyReqd = getEmptyReqdSet(frm);
    const state = getSavedTabState(frm.doctype, tabKey);
    const hiddenSec = new Set(state.hidden_sections);
    const shownSec = new Set(state.shown_sections);
    const hiddenFld = new Set(state.hidden_fields);
    const shownFld = new Set(state.shown_fields);

    const sections = [];
    const seenSec = new Set();
    pane.querySelectorAll(".form-section[data-fieldname]").forEach((secEl) => {
      if (isInGrid(secEl)) return;
      const fn = secEl.getAttribute("data-fieldname");
      if (!fn || seenSec.has(fn) || secEl.classList.contains("hide-control")) return;
      const meta = metaMap[fn];
      const lbl = niceLabel(fn, meta, secEl);
      if (!lbl || lbl.toLowerCase().startsWith("section break")) {
        // Unnamed layout wrapper — skip unless it's a collapsible or discount section
        if (!isSectionDefaultHidden(secEl)) return;
      }
      const hasEmptyReqdChild = Array.from(secEl.querySelectorAll(".frappe-control[data-fieldname]")).some(
        (c) => !isInGrid(c) && emptyReqd.has(c.getAttribute("data-fieldname"))
      );
      if (hasEmptyReqdChild) return; // Never let user hide an empty required field's section
      seenSec.add(fn);
      const defHidden = isSectionDefaultHidden(secEl);
      let checked = !defHidden;
      if (shownSec.has(fn)) checked = true;
      if (hiddenSec.has(fn)) checked = false;
      sections.push({
        id: fn,
        label: secEl.classList.contains("fwp-discount-section") ? "Additional Discount" : lbl,
        defaultHidden: defHidden,
        checked,
        isCollapsible: isSectionCollapsible(secEl),
      });
    });

    const fields = [];
    const seenFld = new Set();
    pane.querySelectorAll(".frappe-control[data-fieldname]").forEach((ctrl) => {
      if (isInGrid(ctrl)) return;
      const fn = ctrl.getAttribute("data-fieldname");
      if (!fn || seenFld.has(fn) || ctrl.classList.contains("hide-control")) return;
      const meta = metaMap[fn];
      if (meta && FWP_SKIP_FIELD_TYPES.has(meta.fieldtype)) return;
      if (emptyReqd.has(fn)) return; // Never let user hide an empty mandatory field
      const lbl = niceLabel(fn, meta, ctrl);
      if (!lbl) return;
      seenFld.add(fn);
      const defHidden = FWP_DEFAULT_HIDDEN_FIELDS.has(fn);
      let checked = !defHidden;
      if (shownFld.has(fn)) checked = true;
      if (hiddenFld.has(fn)) checked = false;
      fields.push({ id: fn, label: lbl, defaultHidden: defHidden, checked });
    });

    const extras = [];
    if (pane.querySelector(".grid-download")) {
      extras.push({
        id: "__table_download",
        label: "Table Download Button",
        defaultHidden: true,
        checked: shownFld.has("__table_download") && !hiddenFld.has("__table_download"),
      });
    }
    if (root.querySelector(".form-footer .comment-box, .form-footer .new-timeline, .form-page .comment-box, .form-page .new-timeline")) {
      extras.push({
        id: "__comments_activity",
        label: "Comments & Activity Timeline",
        defaultHidden: true,
        checked: shownFld.has("__comments_activity") && !hiddenFld.has("__comments_activity"),
      });
    }

    return { tabKey, tabLabel, sections, fields, extras };
  }

  // Open dynamic per-form, per-tab "More Fields" checklist dialog (Select All + Reset to Default + sticky per-user save!)
  function openMoreFieldsDialog(frm) {
    const info = discoverTabChecklist(frm);
    const allItems = [...info.sections, ...info.fields, ...info.extras];
    const allChecked = allItems.length > 0 && allItems.every((i) => i.checked);
    const tabTitle = info.tabKey === "__main__" ? frm.doctype : `${frm.doctype} — ${info.tabLabel} tab`;
    const dlg = new frappe.ui.Dialog({ title: `More Fields — ${tabTitle}`, size: "large" });

    const renderGroup = (title, items, kind) =>
      items.length
        ? `<div class="fwp-mf-group-title">${esc(title)}</div>
           <div class="fwp-mf-grid">
             ${items
               .map(
                 (o) => `
               <label class="fwp-mf-item">
                 <input type="checkbox" class="fwp-mf-chk" data-kind="${kind}" data-def-hidden="${o.defaultHidden ? "1" : "0"}" data-collapsible="${o.isCollapsible ? "1" : "0"}" value="${esc(o.id)}" ${o.checked ? "checked" : ""} />
                 <span>${esc(o.label)}</span>
               </label>`
               )
               .join("")}
           </div>`
        : "";

    dlg.$body.html(`
      <div class="fwp-mf-selectall">
        <label style="display:flex;align-items:center;gap:8px;margin:0;cursor:pointer;">
          <input type="checkbox" id="fwp-mf-all" ${allChecked ? "checked" : ""} />
          <span>Select All on This Tab</span>
        </label>
        <button type="button" class="btn btn-xs btn-default" id="fwp-mf-reset">Reset to Default</button>
      </div>
      ${
        allItems.length
          ? renderGroup("Sections", info.sections, "section") +
            renderGroup("Fields", info.fields, "field") +
            renderGroup("Extras", info.extras, "field")
          : `<div style="padding:14px;color:#4b7496;">No optional fields on this tab.</div>`
      }
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:16px;padding-top:12px;border-top:1px solid #d8ecfa;">
        <button type="button" class="btn btn-sm btn-default" id="fwp-mf-cancel">Cancel</button>
        <button type="button" class="btn btn-sm btn-primary" id="fwp-mf-save">Apply &amp; Save</button>
      </div>
    `);

    const syncAllChk = () => {
      const chks = Array.from(dlg.$body[0].querySelectorAll(".fwp-mf-chk"));
      dlg.$body.find("#fwp-mf-all").prop("checked", chks.length > 0 && chks.every((c) => c.checked));
    };

    dlg.$body.find("#fwp-mf-all").on("change", function () {
      const val = $(this).is(":checked");
      dlg.$body.find(".fwp-mf-chk").prop("checked", val);
    });
    dlg.$body.find(".fwp-mf-chk").on("change", syncAllChk);

    dlg.$body.find("#fwp-mf-reset").on("click", async () => {
      await frappe.call({
        method: "fwp_simple_ui.api.reset_form_tab_state",
        args: { doctype: frm.doctype, tab_key: info.tabKey },
      });
      setSavedTabStateLocal(frm.doctype, info.tabKey, {
        hidden_sections: [],
        shown_sections: [],
        hidden_fields: [],
        shown_fields: [],
        expanded_sections: [],
        collapsed_sections: [],
      });
      applyMoreFieldsPrefs(frm);
      injectCompactFormToggle(frm);
      dlg.hide();
    });

    dlg.$body.find("#fwp-mf-cancel").on("click", () => dlg.hide());

    dlg.$body.find("#fwp-mf-save").on("click", async () => {
      const prev = getSavedTabState(frm.doctype, info.tabKey);
      const hiddenSec = [];
      const shownSec = [];
      const hiddenFld = [];
      const shownFld = [];
      const expSec = new Set(prev.expanded_sections);
      const colSec = new Set(prev.collapsed_sections);

      dlg.$body[0].querySelectorAll(".fwp-mf-chk").forEach((chk) => {
        const id = chk.value;
        const kind = chk.getAttribute("data-kind");
        const defHidden = chk.getAttribute("data-def-hidden") === "1";
        const isCollapsible = chk.getAttribute("data-collapsible") === "1";
        if (chk.checked && defHidden) {
          if (kind === "section") {
            shownSec.push(id);
            if (isCollapsible) {
              expSec.add(id);
              colSec.delete(id);
            }
          } else {
            shownFld.push(id);
          }
        } else if (!chk.checked && !defHidden) {
          if (kind === "section") hiddenSec.push(id);
          else hiddenFld.push(id);
        }
      });

      const nextState = {
        hidden_sections: hiddenSec,
        shown_sections: shownSec,
        hidden_fields: hiddenFld,
        shown_fields: shownFld,
        expanded_sections: Array.from(expSec),
        collapsed_sections: Array.from(colSec),
      };

      await frappe.call({
        method: "fwp_simple_ui.api.save_form_tab_state",
        args: { doctype: frm.doctype, tab_key: info.tabKey, state_json: JSON.stringify(nextState) },
      });
      setSavedTabStateLocal(frm.doctype, info.tabKey, nextState);
      applyMoreFieldsPrefs(frm);
      injectCompactFormToggle(frm);
      dlg.hide();
    });

    dlg.show();
  }

  // Inject "More Fields" checklist button INSIDE the form card, right below the tabs bar at the top-right corner!
  function injectCompactFormToggle(frm) {
    if (!window.fwp_ui.prefs.simple_mode || !frm || !frm.$wrapper) return;
    // Clean up any button previously placed in the global top page toolbar
    if (frm.page && frm.page.wrapper) {
      frm.page.wrapper[0].querySelectorAll(".page-actions .fwp-form-compact-btn").forEach((el) => el.remove());
    }
    const { tabKey, tabLabel, layout } = getActiveTabInfo(frm);
    if (!layout) return;

    let bar = layout.querySelector(".fwp-form-more-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "fwp-form-more-bar";
      const tabsList = layout.querySelector(".form-tabs-list");
      if (tabsList && tabsList.parentElement) {
        tabsList.insertAdjacentElement("afterend", bar);
      } else {
        layout.insertBefore(bar, layout.firstElementChild);
      }
    }

    let btn = bar.querySelector(".fwp-form-compact-btn");
    const st = getSavedTabState(frm.doctype, tabKey);
    const customCnt =
      st.shown_sections.length + st.hidden_sections.length + st.shown_fields.length + st.hidden_fields.length;
    if (!btn) {
      btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fwp-form-compact-btn";
      btn.addEventListener("click", () => openMoreFieldsDialog(frm));
      bar.appendChild(btn);
    }
    btn.title = tabKey === "__main__" ? `Customize fields for ${frm.doctype}` : `Customize fields for ${tabLabel} tab`;
    btn.textContent = customCnt ? `More Fields (${customCnt})` : "More Fields";
  }

  // SAFE Link Dropdown Enhancement: promote "+ Create a new <Master>" to index 0
  // in the DATA LIST *before* Awesomplete renders <ul>/suggestions — NEVER reorder DOM <li>!
  // (Reordering DOM nodes breaks Awesomplete's siblingIndex -> wrong record / blank field bug!)
  function installSafeLinkCreateTop() {
    if (!window.frappe || !frappe.ui || !frappe.ui.form || !frappe.ui.form.ControlLink) return;
    const proto = frappe.ui.form.ControlLink.prototype;
    if (proto._fwpCreateTopWrapped) return;
    proto._fwpCreateTopWrapped = true;
    const origSetup = proto.setup_awesomeplete;
    proto.setup_awesomeplete = function () {
      const ret = origSetup.apply(this, arguments);
      const ac = this.awesomplete;
      if (ac && !ac._fwpListPatched) {
        ac._fwpListPatched = true;
        const origEvaluate = ac.evaluate.bind(ac);
        ac.evaluate = function () {
          if (window.fwp_ui && window.fwp_ui.prefs && window.fwp_ui.prefs.simple_mode && Array.isArray(this._list)) {
            const idx = this._list.findIndex(
              (it) => it && it.value === "create_new__link_option"
            );
            if (idx > 0) {
              const copy = this._list.slice();
              const [createItem] = copy.splice(idx, 1);
              // Clone object so Frappe's select handler never mutates cached entries
              const cleanCreate = Object.assign({}, createItem, {
                html: `<div class="fwp-link-create-top">${createItem.html || ""}</div>`,
              });
              copy.unshift(cleanCreate);
              this._list = copy;
            }
          }
          return origEvaluate();
        };
      }
      return ret;
    };
  }
  installSafeLinkCreateTop();

  // Track capture-phase Awesomplete state so Enter / Escape NEVER race with dropdown selection/closing!
  let _lastAcOpenOnKeydown = false;
  document.addEventListener(
    "keydown",
    (e) => {
      if (e.key === "Escape" || e.key === "Enter") {
        const tgt = e.target;
        const ownAc = tgt && tgt.closest && tgt.closest(".awesomplete");
        const ownUl = ownAc && ownAc.querySelector("ul:not([hidden])");
        _lastAcOpenOnKeydown = Boolean(ownUl || document.querySelector(".awesomplete > ul:not([hidden])"));
      }
    },
    true
  );

  // Fast Keyboard-First Entry (Enter -> next field, Esc/Alt+Backspace -> Back, F4/F6/F8/F9 quick entry)
  document.addEventListener("keydown", (e) => {
    if (!window.fwp_ui.prefs.simple_mode) return;
    const tgt = e.target;
    const tag = ((tgt && tgt.tagName) || "").toLowerCase();
    const isContentEditable = Boolean(tgt && tgt.closest && tgt.closest('[contenteditable="true"]'));
    const isInput = tag === "input" || tag === "textarea" || tag === "select" || isContentEditable;

    // Escape: NEVER navigate away if typing, inside child grid editor, or closing modal/freeze/dropdown/datepicker!
    if (e.key === "Escape") {
      if (isInput || e.defaultPrevented || _lastAcOpenOnKeydown) return;
      const busyUi = document.querySelector(
        ".modal.show, .modal-open, .grid-row-open, #freeze, .dropdown-menu.show, .datepicker.active, .popover.show, .awesomplete > ul:not([hidden])"
      );
      if (!busyUi && !window.cur_dialog && window.history.length > 1) {
        e.preventDefault();
        window.history.back();
      }
      return;
    }

    // Backspace goes back ONLY when NOT editing text (or with Alt+Backspace anytime)
    if (e.key === "Backspace" && (e.altKey || !isInput)) {
      if (tgt && tgt.closest && tgt.closest(".grid-row-open")) return;
      e.preventDefault();
      if (window.history.length > 1) window.history.back();
      else frappe.set_route("fwp-home");
      return;
    }

    // Enter advances to next visible editable field inside forms (skip textarea, grids, search/barcode & open autocomplete!)
    if (e.key === "Enter" && !e.shiftKey && !e.ctrlKey && !e.altKey && (tag === "input" || tag === "select")) {
      if (e.defaultPrevented || _lastAcOpenOnKeydown) return;
      const inForm = tgt.closest && tgt.closest(".form-page");
      const inGridOrSearch = tgt.closest && tgt.closest(".form-grid, .grid-row-open, .fwp-toolbar, .search-bar, #navbar-search");
      const isBarcode = (tgt.getAttribute("data-fieldname") || "").toLowerCase().includes("barcode");
      if (inForm && !inGridOrSearch && !isBarcode && tgt.type !== "submit" && tgt.type !== "button") {
        const focusables = Array.from(
          inForm.querySelectorAll('input:not([type="hidden"]):not([disabled]):not([readonly]), select:not([disabled])')
        ).filter((el) => el.offsetParent !== null && !isInGrid(el));
        const idx = focusables.indexOf(tgt);
        if (idx >= 0 && idx + 1 < focusables.length) {
          e.preventDefault();
          focusables[idx + 1].focus();
        }
        return;
      }
    }

    if (e.ctrlKey || e.metaKey || e.altKey || isInput) return;
    // Note: Do NOT hijack browser F5 Refresh!
    const keyMap = {
      F4: () => frappe.new_doc("Journal Entry"),
      F6: () => frappe.new_doc("Payment Entry", { payment_type: "Receive" }),
      F8: () => frappe.new_doc("Sales Invoice"),
      F9: () => frappe.new_doc("Purchase Invoice"),
    };
    if (keyMap[e.key]) {
      e.preventDefault();
      keyMap[e.key]();
    }
  });

  function fwpSearchMatch(query, text) {
    const q = String(query || "").toLowerCase().replace(/-/g, " ").trim().replace(/\s+/g, " ");
    if (!q) return true;
    const hay = String(text || "").toLowerCase().replace(/-/g, " ");
    if (hay.includes(q) || hay.replace(/\s+/g, "").includes(q.replace(/\s+/g, ""))) return true;
    const aliases = {
      number: ["naming", "series", "sequence", "prefix"],
      numbering: ["naming", "series", "sequence", "number", "prefix"],
      series: ["naming", "numbering", "number"],
      bill: ["invoice"],
      party: ["customer", "supplier"],
      jv: ["journal"],
      po: ["purchase order"],
      so: ["sales order"],
      grn: ["purchase receipt"],
      dn: ["delivery note"],
      eway: ["e waybill", "ewaybill"],
      einvoice: ["e invoice", "einvoice"],
      salary: ["payroll"],
      staff: ["employee"],
      coa: ["account", "chart of accounts"],
      ledger: ["account", "general ledger"],
    };
    return q.split(" ").every((t) => {
      if (hay.includes(t)) return true;
      for (const [k, vs] of Object.entries(aliases)) {
        if (t === k || k.includes(t) || t.includes(k)) {
          if (vs.some((s) => hay.includes(s))) return true;
        }
      }
      return false;
    });
  }
  window.fwp_ui.searchMatch = fwpSearchMatch;

  window.fwp_ui.esc = esc;
  window.fwp_ui.fmtCurrency = fmtCurrency;
  window.fwp_ui.downloadCsv = downloadCsv;
  window.fwp_ui.applyMode = applyMode;
  window.fwp_ui.ensurePrefs = ensurePrefs;
  window.fwp_ui.isVisibleAtLevel = isVisibleAtLevel;
  window.fwp_ui.savePrefs = savePrefs;
  async function openOptionFinderModal() {
    const dlg = new frappe.ui.Dialog({ title: "Find Any Option (Where Is It?)", size: "large" });
    dlg.$body.html(`
      <div style="margin-bottom:10px;">
        <input type="text" class="form-control" id="fwp-finder-input" placeholder="Type any ERPNext form, master, report or setting (e.g. Journal Entry, GSTR-1, Budget)..." autocomplete="off" />
      </div>
      <div id="fwp-finder-results" style="max-height:390px;overflow-y:auto;"></div>
    `);
    const $res = dlg.$body.find("#fwp-finder-results");
    let seq = 0;

    async function doSearch(q) {
      const mySeq = ++seq;
      const r = await frappe.call({ method: "fwp_simple_ui.api.find_any_option", args: { query: q || "" } });
      if (mySeq !== seq) return;
      const items = r.message || [];
      if (!items.length) {
        $res.html(`<div style="padding:18px;text-align:center;color:#4b7496;">No matching option found.</div>`);
        return;
      }
      $res.html(
        items
          .map(
            (it, idx) => `
          <div class="fwp-finder-row fwp-clickable-row" data-idx="${idx}">
            <div style="min-width:0;flex:1;">
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                <span style="font-weight:700;color:#0c4a6e;">${esc(it.name)}</span>
                <span class="fwp-badge fwp-badge-${esc(it.level || "basic")}">${esc(it.kind)}</span>
                ${it.shortcut ? `<span class="fwp-badge">${esc(it.shortcut)}</span>` : ""}
              </div>
              <div style="font-size:12px;color:#4b7496;margin-top:2px;">${esc(it.path)}</div>
            </div>
            <button type="button" class="btn btn-xs btn-primary fwp-finder-open" data-idx="${idx}">Open</button>
          </div>`
          )
          .join("")
      );
      const openFinderItem = (idx) => {
        const it = items[Number(idx)];
        if (!it) return;
        dlg.hide();
        if (window.innerWidth <= 900) toggleSidebarHidden(true);
        const rt = it.route || "/app/fwp-home";
        if (Array.isArray(it.route_parts) && it.route_parts.length) {
          frappe.set_route(it.route_parts);
        } else if (rt.startsWith("/app/fwp-module?module=")) {
          window.fwp_ui._pendingModule = new URLSearchParams(rt.split("?")[1]).get("module");
          if (window.location.pathname === "/app/fwp-module") {
            window.history.pushState({}, "", rt);
            document.dispatchEvent(new CustomEvent("fwp-route-change"));
            renderAppSidebar();
          } else {
            frappe.set_route("fwp-module");
            setTimeout(() => {
              if (window.location.pathname === "/app/fwp-module") {
                window.history.replaceState({}, "", rt);
                document.dispatchEvent(new CustomEvent("fwp-route-change"));
                renderAppSidebar();
              }
            }, 60);
          }
        } else if (rt.startsWith("/app/") && !rt.includes("?")) {
          frappe.set_route(rt.slice(5).split("/").map((p) => { try { return decodeURIComponent(p); } catch (_) { return p; } }));
        } else {
          window.location.href = rt;
        }
      };
      $res.find(".fwp-finder-open").on("click", function (e) {
        e.stopPropagation();
        openFinderItem($(this).attr("data-idx"));
      });
      $res.find(".fwp-finder-row").on("click", function (e) {
        if ($(e.target).closest("button, a").length) return;
        openFinderItem($(this).attr("data-idx"));
      });
    }

    dlg.$body.find("#fwp-finder-input").on(
      "input",
      frappe.utils.debounce(function () {
        doSearch($(this).val());
      }, 180)
    );
    dlg.show();
    setTimeout(() => {
      const inp = dlg.$body.find("#fwp-finder-input")[0];
      if (inp) inp.focus();
    }, 150);
    doSearch("");
  }

  async function openAiSettingsModal() {
    let cfg = {};
    try {
      const r = await frappe.call({ method: "fwp_simple_ui.ai.get_ai_config" });
      cfg = r.message || {};
    } catch (e) {}
    if (!cfg.is_admin) {
      frappe.msgprint(__("Only Administrators can change AI Settings."));
      return;
    }
    const providers = cfg.providers || [];
    const dlg = new frappe.ui.Dialog({ title: "AI Assistant Settings", size: "medium" });
    dlg.$body.html(`
      <div style="display:flex;flex-direction:column;gap:12px;">
        <label style="display:flex;align-items:center;gap:8px;font-weight:700;color:#0c4a6e;cursor:pointer;margin:0;">
          <input type="checkbox" id="fwp-ai-enabled" ${cfg.enabled ? "checked" : ""} />
          <span>Enable AI Assistant</span>
        </label>
        <div>
          <label class="control-label">AI Provider</label>
          <select class="form-control" id="fwp-ai-provider">
            ${providers.map((p) => `<option value="${esc(p.id)}" data-model="${esc(p.default_model)}" data-url="${esc(p.base_url)}" ${p.id === cfg.provider ? "selected" : ""}>${esc(p.label)}</option>`).join("")}
          </select>
        </div>
        <div style="display:grid;grid-template-columns:1fr 120px;gap:10px;">
          <div>
            <label class="control-label">Model Name</label>
            <input type="text" class="form-control" id="fwp-ai-model" value="${esc(cfg.model || "")}" />
            <div id="fwp-ai-model-presets" style="display:flex;flex-wrap:wrap;gap:5px;margin-top:6px;"></div>
          </div>
          <div>
            <label class="control-label">Daily Limit</label>
            <input type="number" class="form-control" id="fwp-ai-limit" min="1" max="5000" value="${Number(cfg.daily_limit || 200)}" />
          </div>
        </div>
        <div id="fwp-ai-url-wrap">
          <label class="control-label">Server URL (for Ollama / custom endpoint)</label>
          <input type="text" class="form-control" id="fwp-ai-url" value="${esc(cfg.base_url || "")}" placeholder="http://127.0.0.1:11434/v1" />
        </div>
        <div id="fwp-ai-key-wrap">
          <label class="control-label">API Key ${cfg.has_api_key ? '<span class="fwp-badge" style="margin-left:6px;background:#dcfce7;color:#166534;">Saved &amp; Encrypted</span>' : ""}</label>
          <input type="password" class="form-control" id="fwp-ai-key" autocomplete="new-password" placeholder="${cfg.has_api_key ? "Leave blank to keep saved key" : "Paste your provider API key"}" />
          ${cfg.has_api_key ? `<label style="display:flex;align-items:center;gap:6px;font-size:12px;margin-top:4px;cursor:pointer;"><input type="checkbox" id="fwp-ai-clear-key" /> Clear saved key</label>` : ""}
        </div>
        <div id="fwp-ai-status" style="font-size:12.5px;color:#4b7496;"></div>
        <div style="display:flex;justify-content:space-between;gap:8px;padding-top:10px;border-top:1px solid #d8ecfa;">
          <button type="button" class="btn btn-sm btn-default" id="fwp-ai-test-btn">Test Connection</button>
          <div style="display:flex;gap:8px;">
            <button type="button" class="btn btn-sm btn-default" id="fwp-ai-cancel-btn">Close</button>
            <button type="button" class="btn btn-sm btn-primary" id="fwp-ai-save-btn">Save Settings</button>
          </div>
        </div>
      </div>
    `);

    const renderModelPresets = (provId) => {
      const pObj = providers.find((x) => x.id === provId) || {};
      const list = pObj.presets || [];
      const $wrap = dlg.$body.find("#fwp-ai-model-presets");
      if (!list.length) {
        $wrap.empty();
        return;
      }
      $wrap.html(
        list
          .map(
            (pr) =>
              `<button type="button" class="btn btn-xs btn-default fwp-ai-preset-btn" data-m="${esc(pr.id)}">${esc(pr.label)}</button>`
          )
          .join("")
      );
      $wrap.find(".fwp-ai-preset-btn").on("click", function () {
        dlg.$body.find("#fwp-ai-model").val($(this).attr("data-m"));
      });
    };
    const syncVisibility = () => {
      const prov = dlg.$body.find("#fwp-ai-provider").val();
      dlg.$body.find("#fwp-ai-key-wrap").toggle(prov !== "builtin_offline");
      dlg.$body.find("#fwp-ai-url-wrap").toggle(prov !== "builtin_offline");
      renderModelPresets(prov);
    };
    dlg.$body.find("#fwp-ai-provider").on("change", function () {
      const opt = this.options[this.selectedIndex];
      dlg.$body.find("#fwp-ai-model").val(opt.getAttribute("data-model") || "");
      dlg.$body.find("#fwp-ai-url").val(opt.getAttribute("data-url") || "");
      syncVisibility();
    });
    syncVisibility();

    const saveCurrent = async () => {
      const res = await frappe.call({
        method: "fwp_simple_ui.ai.save_ai_config",
        args: {
          enabled: dlg.$body.find("#fwp-ai-enabled").is(":checked") ? 1 : 0,
          provider: dlg.$body.find("#fwp-ai-provider").val(),
          model: dlg.$body.find("#fwp-ai-model").val(),
          base_url: dlg.$body.find("#fwp-ai-url").val(),
          api_key: dlg.$body.find("#fwp-ai-key").val(),
          daily_limit: dlg.$body.find("#fwp-ai-limit").val(),
          clear_api_key: dlg.$body.find("#fwp-ai-clear-key").is(":checked") ? 1 : 0,
        },
      });
      return res.message || {};
    };

    dlg.$body.find("#fwp-ai-test-btn").on("click", async () => {
      const $st = dlg.$body.find("#fwp-ai-status").css("color", "#0369a1").text("Saving & testing connection...");
      try {
        await saveCurrent();
        const tr = await frappe.call({ method: "fwp_simple_ui.ai.test_ai_connection" });
        const d = tr.message || {};
        if (d.ok) {
          $st.css("color", "#15803d").text(d.message || "Connected!");
        } else {
          $st.css("color", "#b91c1c").text(d.message || "Connection failed — please check key/URL and try again.");
        }
      } catch (e) {
        $st.css("color", "#b91c1c").text("Connection failed — please check key/URL and try again.");
      }
    });
    dlg.$body.find("#fwp-ai-save-btn").on("click", async () => {
      try {
        await saveCurrent();
        frappe.show_alert({ message: __("AI Settings saved."), indicator: "green" });
        dlg.hide();
      } catch (e) {}
    });
    dlg.$body.find("#fwp-ai-cancel-btn").on("click", () => dlg.hide());
    dlg.show();
  }

  let _aiActiveSession = null;

  const _sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function removeAgentPill() {
    $("#fwp-agent-pill").remove();
    $("#fwp-agent-cursor").remove();
    $(".fwp-agent-active-field").removeClass("fwp-agent-active-field");
    $(".fwp-agent-save-pulse").removeClass("fwp-agent-save-pulse");
  }

  function updateAgentPill(shortText, detailText, stateCls) {
    let $pill = $("#fwp-agent-pill");
    if (!$pill.length) {
      $pill = $(`
        <div id="fwp-agent-pill" title="Hover for live step • Click to open AI chat">
          <span class="fwp-agent-pill-dot"></span>
          <span class="fwp-agent-pill-short"></span>
          <span class="fwp-agent-pill-detail"></span>
          <button type="button" class="fwp-agent-pill-close" title="Hide">&times;</button>
        </div>
      `).appendTo("body");
      $pill.on("click", (e) => {
        if ($(e.target).closest(".fwp-agent-pill-close").length) return;
        if (_aiActiveSession) openAskAiModal(_aiActiveSession);
        else openAskAiModal();
      });
      $pill.find(".fwp-agent-pill-close").on("click", (e) => {
        e.stopPropagation();
        removeAgentPill();
      });
    }
    $pill.removeClass("is-done is-error").addClass(stateCls || "");
    $pill.find(".fwp-agent-pill-short").text(shortText || "AI working...");
    $pill.find(".fwp-agent-pill-detail").text(detailText || "");
  }

  function moveAgentCursorTo($el, label) {
    let $cur = $("#fwp-agent-cursor");
    if (!$cur.length) {
      $cur = $(`<div id="fwp-agent-cursor">AI</div>`).appendTo("body");
    }
    if (!$el || !$el.length) {
      $cur.removeClass("show");
      return;
    }
    const el = $el[0];
    if (el && el.scrollIntoView) {
      try { el.scrollIntoView({ behavior: "smooth", block: "center" }); } catch (_) {}
    }
    setTimeout(() => {
      const rect = el.getBoundingClientRect();
      if (!rect || (rect.width === 0 && rect.height === 0)) return;
      $cur.text(label || "AI").css({
        left: Math.max(8, Math.min(window.innerWidth - 95, rect.left + 8)) + "px",
        top: Math.max(46, rect.top - 26) + "px",
      }).addClass("show");
    }, 120);
  }

  async function waitForFrm(dt, targetName, isNew, timeoutMs = 9500) {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      const f = window.cur_frm;
      if (f && f.doctype === dt) {
        if (isNew && f.is_new && f.is_new()) {
          await _sleep(350);
          return f;
        }
        if (!isNew && (!targetName || f.docname === targetName)) {
          await _sleep(350);
          return f;
        }
      }
      await _sleep(120);
    }
    return null;
  }

  async function clickElementVisually($el, label, pauseMs = 460) {
    if (!$el || !$el.length) return false;
    $(".fwp-agent-click-pulse").removeClass("fwp-agent-click-pulse");
    $el.addClass("fwp-agent-click-pulse");
    moveAgentCursorTo($el, label || "Clicking...");
    await _sleep(pauseMs);
    $el.removeClass("fwp-agent-click-pulse");
    try {
      $el[0].click();
    } catch (_) {
      $el.trigger("click");
    }
    await _sleep(320);
    return true;
  }

  async function typeTextVisually($input, text) {
    if (!$input || !$input.length) return;
    const s = String(text || "");
    const stepMs = Math.max(12, Math.min(35, Math.floor(850 / Math.max(1, s.length))));
    $input.trigger("focus").val("");
    for (let i = 1; i <= s.length; i++) {
      $input.val(s.slice(0, i));
      if (i % 2 === 0 || i === s.length) await _sleep(stepMs);
    }
  }

  async function navigateLikeHumanToDoc(targetDt, isCreate, updateName, stepLabel) {
    const dtLow = targetDt.toLowerCase();
    // Map common DocTypes to preferred visible sidebar module for genuine menu-clicking walkthrough!
    const preferredMod = {
      item: "all_masters", customer: "sales", supplier: "purchase",
      "sales invoice": "sales", "sales order": "sales", quotation: "sales", "delivery note": "sales",
      "purchase invoice": "purchase", "purchase order": "purchase", "purchase receipt": "purchase",
      "payment entry": "cash_bank", "journal entry": "journal_direct",
      "stock entry": "stock", warehouse: "stock", lead: "crm", todo: "tools_mod",
    }[dtLow] || "";

    // Step 1: If Simple Business Mode sidebar is visible, visibly expand group & click the module!
    const $sidebar = $("#fwp-app-sidebar:visible");
    if ($sidebar.length && preferredMod) {
      let $modBtn = $sidebar.find(`.fwp-rail-btn[data-mid="${preferredMod}"], .fwp-rail-btn`).filter((_, el) => {
        const $el = $(el);
        if ($el.attr("data-mid") === preferredMod) return true;
        const txt = $el.text().trim().toLowerCase();
        if (preferredMod === "all_masters" && txt.includes("all masters")) return true;
        if (preferredMod === "sales" && txt === "sales") return true;
        if (preferredMod === "purchase" && txt === "purchase") return true;
        if (preferredMod === "stock" && txt.includes("stock")) return true;
        if (preferredMod === "cash_bank" && txt.includes("cash")) return true;
        if (preferredMod === "journal_direct" && txt.includes("journal")) return true;
        return false;
      }).first();
      if ($modBtn.length) {
        const $grp = $modBtn.closest(".fwp-rail-group");
        if ($grp.length && $grp.hasClass("is-collapsed")) {
          const $hdr = $grp.find(".fwp-rail-group-hdr").first();
          if ($hdr.length) await clickElementVisually($hdr, "Opening menu...", 380);
        }
        updateAgentPill(stepLabel, `Clicking menu: ${$modBtn.text().trim()}`, "");
        await clickElementVisually($modBtn, `Open ${$modBtn.text().trim()}`, 480);
        await _sleep(550);
      }
    }

    // Step 2: Check if a clickable link/row for targetDt is visible on screen — click it like a human!
    const $visibleLink = $(".fwp-clickable-row:visible, .fwp-link-card:visible, .fwp-card:visible, a.btn:visible").filter((_, el) => {
      const t = $(el).text().trim().toLowerCase();
      return t === dtLow || t.startsWith(dtLow + " ") || t.includes("\n" + dtLow);
    }).first();

    if ($visibleLink.length) {
      updateAgentPill(stepLabel, `Opening ${targetDt} list...`, "");
      await clickElementVisually($visibleLink, `Click ${targetDt}`, 480);
      await _sleep(650);
    } else {
      // Otherwise visibly type into the top search bar like a human before opening the List!
      const $navSearch = $("#navbar-search:visible").first();
      if ($navSearch.length) {
        updateAgentPill(stepLabel, `Searching: ${targetDt}...`, "");
        moveAgentCursorTo($navSearch, `Search: ${targetDt}`);
        $navSearch.addClass("fwp-agent-active-field");
        await typeTextVisually($navSearch, targetDt);
        await _sleep(450);
        $navSearch.removeClass("fwp-agent-active-field").val("").trigger("blur");
      }
      frappe.set_route("List", targetDt);
      await _sleep(750);
    }

    // Wait briefly for the real List view to show up on screen
    const listWaitStart = Date.now();
    while (Date.now() - listWaitStart < 4500) {
      const rt = frappe.get_route ? frappe.get_route() : [];
      if (rt && rt[0] === "List" && rt[1] === targetDt) break;
      await _sleep(120);
    }

    // Step 3: Click "+ Add <DocType>" on List View (or click existing record row to update!)
    if (isCreate) {
      await _sleep(350);
      const $addBtn = $(".page-actions:visible .primary-action:visible, button.primary-action:visible").filter((_, el) => {
        const t = $(el).text().trim().toLowerCase();
        return t.includes("add") || t.includes("new");
      }).first();
      if ($addBtn.length) {
        updateAgentPill(stepLabel, `Clicking: ${$addBtn.text().trim()}`, "");
        await clickElementVisually($addBtn, $addBtn.text().trim(), 520);
        await _sleep(450);
        // If ERPNext popped up a Quick Entry modal, visibly click "Edit Full Form" like a human!
        const $fullBtn = $(".modal:visible button:visible").filter((_, el) =>
          $(el).text().trim().toLowerCase().includes("edit full form")
        ).first();
        if ($fullBtn.length) {
          updateAgentPill(stepLabel, "Opening Full Form...", "");
          await clickElementVisually($fullBtn, "Edit Full Form", 450);
          await _sleep(350);
        }
      }
    } else if (updateName) {
      const $rowLink = $(`.list-row-container:visible a.ellipsis:visible`).filter((_, el) =>
        $(el).text().trim() === updateName
      ).first();
      if ($rowLink.length) {
        updateAgentPill(stepLabel, `Opening record: ${updateName}`, "");
        await clickElementVisually($rowLink, `Open ${updateName}`, 450);
      } else {
        frappe.set_route("Form", targetDt, updateName);
      }
    }
  }

  async function fillSingleFieldVisually(frm, fname, val) {
    const fObj = frm.fields_dict && frm.fields_dict[fname];
    if (!fObj || !frm.meta || !frm.meta.fields.some((df) => df.fieldname === fname)) return false;
    const df = fObj.df || {};
    if (df.hidden || df.read_only) return false;
    const $wrap = fObj.$wrapper && fObj.$wrapper.length ? fObj.$wrapper : null;
    if ($wrap) {
      $(".fwp-agent-active-field").removeClass("fwp-agent-active-field");
      $wrap.addClass("fwp-agent-active-field");
      moveAgentCursorTo($wrap, `Typing: ${df.label || fname}`);
      await _sleep(260);
      const $txtInp = $wrap.find("input[type='text']:visible, textarea:visible").first();
      if ($txtInp.length && (df.fieldtype === "Data" || df.fieldtype === "Small Text" || df.fieldtype === "Text") && typeof val === "string") {
        await typeTextVisually($txtInp, val);
      }
    }
    try {
      await frm.set_value(fname, val);
    } catch (_) {}
    await _sleep(240);
    if ($wrap) $wrap.removeClass("fwp-agent-active-field");
    return true;
  }

  async function runActionsLiveInBrowser(session, actionsToRun, onPersist) {
    if (!actionsToRun || !actionsToRun.length) return;
    let defaults = {};
    try {
      const dr = await frappe.call({ method: "fwp_simple_ui.ai.get_agent_defaults" });
      defaults = dr.message || {};
    } catch (_) {}
    const blocked = new Set(defaults.blocked_doctypes || []);
    const total = actionsToRun.length;
    let doneCnt = 0;

    for (let i = 0; i < total; i++) {
      const a = actionsToRun[i];
      if (!a || a._status === "done" || a._status === "cancelled") continue;
      const stepNum = i + 1;
      const dt = String(a.doctype || "").trim();
      const atype = String(a.type || "").trim().toLowerCase();
      const isCreate = atype === "create_doc" || atype === "create_todo";
      const targetDt = atype === "create_todo" ? "ToDo" : dt;
      if (!targetDt || blocked.has(targetDt)) {
        a._status = "";
        a._error = `Blocked or invalid DocType: ${targetDt}`;
        updateAgentPill(`Step ${stepNum}/${total} blocked`, a._error, "is-error");
        if (onPersist) onPersist();
        continue;
      }

      a._status = "working";
      a._error = "";
      updateAgentPill(`AI Step ${stepNum}/${total}`, `Opening ${targetDt}: ${a.title}`, "");

      // 1. Check real permission first, then navigate STEP-BY-STEP LIKE A HUMAN (Menu → List → + Add → Full Form)!
      if (isCreate && frappe.model && frappe.model.can_create && !frappe.model.can_create(targetDt)) {
        a._status = "";
        a._error = `Your user role does not have permission to create ${targetDt}.`;
        updateAgentPill(`Step ${stepNum}/${total} blocked`, a._error, "is-error");
        if (onPersist) onPersist();
        continue;
      }
      try {
        // Close any leftover Quick Entry dialog cleanly before navigating
        if (window.cur_dialog && window.cur_dialog.hide && window.cur_dialog.is_quick_entry) {
          window.cur_dialog.hide();
        }
        if (atype === "set_setting") {
          const $navSearch = $("#navbar-search:visible").first();
          if ($navSearch.length) {
            updateAgentPill(`AI Step ${stepNum}/${total}`, `Searching setting: ${targetDt}...`, "");
            moveAgentCursorTo($navSearch, `Search: ${targetDt}`);
            await typeTextVisually($navSearch, targetDt);
            await _sleep(400);
            $navSearch.val("").trigger("blur");
          }
          frappe.set_route("Form", targetDt, targetDt);
        } else {
          await navigateLikeHumanToDoc(targetDt, isCreate, a.name, `AI Step ${stepNum}/${total}`);
        }
      } catch (e) {
        a._status = "";
        a._error = `Could not navigate to ${targetDt}.`;
        updateAgentPill(`Step ${stepNum}/${total} failed`, a._error, "is-error");
        if (onPersist) onPersist();
        continue;
      }

      // Check if form opened via human clicks; if not yet open, complete the final route safely
      let frm = await waitForFrm(targetDt, atype === "set_setting" ? targetDt : a.name, isCreate, 2800);
      if (!frm && isCreate) {
        try {
          if (window.cur_dialog && window.cur_dialog.hide && window.cur_dialog.is_quick_entry) {
            window.cur_dialog.hide();
          }
          await new Promise((resolve, reject) => {
            frappe.model.with_doctype(targetDt, () => {
              try {
                const newDoc = frappe.model.get_new_doc(targetDt);
                frappe.set_route("Form", targetDt, newDoc.name);
                resolve(newDoc);
              } catch (err) {
                reject(err);
              }
            });
          });
        } catch (_) {}
        frm = await waitForFrm(targetDt, a.name, true, 6500);
      } else if (!frm && !isCreate && a.name) {
        frappe.set_route("Form", targetDt, a.name);
        frm = await waitForFrm(targetDt, a.name, false, 6500);
      }
      if (!frm) {
        a._status = "";
        a._error = `Could not load ${targetDt} full form in time. Please try again.`;
        updateAgentPill(`Step ${stepNum}/${total} failed`, a._error, "is-error");
        if (onPersist) onPersist();
        continue;
      }

      // 2. Prepare safe fields + defaults (strictly Draft-only; never docstatus/passwords!)
      const rawFields = Object.assign({}, a.fields || {});
      for (const k of ["docstatus", "owner", "modified_by", "new_password", "__islocal"]) {
        delete rawFields[k];
      }
      if (isCreate) {
        if (frm.meta.fields.some((d) => d.fieldname === "company") && !rawFields.company && defaults.company) {
          rawFields.company = defaults.company;
        }
        if (targetDt === "Customer") {
          if (!rawFields.customer_type) rawFields.customer_type = "Company";
          if (!rawFields.customer_group && defaults.customer_group) rawFields.customer_group = defaults.customer_group;
          if (!rawFields.territory && defaults.territory) rawFields.territory = defaults.territory;
        } else if (targetDt === "Supplier") {
          if (!rawFields.supplier_group && defaults.supplier_group) rawFields.supplier_group = defaults.supplier_group;
        } else if (targetDt === "Item") {
          if (!rawFields.item_code && rawFields.item_name) rawFields.item_code = String(rawFields.item_name).slice(0, 100);
          if (!rawFields.item_group && defaults.item_group) rawFields.item_group = defaults.item_group;
          if (!rawFields.stock_uom) rawFields.stock_uom = defaults.stock_uom || "Nos";
        }
      }

      // 3. Fill every field visibly one by one like a human!
      const entries = Object.entries(rawFields);
      for (let fi = 0; fi < entries.length; fi++) {
        const [fname, val] = entries[fi];
        if (val === undefined || val === null || val === "") continue;
        updateAgentPill(
          `AI Step ${stepNum}/${total}`,
          `${targetDt} → Filling ${fname} (${fi + 1}/${entries.length})`,
          ""
        );
        await fillSingleFieldVisually(frm, fname, val);
      }

      // 4. Visually pulse Save button and save strictly as DRAFT (never auto-submit!)
      const $saveBtn = frm.page && frm.page.btn_primary && frm.page.btn_primary.length ? frm.page.btn_primary : $(".primary-action:visible").first();
      if ($saveBtn && $saveBtn.length) {
        $saveBtn.addClass("fwp-agent-save-pulse");
        moveAgentCursorTo($saveBtn, "Saving...");
      }
      updateAgentPill(`AI Step ${stepNum}/${total}`, `Saving ${targetDt}...`, "");
      await _sleep(450);

      let savedOk = false;
      try {
        const saveRes = await frm.save();
        if (saveRes !== false && (!isCreate || (frm.doc && frm.doc.name && !frm.is_new()))) {
          savedOk = true;
        }
      } catch (_) {
        savedOk = false;
      }
      if ($saveBtn && $saveBtn.length) $saveBtn.removeClass("fwp-agent-save-pulse");
      $(".fwp-agent-active-field").removeClass("fwp-agent-active-field");
      $("#fwp-agent-cursor").removeClass("show");

      if (savedOk) {
        doneCnt++;
        const recName = (frm.doc && frm.doc.name) || targetDt;
        const slug = targetDt.toLowerCase().replace(/[^a-z0-9]+/g, "-");
        a._status = "done";
        a._resultMsg = `${isCreate ? "Created" : "Updated"} ${targetDt}: ${recName}`;
        a._route = `/app/${slug}/${recName}`;
        a._route_parts = ["Form", targetDt, recName];
        updateAgentPill(`AI Step ${stepNum}/${total} Done`, a._resultMsg, doneCnt === total ? "is-done" : "");
        if (onPersist) onPersist();
        if (i < total - 1) await _sleep(750);
      } else {
        a._status = "";
        a._error = `Save paused on ${targetDt} — please check required fields shown on screen.`;
        updateAgentPill(`Step ${stepNum}/${total} paused`, a._error, "is-error");
        if (onPersist) onPersist();
        break;
      }
    }

    if (doneCnt > 0 && doneCnt === total) {
      updateAgentPill(`✓ Done (${doneCnt}/${total})`, "Click here to return to AI chat", "is-done");
    }
    $("#fwp-agent-cursor").removeClass("show");
  }

  async function openAskAiModal(resumeSession) {
    let cfg = (resumeSession && resumeSession.cfg) || {};
    if (!resumeSession) {
      try {
        const r = await frappe.call({ method: "fwp_simple_ui.ai.get_ai_config" });
        cfg = r.message || {};
      } catch (e) {}
    }

    const dlg = new frappe.ui.Dialog({ title: "Ask AI Assistant", size: "extra-large" });
    let activeAiTab = "chat";
    let showHistory = resumeSession ? resumeSession.showHistory : window.innerWidth > 720;
    let chatHistory = (resumeSession && resumeSession.chatHistory) || [];
    let currentChatId = (resumeSession && resumeSession.currentChatId) || "";
    let currentChatTitle = (resumeSession && resumeSession.currentChatTitle) || "";
    let liveThinkTimer = null;
    const defaultWelcome = () => ({
      role: "ai",
      text: cfg.enabled
        ? `Hello! Active mode: ${cfg.provider_label || "Smart Assistant"}.\nAsk business questions, attach bills/CSVs/PDFs (📎), OR ask me to do work — when you click Run Live, this window minimizes to the top pill so you can watch every step happen directly in ERPNext!`
        : "AI Assistant is currently OFF. An Administrator can turn it ON in AI Settings.",
      links: [],
      steps: [],
      actions: [],
    });
    let messages = (resumeSession && Array.isArray(resumeSession.messages) && resumeSession.messages.length)
      ? resumeSession.messages
      : [defaultWelcome()];
    let parsedBill = null;
    let pendingAttachment = null; // { name, mime, b64, text }
    let _aiBusy = false;
    let _draftText = "";

    const saveSessionSnapshot = () => {
      _aiActiveSession = {
        cfg,
        showHistory,
        chatHistory,
        currentChatId,
        currentChatTitle,
        messages,
      };
    };

    const stopThinkTimer = () => {
      if (liveThinkTimer) {
        clearInterval(liveThinkTimer);
        liveThinkTimer = null;
      }
    };
    const refreshChatList = () => {
      frappe.call({
        method: "fwp_simple_ui.ai.list_ai_chats",
        callback(r) {
          chatHistory = (r.message && r.message.chats) || [];
          const $list = dlg.$body.find("#fwp-ai-hist-list");
          if ($list.length) renderHistoryList($list);
        },
      });
    };
    const persistCurrentChat = () => {
      const hasUserMsg = messages.some((m) => m && m.role === "user");
      if (!hasUserMsg) return;
      saveSessionSnapshot();
      const toSave = messages.filter((m) => m && m.text !== "Thinking...");
      frappe.call({
        method: "fwp_simple_ui.ai.save_ai_chat",
        args: {
          chat_id: currentChatId || "",
          title: currentChatTitle || "",
          messages_json: JSON.stringify(toSave),
        },
        callback(r) {
          const d = r.message || {};
          if (d.id) currentChatId = d.id;
          if (d.title) currentChatTitle = d.title;
          if (Array.isArray(d.chats)) {
            chatHistory = d.chats;
            const $list = dlg.$body.find("#fwp-ai-hist-list");
            if ($list.length) renderHistoryList($list);
          }
          saveSessionSnapshot();
        },
      });
    };
    const renderHistoryList = ($list) => {
      if (!chatHistory.length) {
        $list.html(`<div style="font-size:11.5px;color:#4b7496;padding:8px 6px;text-align:center;">No saved chats yet.<br/>Ask anything to start!</div>`);
        return;
      }
      $list.html(
        chatHistory
          .map(
            (c) => `<div class="fwp-ai-hist-item ${c.id === currentChatId ? "active" : ""}" data-cid="${esc(c.id)}">
              <div class="fwp-ai-hist-item-main">
                <div class="fwp-ai-hist-title" title="${esc(c.title)}">${esc(c.title || "Chat")}</div>
                <div class="fwp-ai-hist-meta">${esc(c.updated_at || "")} &bull; ${Number(c.msg_count || 0)} msgs</div>
              </div>
              <button type="button" class="fwp-ai-hist-del" data-del-cid="${esc(c.id)}" title="Delete chat">&times;</button>
            </div>`
          )
          .join("")
      );
      $list.find(".fwp-ai-hist-item").on("click", function (e) {
        if ($(e.target).closest(".fwp-ai-hist-del").length) return;
        const cid = $(this).attr("data-cid");
        if (!cid || _aiBusy) return;
        frappe.call({
          method: "fwp_simple_ui.ai.get_ai_chat",
          args: { chat_id: cid },
          callback(r) {
            const d = r.message || {};
            currentChatId = d.id || cid;
            currentChatTitle = d.title || "";
            messages = Array.isArray(d.messages) && d.messages.length ? d.messages : [defaultWelcome()];
            // Reset any interrupted "working" status from a reloaded tab so user can retry cleanly
            messages.forEach((mm) => (mm.actions || []).forEach((aa) => { if (aa && aa._status === "working") aa._status = ""; }));
            pendingAttachment = null;
            _draftText = "";
            renderAi();
          },
        });
      });
      $list.find(".fwp-ai-hist-del").on("click", function (e) {
        e.stopPropagation();
        const cid = $(this).attr("data-del-cid");
        if (!cid) return;
        frappe.call({
          method: "fwp_simple_ui.ai.delete_ai_chat",
          args: { chat_id: cid },
          callback(r) {
            chatHistory = (r.message && r.message.chats) || [];
            if (currentChatId === cid) {
              currentChatId = "";
              currentChatTitle = "";
              messages = [defaultWelcome()];
            }
            renderAi();
          },
        });
      });
    };

    const runOneAction = async (m, a) => {
      a._status = "working";
      a._error = "";
      renderAi();
      try {
        const res = await frappe.call({
          method: "fwp_simple_ui.ai.execute_agent_action",
          args: { action_json: JSON.stringify(a) },
        });
        const d = res.message || {};
        if (d.ok) {
          a._status = "done";
          a._resultMsg = d.message;
          a._route = d.route;
          a._route_parts = d.route_parts;
          frappe.show_alert({ message: d.message || __("Done!"), indicator: "green" });
        } else {
          a._status = "";
          a._error = "Could not complete this step.";
        }
      } catch (e) {
        a._status = "";
        a._error = "Permission denied or invalid field value. Please check and try again.";
      }
      renderAi();
      persistCurrentChat();
    };

    const autoSizeInput = (el) => {
      if (!el) return;
      el.style.height = "auto";
      el.style.height = Math.min(Math.max(el.scrollHeight, 38), 160) + "px";
    };

    function renderAi() {
      const openLink = (it) => {
        dlg.hide();
        const rt = it.route || "/app/fwp-home";
        if (Array.isArray(it.route_parts) && it.route_parts.length) frappe.set_route(it.route_parts);
        else if (rt.startsWith("/app/") && !rt.includes("?")) {
          frappe.set_route(rt.slice(5).split("/").map((p) => { try { return decodeURIComponent(p); } catch (_) { return p; } }));
        } else window.location.href = rt;
      };

      const prevInp = dlg.$body.find("#fwp-ai-q-input")[0];
      if (prevInp && !_aiBusy) _draftText = prevInp.value || "";

      let bodyHtml = "";
      if (activeAiTab === "chat") {
        bodyHtml = `
          <div class="fwp-ai-chat-layout ${showHistory ? "" : "is-hist-hidden"}">
            <aside class="fwp-ai-hist-panel" id="fwp-ai-hist-panel">
              <button type="button" class="btn btn-sm btn-primary" id="fwp-ai-side-new" style="width:100%;font-weight:700;">+ New Chat</button>
              <div style="font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:0.04em;color:#0369a1;padding:0 4px;">Saved History</div>
              <div class="fwp-ai-hist-list" id="fwp-ai-hist-list"></div>
            </aside>
            <div class="fwp-ai-chat-main">
              <div class="fwp-ai-chips">
                <button type="button" class="fwp-ai-chip" data-q="Monthly summary">Monthly summary</button>
                <button type="button" class="fwp-ai-chip" data-q="Is mahine ki sale kitni hui?">This month sales</button>
                <button type="button" class="fwp-ai-chip" data-q="Sabse zyada udhar kis customer pe hai?">Top receivables</button>
                <button type="button" class="fwp-ai-chip" data-q="Create a reminder ToDo to follow up with customers tomorrow">Create Reminder</button>
                <button type="button" class="fwp-ai-chip" data-q="Document number setting kahan hai?">Document numbering</button>
              </div>
              <div class="fwp-ai-chat-box" id="fwp-ai-chat-box">
                ${messages
                  .map((m, mi) => {
                    if (m.text === "Thinking...") {
                      return `<div class="fwp-ai-msg is-ai" id="fwp-ai-thinking-msg">
                        <div class="fwp-ai-live-steps" id="fwp-ai-live-steps">
                          <div>&#9679; Step 1: Reading your request &amp; chat memory...</div>
                        </div>
                      </div>`;
                    }
                    const actList = m.actions || [];
                    const pendingCnt = actList.filter((a) => a._status !== "done" && a._status !== "cancelled").length;
                    return `
                  <div class="fwp-ai-msg ${m.role === "user" ? "is-user" : "is-ai"}">
                    ${m.attachmentName ? `<div style="font-size:11px;opacity:0.85;margin-bottom:4px;">&#128206; ${esc(m.attachmentName)}</div>` : ""}
                    <div class="fwp-ai-msg-txt">${esc(m.text).replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>").replace(/\n/g, "<br/>")}</div>
                    ${
                      actList.length
                        ? `<div class="fwp-ai-actions-wrap">
                            ${
                              pendingCnt >= 2
                                ? `<div class="fwp-ai-run-all-bar">
                                    <span style="font-size:11.5px;font-weight:700;color:#0c4a6e;">${pendingCnt} steps ready</span>
                                    <button type="button" class="btn btn-xs btn-primary fwp-ai-run-all" data-mi="${mi}" ${_aiBusy ? "disabled" : ""}>&#9654; Run All Live</button>
                                  </div>`
                                : ""
                            }
                            ${actList
                              .map((a, ai) => {
                                const fLines = Object.entries(a.fields || {})
                                  .slice(0, 6)
                                  .map(([k, v]) => `<span><strong>${esc(k)}:</strong> ${esc(typeof v === "object" ? JSON.stringify(v) : v)}</span>`)
                                  .join(" &bull; ");
                                const badge = `<span class="fwp-ai-step-badge">Step ${ai + 1}</span>`;
                                if (a._status === "done") {
                                  return `<div class="fwp-ai-action-card is-done">
                                    <div>${badge}<strong>&#10003; ${esc(a._resultMsg || a.title)}</strong></div>
                                    ${a._route ? `<button type="button" class="btn btn-xs btn-primary fwp-ai-act-open" data-mi="${mi}" data-ai="${ai}">Open</button>` : ""}
                                  </div>`;
                                }
                                if (a._status === "working") {
                                  return `<div class="fwp-ai-action-card is-working">
                                    <div>${badge}<strong>&#8987; Working live: ${esc(a.title)}...</strong></div>
                                  </div>`;
                                }
                                if (a._status === "cancelled") {
                                  return `<div class="fwp-ai-action-card is-cancel">${badge}Skipped: ${esc(a.title)}</div>`;
                                }
                                return `<div class="fwp-ai-action-card">
                                  <div style="font-weight:700;color:#0c4a6e;">${badge}${esc(a.title)} <span class="fwp-badge">${esc(a.doctype)}</span></div>
                                  ${fLines ? `<div class="fwp-ai-action-fields">${fLines}</div>` : ""}
                                  ${a._error ? `<div style="color:#b91c1c;font-size:12px;margin-top:4px;">${esc(a._error)}</div>` : ""}
                                  <div style="display:flex;gap:6px;margin-top:8px;">
                                    <button type="button" class="btn btn-xs btn-primary fwp-ai-act-run" data-mi="${mi}" data-ai="${ai}">&#9654; Run Live</button>
                                    <button type="button" class="btn btn-xs btn-default fwp-ai-act-skip" data-mi="${mi}" data-ai="${ai}">Cancel</button>
                                  </div>
                                </div>`;
                              })
                              .join("")}
                          </div>`
                        : ""
                    }
                    ${
                      (m.links || []).length
                        ? `<div class="fwp-ai-msg-links">${m.links.map((l, li) => `<button type="button" class="btn btn-xs btn-default fwp-ai-lnk-btn" data-mi="${mi}" data-li="${li}">${esc(l.name)}</button>`).join("")}</div>`
                        : ""
                    }
                  </div>`;
                  })
                  .join("")}
              </div>
              ${
                pendingAttachment
                  ? `<div class="fwp-ai-att-chip">
                      <span>&#128206; ${esc(pendingAttachment.name)}</span>
                      <button type="button" id="fwp-ai-att-rm" title="Remove attachment">&times;</button>
                    </div>`
                  : ""
              }
              <div class="fwp-ai-input-wrap">
                <input type="file" id="fwp-ai-chat-file" accept="image/*,application/pdf,.csv,.txt,.json" style="display:none;" />
                <button type="button" class="btn btn-default" id="fwp-ai-att-btn" title="Attach Bill, Photo, PDF, CSV or Text">&#128206;</button>
                <textarea class="form-control fwp-ai-textarea" id="fwp-ai-q-input" rows="1" placeholder="Ask or give multi-step task (Enter to send, Shift+Enter for new line)...">${esc(_draftText)}</textarea>
                <button type="button" class="btn btn-primary" id="fwp-ai-send-btn" ${_aiBusy ? "disabled" : ""}>Send</button>
              </div>
            </div>
          </div>
        `;
      } else if (activeAiTab === "summary") {
        bodyHtml = `<div id="fwp-ai-sum-body" style="padding:10px 4px;color:#0c4a6e;">Loading live business summary...</div>`;
      } else {
        bodyHtml = `
          <div style="padding:6px 2px;">
            <div style="font-size:13px;color:#4b7496;margin-bottom:10px;">
              Upload a supplier bill photo or PDF to prepare a <strong>Draft Purchase Invoice</strong> for review (never auto-submitted).
              ${cfg.provider === "builtin_offline" ? `<br/><strong style="color:#b45309;">Tip:</strong> Select Gemini, OpenAI, or Claude in <strong>AI Settings</strong> to enable bill photo reading.` : ""}
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:12px;">
              <input type="file" id="fwp-ai-bill-file" accept="image/*,application/pdf" class="form-control" style="max-width:340px;" />
              <button type="button" class="btn btn-sm btn-primary" id="fwp-ai-bill-scan">Read Bill</button>
            </div>
            <div id="fwp-ai-bill-preview"></div>
          </div>
        `;
      }

      dlg.$body.html(`
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid #d8ecfa;">
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <button type="button" class="btn btn-xs ${activeAiTab === "chat" ? "btn-primary" : "btn-default"} fwp-ai-tab" data-t="chat">Ask AI</button>
            <button type="button" class="btn btn-xs ${activeAiTab === "summary" ? "btn-primary" : "btn-default"} fwp-ai-tab" data-t="summary">Monthly Summary</button>
            <button type="button" class="btn btn-xs ${activeAiTab === "bill" ? "btn-primary" : "btn-default"} fwp-ai-tab" data-t="bill">Bill Photo → Draft</button>
          </div>
          <div style="display:flex;align-items:center;gap:6px;">
            <span class="fwp-badge" title="${esc(cfg.model || "")}">${esc(cfg.enabled ? (cfg.provider === "builtin_offline" ? "Offline AI ON" : (cfg.model || cfg.provider_label)) : "OFF")}</span>
            ${activeAiTab === "chat" ? `<button type="button" class="btn btn-xs btn-default" id="fwp-ai-hist-toggle" title="Show/Hide Chat History">&#9776; History</button>` : ""}
            ${activeAiTab === "chat" ? `<button type="button" class="btn btn-xs btn-default" id="fwp-ai-new-chat" title="Start a fresh conversation">+ New</button>` : ""}
            ${cfg.is_admin ? `<button type="button" class="btn btn-xs btn-default" id="fwp-ai-open-cfg">&#9881; Settings</button>` : ""}
          </div>
        </div>
        ${bodyHtml}
      `);

      dlg.$body.find(".fwp-ai-tab").on("click", function () {
        activeAiTab = $(this).attr("data-t");
        renderAi();
      });
      dlg.$body.find("#fwp-ai-open-cfg").on("click", () => {
        dlg.hide();
        openAiSettingsModal();
      });
      const startNewChat = () => {
        if (_aiBusy) return;
        currentChatId = "";
        currentChatTitle = "";
        pendingAttachment = null;
        _draftText = "";
        messages = [defaultWelcome()];
        renderAi();
      };
      dlg.$body.find("#fwp-ai-new-chat").on("click", startNewChat);
      dlg.$body.find("#fwp-ai-side-new").on("click", startNewChat);
      dlg.$body.find("#fwp-ai-hist-toggle").on("click", () => {
        showHistory = !showHistory;
        renderAi();
      });

      if (activeAiTab === "chat") {
        renderHistoryList(dlg.$body.find("#fwp-ai-hist-list"));
        const box = dlg.$body.find("#fwp-ai-chat-box")[0];
        if (box) box.scrollTop = box.scrollHeight;
        const qInp = dlg.$body.find("#fwp-ai-q-input")[0];
        autoSizeInput(qInp);
        dlg.$body.find("#fwp-ai-q-input").on("input", function () {
          _draftText = this.value || "";
          autoSizeInput(this);
        });
        const sendQuestion = async (text) => {
          const q = (text || "").trim();
          const att = pendingAttachment;
          if ((!q && !att) || _aiBusy) return;
          _aiBusy = true;
          _draftText = "";
          pendingAttachment = null;
          const historyPayload = messages
            .slice(1)
            .filter((m) => m && m.text && m.text !== "Thinking...")
            .slice(-8)
            .map((m) => ({ role: m.role, text: String(m.text || "").slice(0, 1500) }));
          messages.push({ role: "user", text: q || "(Attached file)", attachmentName: att ? att.name : "", links: [], steps: [], actions: [] });
          messages.push({ role: "ai", text: "Thinking...", links: [], steps: [], actions: [] });
          renderAi();
          const liveStages = [
            "&#10003; Step 1: Read your request &amp; chat memory",
            "&#9679; Step 2: Checking live ERPNext records" + (att ? ` &amp; ${esc(att.name)}` : "..."),
            "&#9679; Step 3: Preparing answer &amp; step-by-step action plan...",
          ];
          let stIdx = 1;
          stopThinkTimer();
          liveThinkTimer = setInterval(() => {
            const $ls = dlg.$body.find("#fwp-ai-live-steps");
            if (!$ls.length) return;
            stIdx = Math.min(stIdx + 1, liveStages.length);
            $ls.html(liveStages.slice(0, stIdx).map((s) => `<div>${s}</div>`).join(""));
          }, 1200);
          try {
            const res = await frappe.call({
              method: "fwp_simple_ui.ai.ask_ai",
              args: {
                question: q,
                attachment_name: att ? att.name : "",
                attachment_b64: att ? att.b64 : "",
                attachment_mime: att ? att.mime : "",
                attachment_text: att ? att.text : "",
                history_json: JSON.stringify(historyPayload),
              },
            });
            const d = res.message || {};
            messages[messages.length - 1] = {
              role: "ai",
              text: d.answer || "No reply.",
              links: d.links || [],
              steps: d.steps || [],
              actions: d.actions || [],
            };
          } catch (e) {
            messages[messages.length - 1] = {
              role: "ai",
              text: "Unable to get a reply right now. Check AI Settings.",
              links: [],
              steps: [],
              actions: [],
            };
          } finally {
            stopThinkTimer();
            _aiBusy = false;
          }
          renderAi();
          persistCurrentChat();
        };
        dlg.$body.find("#fwp-ai-att-btn").on("click", () => dlg.$body.find("#fwp-ai-chat-file").trigger("click"));
        dlg.$body.find("#fwp-ai-chat-file").on("change", function () {
          const f = this.files && this.files[0];
          if (!f) return;
          if (f.size > 8 * 1024 * 1024) {
            frappe.msgprint(__("File is too large (max 8 MB)."));
            return;
          }
          const isText = /\.(csv|txt|json)$/i.test(f.name) || (f.type && f.type.startsWith("text/"));
          const reader = new FileReader();
          reader.onload = () => {
            pendingAttachment = {
              name: f.name,
              mime: f.type || (isText ? "text/plain" : "application/octet-stream"),
              b64: isText ? "" : String(reader.result || ""),
              text: isText ? String(reader.result || "") : "",
            };
            renderAi();
          };
          if (isText) reader.readAsText(f);
          else reader.readAsDataURL(f);
        });
        dlg.$body.find("#fwp-ai-att-rm").on("click", () => {
          pendingAttachment = null;
          renderAi();
        });
        dlg.$body.find("#fwp-ai-send-btn").on("click", () => sendQuestion(dlg.$body.find("#fwp-ai-q-input").val()));
        dlg.$body.find("#fwp-ai-q-input").on("keydown", (e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendQuestion(e.currentTarget.value);
          }
        });
        dlg.$body.find(".fwp-ai-chip").on("click", function () {
          sendQuestion($(this).attr("data-q"));
        });
        dlg.$body.find(".fwp-ai-lnk-btn").on("click", function () {
          const m = messages[Number($(this).attr("data-mi"))];
          const l = m && m.links && m.links[Number($(this).attr("data-li"))];
          if (l) openLink(l);
        });
        dlg.$body.find(".fwp-ai-act-skip").on("click", function () {
          const m = messages[Number($(this).attr("data-mi"))];
          const a = m && m.actions && m.actions[Number($(this).attr("data-ai"))];
          if (a) {
            a._status = "cancelled";
            renderAi();
            persistCurrentChat();
          }
        });
        dlg.$body.find(".fwp-ai-act-open").on("click", function () {
          const m = messages[Number($(this).attr("data-mi"))];
          const a = m && m.actions && m.actions[Number($(this).attr("data-ai"))];
          if (a && a._route) openLink({ route: a._route, route_parts: a._route_parts });
        });
        dlg.$body.find(".fwp-ai-act-run").on("click", async function () {
          const m = messages[Number($(this).attr("data-mi"))];
          const a = m && m.actions && m.actions[Number($(this).attr("data-ai"))];
          if (!a || _aiBusy) return;
          saveSessionSnapshot();
          dlg.hide();
          updateAgentPill("AI Working...", `Opening ${a.doctype}: ${a.title}`, "");
          await runActionsLiveInBrowser(_aiActiveSession, [a], persistCurrentChat);
        });
        dlg.$body.find(".fwp-ai-run-all").on("click", async function () {
          const m = messages[Number($(this).attr("data-mi"))];
          if (!m || !Array.isArray(m.actions) || _aiBusy) return;
          const pending = m.actions.filter((a) => a._status !== "done" && a._status !== "cancelled");
          if (!pending.length) return;
          saveSessionSnapshot();
          dlg.hide();
          updateAgentPill(`AI Step 1/${pending.length}`, "Starting live steps in browser...", "");
          await runActionsLiveInBrowser(_aiActiveSession, pending, persistCurrentChat);
        });
      } else if (activeAiTab === "summary") {
        frappe.call({
          method: "fwp_simple_ui.ai.get_ai_business_summary",
          callback(r) {
            const sum = (r.message && r.message.summary) || "No summary available.";
            dlg.$body.find("#fwp-ai-sum-body").html(`<div class="fwp-ai-summary-card">${esc(sum).replace(/\n/g, "<br/>")}</div>`);
          },
        });
      } else if (activeAiTab === "bill") {
        const renderBillPreview = () => {
          if (!parsedBill) return;
          dlg.$body.find("#fwp-ai-bill-preview").html(`
            <div class="fwp-ai-summary-card">
              <div style="font-weight:700;margin-bottom:6px;">Extracted Bill Preview (Draft Only)</div>
              <div>Supplier: <strong>${esc(parsedBill.supplier_name || "—")}</strong> | GSTIN: ${esc(parsedBill.supplier_gstin || "—")}</div>
              <div>Bill No: <strong>${esc(parsedBill.bill_no || "—")}</strong> | Date: ${esc(parsedBill.bill_date || "—")} | Total: <strong>${esc(parsedBill.grand_total || "—")}</strong></div>
              <div style="margin-top:10px;">
                <button type="button" class="btn btn-sm btn-primary" id="fwp-ai-create-draft-btn">Create Draft Purchase Bill</button>
              </div>
            </div>
          `);
          dlg.$body.find("#fwp-ai-create-draft-btn").on("click", async () => {
            try {
              const r = await frappe.call({
                method: "fwp_simple_ui.ai.create_draft_purchase_bill",
                args: { parsed_json: JSON.stringify(parsedBill) },
              });
              const d = r.message || {};
              if (d.name) {
                dlg.hide();
                frappe.show_alert({ message: __("Draft Purchase Bill created for review."), indicator: "green" });
                frappe.set_route("Form", "Purchase Invoice", d.name);
              }
            } catch (e) {}
          });
        };
        renderBillPreview();
        dlg.$body.find("#fwp-ai-bill-scan").on("click", () => {
          const inp = dlg.$body.find("#fwp-ai-bill-file")[0];
          const f = inp && inp.files && inp.files[0];
          if (!f) {
            frappe.msgprint(__("Please select a bill image or PDF first."));
            return;
          }
          const $prev = dlg.$body.find("#fwp-ai-bill-preview").text("Reading bill...");
          const reader = new FileReader();
          reader.onload = async () => {
            try {
              const res = await frappe.call({
                method: "fwp_simple_ui.ai.extract_bill_draft",
                args: { file_data_base64: reader.result, mime_type: f.type || "image/jpeg" },
              });
              parsedBill = (res.message && res.message.parsed) || null;
              renderBillPreview();
            } catch (e) {
              $prev.html(`<div style="color:#b91c1c;">Could not read bill. Make sure Gemini/OpenAI/Claude is configured in AI Settings.</div>`);
            }
          };
          reader.readAsDataURL(f);
        });
      }
    }

    dlg.onhide = () => stopThinkTimer();
    renderAi();
    refreshChatList();
    dlg.show();
  }

  // ---------------------------------------------------------------------------
  // Universal Print / Export (CSV) / Email Bar (ONLY adds missing actions!)
  // Works on EVERY List, Master, Config/Settings Form, Custom Page & Report.
  // ---------------------------------------------------------------------------
  function csvCell(v) {
    const s = String(v === undefined || v === null ? "" : v).replace(/\r?\n/g, " ").trim();
    return `"${s.replace(/"/g, '""')}"`;
  }

  function downloadCsvFile(filename, rows) {
    if (!rows || !rows.length) {
      frappe.show_alert({ message: __("No data available to export."), indicator: "orange" });
      return "";
    }
    const content = rows.map((r) => r.map(csvCell).join(",")).join("\r\n");
    const blob = new Blob(["\ufeff" + content], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const safeName = String(filename || "export").replace(/[^A-Za-z0-9_-]+/g, "_").slice(0, 60) || "export";
    a.href = url;
    a.download = `${safeName}.csv`;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }, 300);
    frappe.show_alert({ message: __("Exported {0}.csv", [safeName]), indicator: "green" });
    return content;
  }

  function collectActivePageSnapshot() {
    const route = frappe.get_route ? frappe.get_route() : [];
    const title = ($(".page-container:visible .title-text:visible").first().text() || document.title || "ERPNext").trim();

    // 1. Active Form (Master, Transaction, or Config/Settings Single)
    if (route[0] === "Form" && window.cur_frm && cur_frm.$wrapper && cur_frm.$wrapper.is(":visible")) {
      const frm = cur_frm;
      const rows = [["Field", "Value"]];
      const htmlRows = [];
      (frm.meta.fields || []).forEach((df) => {
        if (!df.fieldname || df.hidden) return;
        if (["Section Break", "Column Break", "Tab Break", "HTML", "Button", "Table", "Table MultiSelect"].includes(df.fieldtype)) return;
        const val = frm.doc[df.fieldname];
        if (val === undefined || val === null || val === "") return;
        rows.push([df.label || df.fieldname, String(val)]);
        htmlRows.push(`<tr><td style="border:1px solid #cbd5e1;padding:5px 8px;font-weight:600;background:#f8fcff;">${esc(df.label || df.fieldname)}</td><td style="border:1px solid #cbd5e1;padding:5px 8px;">${esc(val)}</td></tr>`);
      });
      // Append visible child table rows if present
      (frm.meta.fields || []).forEach((df) => {
        if (df.fieldtype !== "Table") return;
        const kids = frm.doc[df.fieldname] || [];
        if (!kids.length) return;
        const cols = Object.keys(kids[0]).filter((k) => !["name", "owner", "creation", "modified", "modified_by", "parent", "parentfield", "parenttype", "doctype", "docstatus", "idx"].includes(k)).slice(0, 8);
        rows.push([]);
        rows.push([df.label || df.fieldname]);
        rows.push(cols);
        kids.forEach((kr) => rows.push(cols.map((c) => kr[c])));
      });
      return {
        kind: "form",
        title: `${frm.doctype}${frm.docname && frm.docname !== frm.doctype ? " - " + frm.docname : ""}`,
        rows,
        tableHtml: `<table style="border-collapse:collapse;width:100%;font-size:12px;">${htmlRows.join("")}</table>`,
      };
    }

    // 2. Active Query Report
    if (route[0] === "query-report" && window.frappe && frappe.query_report && Array.isArray(frappe.query_report.data)) {
      const cols = (frappe.query_report.columns || []).filter((c) => !c.hidden);
      const headers = cols.map((c) => c.label || c.fieldname);
      const dataRows = frappe.query_report.data.map((r) => cols.map((c) => (r && r[c.fieldname] !== undefined && r[c.fieldname] !== null ? r[c.fieldname] : "")));
      const rows = [headers, ...dataRows];
      const th = headers.map((h) => `<th style="border:1px solid #cbd5e1;padding:5px 7px;background:#eaf5fc;text-align:left;">${esc(h)}</th>`).join("");
      const tb = dataRows.slice(0, 80).map((r) => `<tr>${r.map((v) => `<td style="border:1px solid #cbd5e1;padding:4px 7px;">${esc(v)}</td>`).join("")}</tr>`).join("");
      return {
        kind: "report",
        title: title || route[1] || "Report",
        rows,
        tableHtml: `<table style="border-collapse:collapse;width:100%;font-size:11.5px;"><thead><tr>${th}</tr></thead><tbody>${tb}</tbody></table>`,
      };
    }

    // 3. Active List View
    if (route[0] === "List" && window.cur_list && Array.isArray(cur_list.data) && cur_list.data.length) {
      const skip = new Set(["_liked_by", "_assign", "_comments", "_user_tags", "_seen", "docstatus"]);
      const cols = Object.keys(cur_list.data[0]).filter((k) => !skip.has(k)).slice(0, 10);
      const dataRows = cur_list.data.map((r) => cols.map((c) => (r[c] !== undefined && r[c] !== null ? r[c] : "")));
      const rows = [cols, ...dataRows];
      const th = cols.map((h) => `<th style="border:1px solid #cbd5e1;padding:5px 7px;background:#eaf5fc;text-align:left;">${esc(h)}</th>`).join("");
      const tb = dataRows.slice(0, 80).map((r) => `<tr>${r.map((v) => `<td style="border:1px solid #cbd5e1;padding:4px 7px;">${esc(v)}</td>`).join("")}</tr>`).join("");
      return {
        kind: "list",
        title: `${route[1] || "List"} List`,
        rows,
        tableHtml: `<table style="border-collapse:collapse;width:100%;font-size:11.5px;"><thead><tr>${th}</tr></thead><tbody>${tb}</tbody></table>`,
      };
    }

    // 4. Custom Simple Business Mode pages (Day Book, All Masters, All Reports, Home, Module) or fallback visible table
    const $tbl = $(".page-container:visible table:visible").first();
    if ($tbl.length) {
      const $clone = $tbl.clone();
      $clone.find(".fwp-tf-drill-btn, .fwp-tf-exp-btn, button.btn-xs").remove();
      const rows = [];
      let th = "";
      let tb = "";
      $clone.find("tr").each((ri, tr) => {
        const cells = [];
        $(tr).find("th, td").each((_, td) => cells.push($(td).text().replace(/[\u2197\u25b8\u25be]/g, "").replace(/\s+/g, " ").trim()));
        if (!cells.length) return;
        // Drop trailing empty action column left behind after removing arrow buttons
        if (cells.length > 1 && cells[cells.length - 1] === "") cells.pop();
        rows.push(cells);
        if (ri === 0 && $(tr).find("th").length) {
          th = cells.map((c) => `<th style="border:1px solid #cbd5e1;padding:5px 7px;background:#eaf5fc;text-align:left;">${esc(c)}</th>`).join("");
        } else if (ri <= 80) {
          tb += `<tr>${cells.map((c) => `<td style="border:1px solid #cbd5e1;padding:4px 7px;">${esc(c)}</td>`).join("")}</tr>`;
        }
      });
      return {
        kind: "page",
        title,
        rows,
        tableHtml: `<table style="border-collapse:collapse;width:100%;font-size:11.5px;"><thead><tr>${th}</tr></thead><tbody>${tb}</tbody></table>`,
      };
    }

    // 5. Generic page content fallback (e.g. Home Dashboard KPI cards)
    const bodyText = ($(".page-container:visible .layout-main-section:visible").first().text() || "").replace(/\s+/g, " ").trim();
    return {
      kind: "page",
      title,
      rows: [["Page", "Summary"], [title, bodyText.slice(0, 3000)]],
      tableHtml: `<div style="padding:10px;border:1px solid #cbd5e1;border-radius:6px;font-size:12px;">${esc(bodyText.slice(0, 2000))}</div>`,
    };
  }

  async function runUniversalPrint() {
    const route = frappe.get_route ? frappe.get_route() : [];
    if (route[0] === "Form" && window.cur_frm && cur_frm.print_doc && !cur_frm.meta.issingle) {
      cur_frm.print_doc();
      return;
    }
    const snap = collectActivePageSnapshot();
    let hdr = { company: "", gstin: "", date: frappe.datetime.get_today() };
    try {
      const r = await frappe.call({ method: "fwp_simple_ui.api.get_company_print_header" });
      if (r.message) hdr = r.message;
    } catch (_) {}
    const w = window.open("", "_blank", "width=1000,height=720");
    if (!w) {
      window.print();
      return;
    }
    w.document.write(`<!DOCTYPE html><html><head><meta charset="utf-8"><title>${esc(snap.title)}</title>
      <style>body{font-family:Arial,sans-serif;padding:22px;color:#0f2942;}h2{margin:0 0 2px;color:#0c4a6e;}
      .meta{font-size:12px;color:#475569;margin-bottom:14px;border-bottom:2px solid #0284c7;padding-bottom:8px;}
      table{width:100%;border-collapse:collapse;}th,td{border:1px solid #cbd5e1;padding:5px 7px;font-size:11.5px;text-align:left;}
      th{background:#eaf5fc;}</style></head><body>
      <h2>${esc(hdr.company || "ERPNext")}</h2>
      <div class="meta">${hdr.gstin ? `GSTIN: ${esc(hdr.gstin)} &nbsp;|&nbsp; ` : ""}<strong>${esc(snap.title)}</strong> &nbsp;|&nbsp; Printed: ${esc(hdr.date)}</div>
      ${snap.tableHtml}
      <script>setTimeout(()=>window.print(),300);<\/script></body></html>`);
    w.document.close();
  }

  function runUniversalExport() {
    const snap = collectActivePageSnapshot();
    downloadCsvFile(snap.title, snap.rows);
  }

  function runUniversalEmail() {
    const route = frappe.get_route ? frappe.get_route() : [];
    if (route[0] === "Form" && window.cur_frm && !cur_frm.meta.issingle && !cur_frm.is_new() && frappe.views && frappe.views.CommunicationComposer) {
      new frappe.views.CommunicationComposer({ doc: cur_frm.doc, frm: cur_frm });
      return;
    }
    const snap = collectActivePageSnapshot();
    const csvStr = (snap.rows || []).map((r) => r.map(csvCell).join(",")).join("\r\n");
    const dlg = new frappe.ui.Dialog({
      title: `Email: ${snap.title}`,
      fields: [
        { fieldname: "recipients", fieldtype: "Data", label: "To (Email)", reqd: 1, description: "Separate multiple emails with commas" },
        { fieldname: "subject", fieldtype: "Data", label: "Subject", reqd: 1, default: snap.title },
        { fieldname: "message", fieldtype: "Small Text", label: "Message", default: `Please find attached "${snap.title}".` },
      ],
      primary_action_label: "Send Email",
      primary_action(vals) {
        frappe.call({
          method: "fwp_simple_ui.api.send_page_email",
          args: {
            recipients: vals.recipients,
            subject: vals.subject,
            message: vals.message || "",
            csv_filename: `${snap.title}.csv`,
            csv_content: csvStr,
            table_html: snap.tableHtml,
          },
          callback(r) {
            const d = r.message || {};
            if (d.ok) {
              dlg.hide();
              frappe.show_alert({ message: d.message || __("Email queued!"), indicator: "green" });
            } else {
              frappe.msgprint(d.message || __("Could not send email."));
            }
          },
        });
      },
    });
    dlg.show();
  }

  function injectUniversalActionButtons() {
    if (!window.fwp_ui.prefs.simple_mode) {
      $(".fwp-uni-actions").remove();
      return;
    }
    const $head = $(".page-container:visible .page-head .page-actions").first();
    if (!$head.length) return;
    const route = frappe.get_route ? frappe.get_route() : [];
    const routeSig = route.join("/");
    // Remove stale bar when switching routes
    $head.find(".fwp-uni-actions").filter((_, el) => el.getAttribute("data-rt") !== routeSig).remove();
    if ($head.find(`.fwp-uni-actions[data-rt="${CSS.escape(routeSig)}"]`).length) return;

    // Detect existing native visible Print / Export / Email controls so we NEVER duplicate!
    const hasPrint = $head.find('button[data-original-title="Print"]:visible, button[title="Print"]:visible, .print-btn:visible, button[aria-label="Print"]:visible').length > 0;
    const $bar = $(`<span class="fwp-uni-actions" data-rt="${esc(routeSig)}"></span>`);
    if (!hasPrint) {
      $bar.append(`<button type="button" class="fwp-uni-btn" data-uni="print" title="Print this page">&#128424; Print</button>`);
    }
    $bar.append(`<button type="button" class="fwp-uni-btn" data-uni="export" title="Export visible data as CSV/Excel">&#11015; Export</button>`);
    $bar.append(`<button type="button" class="fwp-uni-btn" data-uni="email" title="Send via Email">&#9993; Email</button>`);

    $bar.find('[data-uni="print"]').on("click", runUniversalPrint);
    $bar.find('[data-uni="export"]').on("click", runUniversalExport);
    $bar.find('[data-uni="email"]').on("click", runUniversalEmail);
    $head.prepend($bar);
  }

  // ---------------------------------------------------------------------------
  // Universal Report Format Engine:
  //   1. Standard View       — native ERPNext report table
  //   2. Classic Format      — clean accounting tree/ledger view (expand/collapse + drill-down!)
  //   3. Left–Right View     — side-by-side balanced/comparison view (all applicable reports!)
  // Bar mounts IMMEDIATELY ABOVE .report-wrapper so Filters, Charts & KPIs stay visible!
  // Active format persists across drill-downs & Back navigation via sessionStorage + route_options.
  // ---------------------------------------------------------------------------
  const FWP_VIEW_STORAGE_KEY = "fwp_rep_view_mode";

  function getSavedReportViewMode() {
    try {
      const fromRoute = frappe.route_options && frappe.route_options._fwp_view;
      if (fromRoute && ["standard", "classic", "leftright"].includes(fromRoute)) {
        sessionStorage.setItem(FWP_VIEW_STORAGE_KEY, fromRoute);
        return fromRoute;
      }
      const stored = sessionStorage.getItem(FWP_VIEW_STORAGE_KEY);
      if (stored && ["standard", "classic", "leftright"].includes(stored)) return stored;
    } catch (_) {}
    return "standard";
  }

  function setSavedReportViewMode(mode) {
    try {
      if (["standard", "classic", "leftright"].includes(mode)) {
        sessionStorage.setItem(FWP_VIEW_STORAGE_KEY, mode);
      }
    } catch (_) {}
  }

  function isNumericCol(c) {
    return Boolean(c && ["Currency", "Float", "Int", "Percent"].includes(c.fieldtype));
  }

  function isRowEmptyOrTotal(row, labelVal) {
    if (!row || typeof row !== "object") return true;
    const lbl = String(labelVal || "").trim().replace(/^'+|'+$/g, "").toLowerCase();
    if (!lbl) return true;
    return (
      lbl === "total" ||
      lbl.startsWith("total (credit)") ||
      lbl.startsWith("total (debit)") ||
      lbl === "opening" ||
      lbl === "closing" ||
      lbl.startsWith("closing (opening") ||
      lbl.startsWith("profit for the year") ||
      lbl.startsWith("loss for the year")
    );
  }

  function cleanRepLabel(v) {
    return String(v === undefined || v === null ? "" : v).trim().replace(/^'+|'+$/g, "").trim();
  }

  function formatRepVal(val, col, fallbackCur, row) {
    if (val === undefined || val === null || val === "") return "";
    if (!col) return String(val);
    if (col.fieldtype === "Currency") {
      const rawOpt = col.options ? String(col.options).trim() : "";
      let curCode = fallbackCur || "INR";
      if (/^[A-Z]{3}$/.test(rawOpt)) {
        curCode = rawOpt;
      } else if (rawOpt && row && typeof row[rawOpt] === "string" && /^[A-Z]{3}$/.test(row[rawOpt].trim())) {
        curCode = row[rawOpt].trim();
      }
      return window.fwp_ui.fmtCurrency(val, curCode);
    }
    if (col.fieldtype === "Float") {
      const n = Number(val);
      return Number.isFinite(n) ? n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : String(val);
    }
    if (col.fieldtype === "Int") {
      const n = Number(val);
      return Number.isFinite(n) ? n.toLocaleString("en-IN") : String(val);
    }
    if (col.fieldtype === "Percent") {
      const n = Number(val);
      return Number.isFinite(n) ? `${n.toFixed(2)}%` : String(val);
    }
    return cleanRepLabel(val);
  }

  function resolveLeftRightSpec(rname, cols, sampleRows) {
    const numCols = (cols || []).filter((c) => !c.hidden && isNumericCol(c));
    const colByFn = {};
    (cols || []).forEach((c) => {
      if (c && c.fieldname) colByFn[c.fieldname.toLowerCase()] = c;
    });
    const findNum = (...patterns) => {
      for (const pat of patterns) {
        const hit = numCols.find((c) => {
          const fn = (c.fieldname || "").toLowerCase();
          const lb = (c.label || "").toLowerCase();
          return pat.test(fn) || pat.test(lb);
        });
        if (hit) return hit;
      }
      return null;
    };

    // 1. Exact backend statements (Balance Sheet & Profit and Loss Statement)
    if (rname === "Balance Sheet") {
      return { kind: "backend", leftTitle: "Liabilities & Equity", rightTitle: "Assets", subtitle: "Liabilities & Equity | Assets" };
    }
    if (rname === "Profit and Loss Statement") {
      return { kind: "backend", leftTitle: "Expenses", rightTitle: "Income", subtitle: "Expenses | Income" };
    }

    // 2. Named Accounting / GST / Stock / Variance / Payroll report specs
    if (rname === "Trial Balance" || rname === "Trial Balance (Simple)" || rname === "Trial Balance for Party") {
      const l = findNum(/^closing_debit$/, /closing.*debit/, /^debit$/, /debit/);
      const r = findNum(/^closing_credit$/, /closing.*credit/, /^credit$/, /credit/);
      if (l && r) return { kind: "cols", leftTitle: "Debit Balances (Dr)", rightTitle: "Credit Balances (Cr)", leftCol: l, rightCol: r, subtitle: "Debit | Credit" };
    }
    if (rname === "General Ledger" || rname === "Payment Ledger" || rname === "Share Ledger" || rname === "Account Balance" || rname === "Voucher-wise Balance") {
      const l = findNum(/^debit$/, /debit/, /^amount$/);
      const r = findNum(/^credit$/, /credit/, /^paid/, /^balance$/);
      if (l && r && l.fieldname !== r.fieldname) {
        return { kind: "cols", leftTitle: "Debit (Dr)", rightTitle: "Credit (Cr)", leftCol: l, rightCol: r, subtitle: "Debit | Credit" };
      }
    }
    if (rname === "Customer Ledger Summary") {
      const l = findNum(/invoiced_amount/, /invoiced/, /debit/);
      const r = findNum(/paid_amount/, /received/, /paid/, /credit/);
      if (l && r) return { kind: "cols", leftTitle: "Invoiced (Dr)", rightTitle: "Received (Cr)", leftCol: l, rightCol: r, subtitle: "Invoiced | Received" };
    }
    if (rname === "Supplier Ledger Summary") {
      const l = findNum(/paid_amount/, /paid/, /debit/);
      const r = findNum(/invoiced_amount/, /billed/, /invoiced/, /credit/);
      if (l && r) return { kind: "cols", leftTitle: "Paid (Dr)", rightTitle: "Billed (Cr)", leftCol: l, rightCol: r, subtitle: "Paid | Billed" };
    }
    if (rname === "Stock Balance" || rname === "Warehouse Wise Stock Balance") {
      const l = findNum(/in_val/, /inward.*val/, /in_qty/, /inward.*qty/);
      const r = findNum(/bal_val/, /out_val/, /outward.*val/, /bal_qty/, /out_qty/);
      if (l && r) return { kind: "cols", leftTitle: l.label || "Inward", rightTitle: r.label || "Balance Value", leftCol: l, rightCol: r, subtitle: `${l.label || "Inward"} | ${r.label || "Balance"}` };
    }
    if (rname === "Stock Ledger") {
      const l = findNum(/^in_qty$/, /inward.*qty/, /actual_qty/);
      const r = findNum(/^out_qty$/, /outward.*qty/, /qty_after_transaction/);
      if (l && r && l.fieldname !== r.fieldname) return { kind: "cols", leftTitle: l.label || "In Qty", rightTitle: r.label || "Out Qty", leftCol: l, rightCol: r, isQty: true, subtitle: `${l.label || "In Qty"} | ${r.label || "Out Qty"}` };
    }
    if (rname === "Stock and Account Value Comparison") {
      const l = findNum(/stock_value/, /stock/);
      const r = findNum(/account_value/, /account/);
      if (l && r) return { kind: "cols", leftTitle: "Stock Value", rightTitle: "Account (GL) Value", leftCol: l, rightCol: r, subtitle: "Stock Value | Account Value" };
    }
    if (rname === "Budget Variance Report") {
      const l = findNum(/budget/, /target/);
      const r = findNum(/actual/);
      if (l && r) return { kind: "cols", leftTitle: "Budgeted", rightTitle: "Actual", leftCol: l, rightCol: r, subtitle: "Budget | Actual" };
    }
    if (rname === "BOM Variance Report") {
      const l = findNum(/required_qty/, /bom/, /planned/, /required/);
      const r = findNum(/consumed_qty/, /actual/, /consumed/);
      if (l && r) return { kind: "cols", leftTitle: l.label || "Required Qty", rightTitle: r.label || "Consumed Qty", leftCol: l, rightCol: r, isQty: true, subtitle: `${l.label || "Required"} | ${r.label || "Consumed"}` };
    }
    if (rname === "Salary Register") {
      const l = findNum(/gross_pay/, /earning/);
      const r = findNum(/total_deduction/, /deduction/);
      if (l && r) return { kind: "cols", leftTitle: "Earnings", rightTitle: "Deductions", leftCol: l, rightCol: r, subtitle: "Earnings | Deductions" };
    }
    if (rname === "General and Payment Ledger Comparison") {
      const l = findNum(/gl_balance/, /gl_amount/, /\bgl\b/, /gle/);
      const r = findNum(/pl_balance/, /pl_amount/, /payment/, /ple/);
      if (l && r) return { kind: "cols", leftTitle: "General Ledger", rightTitle: "Payment Ledger", leftCol: l, rightCol: r, subtitle: "GL | Payment Ledger" };
    }
    if (rname === "Cash Flow") {
      return { kind: "split_sign", leftTitle: "Cash Inflows", rightTitle: "Cash Outflows", subtitle: "Inflows | Outflows" };
    }
    if (rname === "Consolidated Financial Statement") {
      return { kind: "split_root", leftTitle: "Liabilities / Expenses", rightTitle: "Assets / Income", subtitle: "Liabilities / Expenses | Assets / Income" };
    }
    if (rname === "Gross and Net Profit Report" || rname === "Profitability Analysis") {
      const l = findNum(/buying/, /cost/, /expense/);
      const r = findNum(/selling/, /income/, /revenue/, /profit/);
      if (l && r && l.fieldname !== r.fieldname) return { kind: "cols", leftTitle: l.label || "Cost / Expenses", rightTitle: r.label || "Income / Sales", leftCol: l, rightCol: r, subtitle: `${l.label || "Cost"} | ${r.label || "Income"}` };
    }
    if (rname === "GST Balance" || rname === "GST Account-wise Summary" || rname === "GST Tax Rate-wise Summary" || rname === "GSTR-3B Details") {
      const l = findNum(/^closing_debit$/, /^debit$/, /itc/, /input/);
      const r = findNum(/^closing_credit$/, /^credit$/, /output/, /total_tax/);
      if (l && r && l.fieldname !== r.fieldname) return { kind: "cols", leftTitle: "Debit / ITC (Input)", rightTitle: "Credit / Output Liability", leftCol: l, rightCol: r, subtitle: "Debit / ITC | Credit / Output" };
      if (numCols.length >= 1) return { kind: "split_sign", leftTitle: "Input / Credit (ITC)", rightTitle: "Output / Liability", subtitle: "ITC | Output Tax" };
    }
    if (rname === "Bank Reconciliation Statement" || rname === "Bank Clearance Summary") {
      const l = findNum(/debit/, /deposit/, /cleared/, /receipt/);
      const r = findNum(/credit/, /withdrawal/, /pending/, /payment/);
      if (l && r && l.fieldname !== r.fieldname) return { kind: "cols", leftTitle: l.label || "Add / Debit", rightTitle: r.label || "Less / Credit", leftCol: l, rightCol: r, subtitle: `${l.label || "Add"} | ${r.label || "Less"}` };
    }

    // 3. Smart Auto-Detect for ANY other report in ERPNext!
    const pairs = [
      { l: /^debit$|\bdebit\b|\bdr\b/, r: /^credit$|\bcredit\b|\bcr\b/, lt: "Debit (Dr)", rt: "Credit (Cr)" },
      { l: /inward|in_qty|in_val|receipt/, r: /outward|out_qty|out_val|issue/, lt: "Inward", rt: "Outward" },
      { l: /expense|cost|buying/, r: /income|sales|revenue|selling/, lt: "Expenses / Cost", rt: "Income / Sales" },
      { l: /earning|gross_pay/, r: /deduction/, lt: "Earnings", rt: "Deductions" },
      { l: /invoiced|billed/, r: /paid|received|collected/, lt: "Invoiced / Billed", rt: "Paid / Received" },
      { l: /budget|planned|target/, r: /actual|consumed/, lt: "Budget / Planned", rt: "Actual" },
      { l: /opening/, r: /closing|balance/, lt: "Opening", rt: "Closing / Balance" },
      { l: /outstanding|pending|overdue/, r: /paid|settled|cleared/, lt: "Outstanding", rt: "Paid / Cleared" },
    ];
    for (const p of pairs) {
      const l = findNum(p.l);
      const r = findNum(p.r);
      if (l && r && l.fieldname !== r.fieldname) {
        return { kind: "cols", leftTitle: `${p.lt}`, rightTitle: `${p.rt}`, leftCol: l, rightCol: r, subtitle: `${p.lt} | ${p.rt}` };
      }
    }
    if (sampleRows && sampleRows.some((x) => x && x.indent !== undefined) && numCols.length >= 1) {
      return { kind: "split_sign", leftTitle: "Debit / Negative", rightTitle: "Credit / Positive", subtitle: "Dr | Cr Split" };
    }
    return null;
  }

  function findPrimaryLabelCol(cols) {
    const visible = (cols || []).filter((c) => !c.hidden && !isNumericCol(c));
    const pref = ["account_name", "account", "party", "customer", "supplier", "item_name", "item_code", "voucher_no", "employee_name", "employee", "cost_center", "warehouse", "description", "name"];
    for (const p of pref) {
      const hit = visible.find((c) => (c.fieldname || "").toLowerCase() === p);
      if (hit) return hit;
    }
    return visible[0] || (cols && cols[0]) || null;
  }

  function resolveDrillTarget(row, cols, fltVals, rname, activeMode) {
    if (!row || typeof row !== "object") return null;
    const comp = (fltVals && fltVals.company) || "";
    const fromDate = (fltVals && (fltVals.from_date || fltVals.period_start_date)) || "";
    const toDate = (fltVals && (fltVals.to_date || fltVals.period_end_date)) || "";

    // 1. Voucher / Document direct drill-down -> real ERPNext Form!
    const vPairs = [
      ["voucher_type", "voucher_no"],
      ["invoice_type", "invoice_no"],
      ["reference_type", "reference_name"],
      ["against_voucher_type", "against_voucher"],
      ["payment_document", "payment_entry"],
      ["document_type", "document_name"],
    ];
    for (const [tKey, nKey] of vPairs) {
      if (row[tKey] && row[nKey] && typeof row[tKey] === "string" && typeof row[nKey] === "string") {
        return { kind: "form", doctype: row[tKey], name: row[nKey], hint: `Open ${row[tKey]} ${row[nKey]}` };
      }
    }
    // Check explicit Link columns to transaction doctypes
    const txDts = new Set(["Sales Invoice", "Purchase Invoice", "Payment Entry", "Journal Entry", "Sales Order", "Purchase Order", "Delivery Note", "Purchase Receipt", "Stock Entry", "Quotation", "Supplier Quotation", "Material Request", "Salary Slip", "Work Order", "Asset", "Expense Claim", "Landed Cost Voucher"]);
    for (const c of cols || []) {
      if (c && c.fieldtype === "Link" && txDts.has(c.options) && row[c.fieldname]) {
        return { kind: "form", doctype: c.options, name: String(row[c.fieldname]), hint: `Open ${c.options} ${row[c.fieldname]}` };
      }
    }

    // 2. Account -> General Ledger (keeping active Classic / Left–Right mode!)
    const acc = row.account ? String(row.account).trim() : "";
    if (acc && rname !== "General Ledger" && !acc.startsWith("'")) {
      return {
        kind: "report",
        report: "General Ledger",
        options: { company: comp, account: acc, from_date: fromDate, to_date: toDate, _fwp_view: activeMode },
        hint: `Open General Ledger for ${acc}`,
      };
    }

    // 3. Party -> General Ledger (or Party Master if already on General Ledger)
    const party = row.party || row.customer || row.supplier || "";
    const partyType = row.party_type || (row.customer ? "Customer" : (row.supplier ? "Supplier" : ""));
    if (party && partyType) {
      if (rname === "General Ledger") {
        return { kind: "form", doctype: partyType, name: String(party), hint: `Open ${partyType} ${party}` };
      }
      return {
        kind: "report",
        report: "General Ledger",
        options: { company: comp, party_type: partyType, party: String(party), from_date: fromDate, to_date: toDate, _fwp_view: activeMode },
        hint: `Open General Ledger for ${party}`,
      };
    }

    // 4. Item -> Stock Ledger (keeping active view mode!)
    if (row.item_code) {
      if (rname === "Stock Ledger") {
        return { kind: "form", doctype: "Item", name: String(row.item_code), hint: `Open Item ${row.item_code}` };
      }
      return {
        kind: "report",
        report: "Stock Ledger",
        options: { company: comp, item_code: String(row.item_code), warehouse: row.warehouse || "", from_date: fromDate, to_date: toDate, _fwp_view: activeMode },
        hint: `Open Stock Ledger for ${row.item_code}`,
      };
    }

    // 5. Warehouse -> Stock Balance (keeping active view mode!)
    if (row.warehouse && rname !== "Stock Balance") {
      return {
        kind: "report",
        report: "Stock Balance",
        options: { company: comp, warehouse: String(row.warehouse), _fwp_view: activeMode },
        hint: `Open Stock Balance for ${row.warehouse}`,
      };
    }

    // 6. Any other Link column (Employee, Project, Cost Center, Account, etc.)
    for (const c of cols || []) {
      if (c && c.fieldtype === "Link" && c.options && row[c.fieldname]) {
        return { kind: "form", doctype: c.options, name: String(row[c.fieldname]), hint: `Open ${c.options} ${row[c.fieldname]}` };
      }
    }
    return null;
  }

  function executeDrillTarget(target) {
    if (!target) return;
    if (target.kind === "form") {
      frappe.set_route("Form", target.doctype, target.name);
      return;
    }
    if (target.kind === "report") {
      const cleanOpts = {};
      Object.keys(target.options || {}).forEach((k) => {
        if (target.options[k]) cleanOpts[k] = target.options[k];
      });
      if (cleanOpts._fwp_view) setSavedReportViewMode(cleanOpts._fwp_view);
      frappe.route_options = cleanOpts;
      frappe.set_route("query-report", target.report);
    }
  }

  function injectTFormatSwitcher() {
    if (!window.fwp_ui.prefs.simple_mode) {
      $(".fwp-tf-bar, .fwp-tf-container").remove();
      return;
    }
    const route = frappe.get_route ? frappe.get_route() : [];
    const rname = route[0] === "query-report" ? route[1] : "";
    if (!rname) {
      $(".fwp-tf-bar, .fwp-tf-container").remove();
      return;
    }
    const $body = $(".page-container:visible .layout-main-section").first();
    if (!$body.length) return;
    const qr = window.frappe && frappe.query_report;
    const cols = (qr && Array.isArray(qr.columns)) ? qr.columns : [];
    const rawRows = (qr && Array.isArray(qr.data)) ? qr.data : [];

    // Helper: position bar & container RIGHT ABOVE .report-wrapper (below Filters, Saved Views, Chart & Summary KPIs!)
    const placeAboveTable = ($bar, $container) => {
      const $wrap = $body.find(".report-wrapper").first();
      if ($wrap.length) {
        if ($wrap.prev()[0] !== $container[0]) {
          $wrap.before($bar).before($container);
        }
        return;
      }
      const $anchor = $body.find(".chart-wrapper, .report-summary, .fwp-saved-rep-bar, .page-form").last();
      if ($anchor.length) {
        $anchor.after($container).after($bar);
      } else {
        $body.prepend($container).prepend($bar);
      }
    };

    // Always hook query_report.render_datatable FIRST so direct URL / slow reports ALWAYS get the bar when data arrives!
    if (qr && typeof qr.render_datatable === "function" && !qr._fwpRenderWrapped) {
      const origRender = qr.render_datatable.bind(qr);
      qr._fwpRenderWrapped = true;
      qr.render_datatable = function (...args) {
        const res = origRender(...args);
        setTimeout(() => {
          const fn = window.fwp_ui._activeRepRefresh;
          if (typeof fn === "function") fn();
          else injectTFormatSwitcher();
        }, 80);
        return res;
      };
    }

    // Determine supported modes (always allow Standard + Classic on numeric/tree reports + BS/P&L)
    const isBackendT = rname === "Balance Sheet" || rname === "Profit and Loss Statement";
    const lrSpec = resolveLeftRightSpec(rname, cols, rawRows);
    const hasClassic = isBackendT || rawRows.length > 0 || cols.length > 0;
    if (!hasClassic && !lrSpec) return;

    let $bar = $body.find(`.fwp-tf-bar[data-rep="${CSS.escape(rname)}"]`).first();
    let $container = $body.find(`.fwp-tf-container[data-rep="${CSS.escape(rname)}"]`).first();
    const isNew = !$bar.length;
    if (isNew) {
      $body.find(".fwp-tf-bar, .fwp-tf-container").remove();
      $bar = $(`<div class="fwp-tf-bar" data-rep="${esc(rname)}"></div>`);
      $container = $(`<div class="fwp-tf-container" data-rep="${esc(rname)}" style="display:none;"></div>`);
    }
    placeAboveTable($bar, $container);

    const savedMode = getSavedReportViewMode();
    let mode = savedMode;
    if (mode === "leftright" && !lrSpec) mode = "classic";
    let collapsedSet = new Set();
    let focusedIdx = -1;
    let lastBackendData = null;

    const getCurrentFilters = () =>
      (window.frappe && frappe.query_report && frappe.query_report.get_filter_values && frappe.query_report.get_filter_values()) || {};

    const paintBar = () => {
      const subText = mode === "leftright" && lrSpec ? lrSpec.subtitle : (mode === "classic" ? "Click row to drill down • ↑/↓/Enter" : "Native ERPNext View");
      $bar.html(`
        <div class="fwp-tf-toggle">
          <button type="button" class="fwp-tf-tab ${mode === "standard" ? "active" : ""}" data-mode="standard">Standard View</button>
          <button type="button" class="fwp-tf-tab ${mode === "classic" ? "active" : ""}" data-mode="classic">Classic Format</button>
          ${lrSpec ? `<button type="button" class="fwp-tf-tab ${mode === "leftright" ? "active" : ""}" data-mode="leftright">Left&ndash;Right View</button>` : ""}
        </div>
        <div class="fwp-tf-meta">
          <span>${esc(subText)}</span>
          ${mode === "classic" ? `<button type="button" class="btn btn-xs btn-default" id="fwp-tf-exp-all" title="Expand all groups">Expand</button><button type="button" class="btn btn-xs btn-default" id="fwp-tf-col-all" title="Collapse all groups">Collapse</button>` : ""}
        </div>
      `);
      $bar.find(".fwp-tf-tab").on("click", function () {
        mode = $(this).attr("data-mode");
        setSavedReportViewMode(mode);
        paintBar();
        applyView();
      });
      $bar.find("#fwp-tf-exp-all").on("click", () => {
        collapsedSet.clear();
        renderActive();
      });
      $bar.find("#fwp-tf-col-all").on("click", () => {
        const rowsNow = (window.frappe && frappe.query_report && Array.isArray(frappe.query_report.data)) ? frappe.query_report.data : [];
        rowsNow.forEach((rw, i) => {
          if (rw && (rw.is_group || (i + 1 < rowsNow.length && Number(rowsNow[i + 1].indent || 0) > Number(rw.indent || 0)))) {
            collapsedSet.add(i);
          }
        });
        renderActive();
      });
    };

    const printGridDoc = (title, period, leftTitle, rightTitle, unitLabel, leftRows, rightRows, leftTotal, rightTotal, isQty) => {
      const fmt = (v) =>
        isQty
          ? Number(v || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
          : window.fwp_ui.fmtCurrency(v, unitLabel);
      const w = window.open("", "_blank", "width=1100,height=740");
      if (!w) { window.print(); return; }
      const rCls = (x) => (x.is_net ? (String(x.label || "").toLowerCase().includes("loss") || Number(x.amount) < 0 ? "loss" : "profit") : (x.is_group ? "grp" : ""));
      const cleanTxt = (s) => cleanRepLabel(s).replace(/[\u2197\u25b8\u25be]/g, "").trim();
      w.document.write(`<!DOCTYPE html><html><head><meta charset="utf-8"><title>${esc(title)}</title>
        <style>body{font-family:Arial,sans-serif;padding:18px;color:#0f2942;}h2{margin:0;color:#0c4a6e;}
        .grid{display:grid;grid-template-columns:1fr 1fr;border:1.5px solid #0284c7;margin-top:10px;}
        .col:first-child{border-right:1.5px solid #0284c7;}.hdr{background:#d2e9fa;font-weight:700;padding:8px 12px;display:flex;justify-content:space-between;border-bottom:1px solid #93c5e6;}
        .row{display:flex;justify-content:space-between;padding:5px 12px;font-size:12px;border-bottom:1px solid #eef6fc;}
        .grp{font-weight:700;background:#f8fcff;}.loss{background:#fee2e2;color:#991b1b;font-weight:700;}.profit{background:#dcfce7;color:#166534;font-weight:700;}.tot{display:flex;justify-content:space-between;padding:9px 12px;background:#eaf5fc;font-weight:800;border-top:2px solid #0284c7;}</style></head>
        <body><h2>${esc(title)}</h2><div>Period: ${esc(period)}</div>
        <div class="grid">
          <div class="col"><div class="hdr"><span>${esc(leftTitle)}</span><span>${esc(isQty ? "Qty" : unitLabel)}</span></div>${(leftRows || []).map((x) => `<div class="row ${rCls(x)}"><span style="padding-left:${Math.min(4, Number(x.indent || 0)) * 12}px;">${esc(cleanTxt(x.label))}</span><span>${fmt(x.amount)}</span></div>`).join("")}<div class="tot"><span>Total</span><span>${fmt(leftTotal)}</span></div></div>
          <div class="col"><div class="hdr"><span>${esc(rightTitle)}</span><span>${esc(isQty ? "Qty" : unitLabel)}</span></div>${(rightRows || []).map((x) => `<div class="row ${rCls(x)}"><span style="padding-left:${Math.min(4, Number(x.indent || 0)) * 12}px;">${esc(cleanTxt(x.label))}</span><span>${fmt(x.amount)}</span></div>`).join("")}<div class="tot"><span>Total</span><span>${fmt(rightTotal)}</span></div></div>
        </div><script>setTimeout(()=>window.print(),300);<\/script></body></html>`);
      w.document.close();
    };

    const renderBackendLR = (d) => {
      const cur = d.currency || "INR";
      const fmt = (v) => window.fwp_ui.fmtCurrency(v, cur);
      const netCls = (r) => {
        if (!r.is_net) return r.is_group ? "is-group" : "";
        const lbl = String(r.label || "").toLowerCase();
        return lbl.includes("loss") || Number(r.amount) < 0 ? "is-net is-loss" : "is-net is-profit";
      };
      const rowHtml = (r, side, idx) => {
        const hasAcc = Boolean(r.account && !String(r.account).startsWith("'"));
        const drillBtn = hasAcc ? `<button type="button" class="fwp-tf-drill-btn" data-acc="${esc(r.account)}" title="Open General Ledger">&#8599;</button>` : "";
        return `<div class="fwp-tf-row ${netCls(r)} ${hasAcc ? "is-drill" : ""}" data-side="${side}" data-idx="${idx}" data-acc="${esc(r.account || "")}" tabindex="${hasAcc ? "0" : "-1"}">
          <span class="fwp-tf-row-lbl" style="padding-left:${Math.min(4, Number(r.indent || 0)) * 14}px;">${esc(r.label)}</span>
          <span style="display:inline-flex;align-items:center;gap:4px;">${drillBtn}<span class="fwp-tf-row-amt">${fmt(r.amount)}</span></span>
        </div>`;
      };
      $container.html(`
        <div class="fwp-tf-wrap">
          <div class="fwp-tf-head">
            <div><strong>${esc(d.company)}</strong> &mdash; ${esc(d.report_name)} (${esc(d.period_label)})</div>
            <div style="display:flex;gap:6px;">
              <button type="button" class="btn btn-xs btn-default" id="fwp-tf-print">&#128424; Print</button>
              <button type="button" class="btn btn-xs btn-default" id="fwp-tf-export">&#11015; Export CSV</button>
            </div>
          </div>
          <div class="fwp-tf-grid">
            <div class="fwp-tf-col">
              <div class="fwp-tf-col-hdr"><span>${esc(d.left_title)}</span><span>Amount (${esc(cur)})</span></div>
              <div class="fwp-tf-rows">${(d.left_rows || []).map((x, i) => rowHtml(x, "L", i)).join("")}</div>
              <div class="fwp-tf-total"><span>Total ${esc(d.left_title)}</span><span>${fmt(d.left_total)}</span></div>
            </div>
            <div class="fwp-tf-col">
              <div class="fwp-tf-col-hdr"><span>${esc(d.right_title)}</span><span>Amount (${esc(cur)})</span></div>
              <div class="fwp-tf-rows">${(d.right_rows || []).map((x, i) => rowHtml(x, "R", i)).join("")}</div>
              <div class="fwp-tf-total"><span>Total ${esc(d.right_title)}</span><span>${fmt(d.right_total)}</span></div>
            </div>
          </div>
        </div>
      `);
      const openLedger = (acc) => {
        if (!acc) return;
        executeDrillTarget({
          kind: "report",
          report: "General Ledger",
          options: { company: d.company || "", account: acc, from_date: d.from_date || "", to_date: d.to_date || "", _fwp_view: mode },
        });
      };
      $container.find(".fwp-tf-row.is-drill").on("click", function () {
        openLedger($(this).attr("data-acc"));
      });
      $container.find(".fwp-tf-drill-btn").on("click", function (e) {
        e.stopPropagation();
        openLedger($(this).attr("data-acc"));
      });
      $container.find("#fwp-tf-export").on("click", () => {
        const rows = [[d.left_title, `Amount (${cur})`, d.right_title, `Amount (${cur})`]];
        const maxLen = Math.max((d.left_rows || []).length, (d.right_rows || []).length);
        for (let i = 0; i < maxLen; i++) {
          const l = (d.left_rows || [])[i] || {};
          const r = (d.right_rows || [])[i] || {};
          rows.push([l.label || "", l.label ? l.amount : "", r.label || "", r.label ? r.amount : ""]);
        }
        rows.push([`Total ${d.left_title}`, d.left_total, `Total ${d.right_title}`, d.right_total]);
        downloadCsvFile(`${d.report_name}_LeftRight`, rows);
      });
      $container.find("#fwp-tf-print").on("click", () =>
        printGridDoc(`${d.company} — ${d.report_name} (Left–Right)`, d.period_label, d.left_title, d.right_title, cur, d.left_rows, d.right_rows, d.left_total, d.right_total)
      );
    };

    const loadBackendLR = async () => {
      $container.html(`<div style="padding:16px;text-align:center;color:#0369a1;background:#f8fcff;border:1px solid #bae6fd;border-radius:10px;">Loading Left&ndash;Right ${esc(rname)}...</div>`);
      const fltVals = getCurrentFilters();
      try {
        const r = await frappe.call({
          method: "fwp_simple_ui.api.get_t_format_statement",
          args: {
            report_name: rname,
            company: fltVals.company || "",
            from_date: fltVals.filter_based_on === "Date Range" ? (fltVals.period_start_date || "") : "",
            to_date: fltVals.filter_based_on === "Date Range" ? (fltVals.period_end_date || "") : "",
            fiscal_year: fltVals.from_fiscal_year || "",
          },
        });
        lastBackendData = r.message || {};
        renderBackendLR(lastBackendData);
      } catch (e) {
        $container.html(`<div style="padding:16px;color:#b91c1c;background:#fef2f2;border:1px solid #fecaca;border-radius:10px;">Could not load Left&ndash;Right view right now. Please check report filters and try again.</div>`);
      }
    };

    const renderClientLR = () => {
      const liveCols = (window.frappe && frappe.query_report && Array.isArray(frappe.query_report.columns)) ? frappe.query_report.columns : [];
      const liveRows = (window.frappe && frappe.query_report && Array.isArray(frappe.query_report.data)) ? frappe.query_report.data : [];
      const spec = resolveLeftRightSpec(rname, liveCols, liveRows);
      if (!spec || spec.kind === "backend") return;
      const fltVals = getCurrentFilters();
      const comp = fltVals.company || frappe.defaults.get_user_default("Company") || "ERPNext";
      const cur = frappe.defaults.get_user_default("currency") || "INR";
      const labelCol = findPrimaryLabelCol(liveCols);
      const numCols = liveCols.filter((c) => !c.hidden && isNumericCol(c));
      const isQtyMode = Boolean(
        spec.isQty ||
        (spec.leftCol && ["Float", "Int"].includes(spec.leftCol.fieldtype) && spec.rightCol && ["Float", "Int"].includes(spec.rightCol.fieldtype))
      );
      const unitHeader = isQtyMode ? "Qty" : `Amount (${cur})`;
      const fmt = (v) =>
        isQtyMode
          ? Number(v || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
          : window.fwp_ui.fmtCurrency(v, cur);

      const leftItems = [];
      const rightItems = [];
      let leftTotal = 0;
      let rightTotal = 0;

      // Detect real parent/group rows accurately (even when reports omit is_group!)
      const hasTree = liveRows.some((x) => x && Number(x.indent || 0) > 0);
      const isParentAt = (i) => {
        const curRw = liveRows[i];
        if (!curRw) return false;
        if (curRw.is_group) return true;
        if (!hasTree) return false;
        const ind = Number(curRw.indent || 0);
        for (let j = i + 1; j < liveRows.length; j++) {
          const nxt = liveRows[j];
          if (!nxt || typeof nxt !== "object") continue;
          const nLbl = cleanRepLabel(labelCol ? nxt[labelCol.fieldname] : (nxt.account_name || nxt.account || ""));
          if (isRowEmptyOrTotal(nxt, nLbl)) continue;
          return Number(nxt.indent || 0) > ind;
        }
        return false;
      };

      liveRows.forEach((rw, rawIdx) => {
        if (!rw || typeof rw !== "object") return;
        const lbl = cleanRepLabel(
          (labelCol ? rw[labelCol.fieldname] : "") ||
          rw.raw_material_code ||
          rw.item_name ||
          rw.item_code ||
          rw.production_item ||
          rw.account_name ||
          rw.account ||
          rw.party ||
          rw.employee_name ||
          rw.employee ||
          rw.bom_no ||
          rw.work_order ||
          ""
        );
        if (isRowEmptyOrTotal(rw, lbl)) return;
        const sub = rw.posting_date ? String(rw.posting_date) : (rw.voucher_no && lbl !== rw.voucher_no ? String(rw.voucher_no) : "");
        const indent = Math.min(4, Number(rw.indent || 0));
        const isGrp = isParentAt(rawIdx);
        const target = resolveDrillTarget(rw, liveCols, fltVals, rname, mode);

        if (spec.kind === "cols") {
          const lv = Number(rw[spec.leftCol.fieldname] || 0);
          const rv = Number(rw[spec.rightCol.fieldname] || 0);
          if (Math.abs(lv) > 0.004) {
            leftItems.push({ label: lbl, sub, indent, is_group: isGrp, amount: lv, target, rawIdx });
            if (!isGrp) leftTotal += lv;
          }
          if (Math.abs(rv) > 0.004) {
            rightItems.push({ label: lbl, sub, indent, is_group: isGrp, amount: rv, target, rawIdx });
            if (!isGrp) rightTotal += rv;
          }
        } else {
          // split_sign or split_root
          const amtCol = numCols[numCols.length - 1];
          const val = amtCol ? Number(rw[amtCol.fieldname] || 0) : 0;
          if (Math.abs(val) < 0.005 && !isGrp) return;
          const item = { label: lbl, sub, indent, is_group: isGrp, amount: Math.abs(val), target, rawIdx };
          const goesLeft = spec.kind === "split_root"
            ? /liabilit|equity|expense|cost/i.test(String(rw.root_type || rw.account || lbl))
            : val < 0;
          if (goesLeft) {
            leftItems.push(item);
            if (!isGrp) leftTotal += Math.abs(val);
          } else {
            rightItems.push(item);
            if (!isGrp) rightTotal += Math.abs(val);
          }
        }
      });

      // Fallback if every row was tagged as group (e.g. collapsed-only summary)
      if (leftItems.length && leftTotal === 0) leftTotal = leftItems.filter((x) => x.indent === 0).reduce((a, b) => a + b.amount, 0);
      if (rightItems.length && rightTotal === 0) rightTotal = rightItems.filter((x) => x.indent === 0).reduce((a, b) => a + b.amount, 0);

      const period = fltVals.from_date && fltVals.to_date ? `${fltVals.from_date} to ${fltVals.to_date}` : (fltVals.from_fiscal_year || "");
      const makeRow = (item, i, side) => `
        <div class="fwp-tf-row ${item.is_group ? "is-group" : ""} ${item.target ? "is-drill" : ""}" data-side="${side}" data-pos="${i}" title="${esc(item.target ? item.target.hint : "")}">
          <span class="fwp-tf-row-lbl" style="padding-left:${item.indent * 14}px;">${esc(item.label)}${item.sub ? `<span class="fwp-tf-row-sub">${esc(item.sub)}</span>` : ""}</span>
          <span style="display:inline-flex;align-items:center;gap:4px;">${item.target ? `<button type="button" class="fwp-tf-drill-btn" tabindex="-1">&#8599;</button>` : ""}<span class="fwp-tf-row-amt">${fmt(item.amount)}</span></span>
        </div>`;

      $container.html(`
        <div class="fwp-tf-wrap">
          <div class="fwp-tf-head">
            <div><strong>${esc(comp)}</strong> &mdash; ${esc(rname)}${period ? ` (${esc(period)})` : ""}</div>
            <div style="display:flex;gap:6px;">
              <button type="button" class="btn btn-xs btn-default" id="fwp-tf-print">&#128424; Print</button>
              <button type="button" class="btn btn-xs btn-default" id="fwp-tf-export">&#11015; Export CSV</button>
            </div>
          </div>
          <div class="fwp-tf-grid">
            <div class="fwp-tf-col">
              <div class="fwp-tf-col-hdr"><span>${esc(spec.leftTitle)}</span><span>${esc(unitHeader)}</span></div>
              <div class="fwp-tf-rows">${leftItems.length ? leftItems.map((x, i) => makeRow(x, i, "L")).join("") : `<div style="padding:14px;color:#64748b;font-size:12px;">No entries on this side.</div>`}</div>
              <div class="fwp-tf-total"><span>Total ${esc(spec.leftTitle)}</span><span>${fmt(leftTotal)}</span></div>
            </div>
            <div class="fwp-tf-col">
              <div class="fwp-tf-col-hdr"><span>${esc(spec.rightTitle)}</span><span>${esc(unitHeader)}</span></div>
              <div class="fwp-tf-rows">${rightItems.length ? rightItems.map((x, i) => makeRow(x, i, "R")).join("") : `<div style="padding:14px;color:#64748b;font-size:12px;">No entries on this side.</div>`}</div>
              <div class="fwp-tf-total"><span>Total ${esc(spec.rightTitle)}</span><span>${fmt(rightTotal)}</span></div>
            </div>
          </div>
        </div>
      `);
      $container.find(".fwp-tf-row.is-drill").on("click", function () {
        const side = $(this).attr("data-side");
        const pos = Number($(this).attr("data-pos"));
        const it = side === "L" ? leftItems[pos] : rightItems[pos];
        if (it && it.target) executeDrillTarget(it.target);
      });
      $container.find("#fwp-tf-export").on("click", () => {
        const rows = [[spec.leftTitle, unitHeader, spec.rightTitle, unitHeader]];
        const maxLen = Math.max(leftItems.length, rightItems.length);
        for (let i = 0; i < maxLen; i++) {
          const l = leftItems[i] || {};
          const r = rightItems[i] || {};
          rows.push([cleanRepLabel(l.label || ""), l.label ? l.amount : "", cleanRepLabel(r.label || ""), r.label ? r.amount : ""]);
        }
        rows.push([`Total ${spec.leftTitle}`, leftTotal, `Total ${spec.rightTitle}`, rightTotal]);
        downloadCsvFile(`${rname}_LeftRight`, rows);
      });
      $container.find("#fwp-tf-print").on("click", () =>
        printGridDoc(`${comp} — ${rname} (Left–Right)`, period, spec.leftTitle, spec.rightTitle, cur, leftItems, rightItems, leftTotal, rightTotal, isQtyMode)
      );
    };

    const renderClassic = () => {
      const liveCols = ((window.frappe && frappe.query_report && Array.isArray(frappe.query_report.columns)) ? frappe.query_report.columns : []).filter((c) => c && !c.hidden);
      const liveRows = (window.frappe && frappe.query_report && Array.isArray(frappe.query_report.data)) ? frappe.query_report.data : [];
      const fltVals = getCurrentFilters();
      const comp = fltVals.company || frappe.defaults.get_user_default("Company") || "ERPNext";
      const cur = frappe.defaults.get_user_default("currency") || "INR";
      const period = fltVals.from_date && fltVals.to_date ? `${fltVals.from_date} to ${fltVals.to_date}` : (fltVals.from_fiscal_year || "");

      if (!liveCols.length || !liveRows.length) {
        $container.html(`<div class="fwp-tf-wrap"><div class="fwp-tf-head"><div><strong>${esc(comp)}</strong> &mdash; ${esc(rname)}</div></div><div style="padding:18px;text-align:center;color:#475569;font-size:12.5px;">No rows for the current filters.</div></div>`);
        return;
      }

      const shownCols = liveCols.slice(0, 9);
      const labelCol = findPrimaryLabelCol(shownCols);
      const hasTree = liveRows.some((x) => x && x.indent !== undefined && Number(x.indent) > 0);
      const totals = {};
      shownCols.forEach((c) => {
        if (isNumericCol(c) && c.fieldtype !== "Percent") totals[c.fieldname] = 0;
      });

      const isClassicSummaryRow = (rw, lbl) => {
        const candidates = [
          lbl,
          rw && rw[shownCols[0] && shownCols[0].fieldname],
          rw && rw.account_name,
          rw && rw.account,
          rw && rw.item_code,
          rw && rw.payment_document,
          rw && rw.party,
        ];
        return candidates.some((v) => {
          const s = cleanRepLabel(v).toLowerCase();
          if (!s) return false;
          return (
            s === "total" ||
            s.startsWith("total ") ||
            s.startsWith("total(") ||
            s === "opening" ||
            s === "closing" ||
            s.startsWith("closing (opening") ||
            s.startsWith("provisional profit") ||
            s.startsWith("profit for the year") ||
            s.startsWith("loss for the year") ||
            s.startsWith("calculated bank statement") ||
            s.startsWith("balance as per") ||
            s.startsWith("amounts not reflected")
          );
        });
      };

      const skipAutoFooter = [
        "Balance Sheet",
        "Profit and Loss Statement",
        "Consolidated Financial Statement",
        "Cash Flow",
        "Bank Reconciliation Statement",
        "Trial Balance",
      ].includes(rname);

      const visibleList = [];
      let hiddenBelowIndent = null;
      liveRows.forEach((rw, idx) => {
        if (!rw || typeof rw !== "object") return;
        const ind = Number(rw.indent || 0);
        if (hiddenBelowIndent !== null) {
          if (ind > hiddenBelowIndent) return;
          hiddenBelowIndent = null;
        }
        const lblRaw = labelCol ? rw[labelCol.fieldname] : "";
        const lbl = cleanRepLabel(lblRaw);
        const isGroup = Boolean(rw.is_group || (idx + 1 < liveRows.length && liveRows[idx + 1] && Number(liveRows[idx + 1].indent || 0) > ind));
        const isTotalRow = isClassicSummaryRow(rw, lbl);
        if (!skipAutoFooter && (!hasTree || ind === 0) && !isTotalRow) {
          Object.keys(totals).forEach((k) => {
            totals[k] += Number(rw[k] || 0);
          });
        }
        const target = isTotalRow ? null : resolveDrillTarget(rw, liveCols, fltVals, rname, mode);
        visibleList.push({ rw, idx, ind, isGroup, isTotalRow, target });
        if (isGroup && collapsedSet.has(idx)) {
          hiddenBelowIndent = ind;
        }
      });

      const thead = shownCols.map((c) => `<th class="${isNumericCol(c) ? "num" : ""}">${esc(c.label || c.fieldname)}</th>`).join("") + `<th style="width:32px;"></th>`;
      const tbody = visibleList.map((entry, vIdx) => {
        const { rw, idx, ind, isGroup, isTotalRow, target } = entry;
        const lowLbl = cleanRepLabel(labelCol ? rw[labelCol.fieldname] : "").toLowerCase();
        const cls = [
          isTotalRow ? "is-net" : (isGroup ? "is-group" : ""),
          isTotalRow && lowLbl.includes("loss") ? "is-loss" : (isTotalRow && lowLbl.includes("profit") ? "is-profit" : ""),
          target || isGroup ? "is-drill" : "",
          vIdx === focusedIdx ? "is-focused" : "",
        ].filter(Boolean).join(" ");
        const cells = shownCols.map((c) => {
          const isLbl = labelCol && c.fieldname === labelCol.fieldname;
          const formatted = formatRepVal(rw[c.fieldname], c, cur, rw);
          if (isLbl) {
            const expBtn = isGroup ? `<button type="button" class="fwp-tf-exp-btn" data-idx="${idx}" title="${collapsedSet.has(idx) ? "Expand" : "Collapse"}">${collapsedSet.has(idx) ? "&#9656;" : "&#9662;"}</button>` : "";
            return `<td><span class="fwp-tf-row-lbl" style="padding-left:${Math.min(4, ind) * 14}px;">${expBtn}${esc(formatted)}</span></td>`;
          }
          return `<td class="${isNumericCol(c) ? "num" : ""}">${esc(formatted)}</td>`;
        }).join("");
        const actionTd = `<td>${target ? `<button type="button" class="fwp-tf-drill-btn" data-vidx="${vIdx}" title="${esc(target.hint)}">&#8599;</button>` : ""}</td>`;
        return `<tr class="${cls}" data-vidx="${vIdx}" data-idx="${idx}" data-isgrp="${isGroup ? "1" : "0"}" title="${esc(target ? target.hint : "")}">${cells}${actionTd}</tr>`;
      }).join("");

      const tfoot = skipAutoFooter
        ? `<td colspan="${shownCols.length + 1}" style="font-size:11.5px;font-weight:600;color:#475569;">${visibleList.length} rows (statement totals shown above)</td>`
        : shownCols.map((c, ci) => {
            if (ci === 0 && !isNumericCol(c)) return `<td>Total (${visibleList.length} rows)</td>`;
            if (Object.prototype.hasOwnProperty.call(totals, c.fieldname)) {
              return `<td class="num">${esc(formatRepVal(totals[c.fieldname], c, cur, null))}</td>`;
            }
            return `<td></td>`;
          }).join("") + `<td></td>`;

      $container.html(`
        <div class="fwp-tf-wrap">
          <div class="fwp-tf-head">
            <div><strong>${esc(comp)}</strong> &mdash; ${esc(rname)}${period ? ` (${esc(period)})` : ""} &middot; <span style="opacity:.88;">Classic Format</span></div>
            <div style="display:flex;gap:6px;">
              <button type="button" class="btn btn-xs btn-default" id="fwp-cl-print">&#128424; Print</button>
              <button type="button" class="btn btn-xs btn-default" id="fwp-cl-export">&#11015; Export CSV</button>
            </div>
          </div>
          <div class="fwp-cl-table-wrap" tabindex="0">
            <table class="fwp-cl-table">
              <thead><tr>${thead}</tr></thead>
              <tbody>${tbody}</tbody>
              <tfoot><tr>${tfoot}</tr></tfoot>
            </table>
          </div>
        </div>
      `);

      $container.find(".fwp-tf-exp-btn").on("click", function (e) {
        e.stopPropagation();
        const rawI = Number($(this).attr("data-idx"));
        if (collapsedSet.has(rawI)) collapsedSet.delete(rawI);
        else collapsedSet.add(rawI);
        renderClassic();
      });
      $container.find(".fwp-tf-drill-btn").on("click", function (e) {
        e.stopPropagation();
        const vi = Number($(this).attr("data-vidx"));
        const ent = visibleList[vi];
        if (ent && ent.target) executeDrillTarget(ent.target);
      });
      $container.find(".fwp-cl-table tbody tr").on("click", function () {
        const vi = Number($(this).attr("data-vidx"));
        focusedIdx = vi;
        const ent = visibleList[vi];
        if (!ent) return;
        if (ent.isGroup) {
          if (collapsedSet.has(ent.idx)) collapsedSet.delete(ent.idx);
          else collapsedSet.add(ent.idx);
          renderClassic();
        } else if (ent.target) {
          executeDrillTarget(ent.target);
        }
      });
      // Fast desktop keyboard navigation inside Classic Format!
      $container.find(".fwp-cl-table-wrap").on("keydown", (e) => {
        if (!visibleList.length) return;
        if (e.key === "ArrowDown") {
          e.preventDefault();
          focusedIdx = Math.min(visibleList.length - 1, focusedIdx + 1);
          renderClassic();
          $container.find(".fwp-cl-table-wrap").focus();
        } else if (e.key === "ArrowUp") {
          e.preventDefault();
          focusedIdx = Math.max(0, focusedIdx - 1);
          renderClassic();
          $container.find(".fwp-cl-table-wrap").focus();
        } else if (e.key === " " && focusedIdx >= 0 && visibleList[focusedIdx] && visibleList[focusedIdx].isGroup) {
          e.preventDefault();
          const ri = visibleList[focusedIdx].idx;
          if (collapsedSet.has(ri)) collapsedSet.delete(ri);
          else collapsedSet.add(ri);
          renderClassic();
          $container.find(".fwp-cl-table-wrap").focus();
        } else if (e.key === "Enter" && focusedIdx >= 0 && visibleList[focusedIdx]) {
          e.preventDefault();
          const ent = visibleList[focusedIdx];
          if (ent.target) executeDrillTarget(ent.target);
          else if (ent.isGroup) {
            if (collapsedSet.has(ent.idx)) collapsedSet.delete(ent.idx);
            else collapsedSet.add(ent.idx);
            renderClassic();
          }
        }
      });
      $container.find("#fwp-cl-export").on("click", () => {
        const hdrs = shownCols.map((c) => cleanRepLabel(c.label || c.fieldname));
        const rows = [hdrs, ...visibleList.map((e) => shownCols.map((c) => cleanRepLabel(e.rw[c.fieldname]).replace(/[\u2197\u25b8\u25be]/g, "").trim()))];
        downloadCsvFile(`${rname}_Classic`, rows);
      });
      $container.find("#fwp-cl-print").on("click", () => {
        const w = window.open("", "_blank", "width=1100,height=740");
        if (!w) { window.print(); return; }
        // Strip interactive drill/expand arrows and trailing action column for crisp clean prints!
        const $printClone = $container.find(".fwp-cl-table-wrap").clone();
        $printClone.find(".fwp-tf-drill-btn, .fwp-tf-exp-btn").remove();
        $printClone.find("table tr").each((_, tr) => {
          $(tr).children("th:last-child, td:last-child").remove();
        });
        w.document.write(`<!DOCTYPE html><html><head><meta charset="utf-8"><title>${esc(rname)} - Classic</title>
          <style>body{font-family:Arial,sans-serif;padding:18px;color:#0f2942;}h2{margin:0;color:#0c4a6e;}
          table{width:100%;border-collapse:collapse;margin-top:10px;font-size:11.5px;}
          th{background:#d2e9fa;color:#0c4a6e;padding:7px;border:1px solid #93c5e6;text-align:left;}
          td{padding:5px 7px;border:1px solid #e2eff9;} .num{text-align:right;} .grp{font-weight:700;background:#eef6fc;}
          tfoot td{background:#eaf5fc;font-weight:800;border-top:2px solid #0284c7;}</style></head>
          <body><h2>${esc(comp)} — ${esc(rname)} (Classic Format)</h2><div>Period: ${esc(period)}</div>
          ${$printClone.html()}
          <script>setTimeout(()=>window.print(),300);<\/script></body></html>`);
        w.document.close();
      });
    };

    const renderActive = () => {
      if (mode === "classic") {
        renderClassic();
      } else if (mode === "leftright") {
        if (lrSpec && lrSpec.kind === "backend") loadBackendLR();
        else renderClientLR();
      }
    };

    const applyView = () => {
      placeAboveTable($bar, $container);
      // ONLY hide/show the data table wrapper + orphaned native Expand/Collapse All footer — NEVER hide Filters, Saved Views, Chart or KPI Summary!
      const $tableWrap = $body.find(".report-wrapper");
      const $orphanTreeBtns = $body.find(".tree-footer, .report-footer").filter((_, el) => /collapse all|expand all/i.test(el.textContent || ""));
      if (mode === "standard") {
        $container.hide();
        $tableWrap.show();
        $orphanTreeBtns.show();
      } else {
        $tableWrap.hide();
        $orphanTreeBtns.hide();
        $container.show();
        renderActive();
      }
      paintBar();
    };

    window.fwp_ui._activeRepRefresh = () => {
      const rtNow = frappe.get_route ? frappe.get_route() : [];
      if (rtNow[0] !== "query-report" || rtNow[1] !== rname) return;
      placeAboveTable($bar, $container);
      if (mode !== "standard") applyView();
      else paintBar();
    };

    paintBar();
    applyView();
  }

  window.fwp_ui.openFeatureGuideModal = openFeatureGuideModal;
  window.fwp_ui.openOptionFinderModal = openOptionFinderModal;
  window.fwp_ui.openAskAiModal = openAskAiModal;
  window.fwp_ui.openAiSettingsModal = openAiSettingsModal;
  window.fwp_ui.injectUniversalActionButtons = injectUniversalActionButtons;
  window.fwp_ui.injectTFormatSwitcher = injectTFormatSwitcher;

  $(document).on("toolbar_setup", () => {
    installSafeLinkCreateTop();
    loadPrefs();
  });
  $(document).on("page-change", () => {
    installSafeLinkCreateTop();
    if (window.fwp_ui.loaded) {
      injectNavbarControls();
      renderAppSidebar();
      maybeRedirectHome();
    }
    injectProfileDropdownToggle();
    if (window.fwp_ui.prefs.simple_mode) {
      setTimeout(injectUniversalActionButtons, 350);
      if (window.location.pathname.startsWith("/app/query-report/")) {
        const runRepHooks = () => {
          attachSavedReportBar();
          injectTFormatSwitcher();
        };
        setTimeout(runRepHooks, 450);
        setTimeout(runRepHooks, 1300);
        setTimeout(runRepHooks, 2600);
      }
    }
  });
  $(document).on("form-refresh", (_e, frm) => {
    if (window.fwp_ui.prefs.simple_mode && frm && frm.doctype) {
      setTimeout(() => {
        if (window.cur_frm !== frm && (!frm.$wrapper || !frm.$wrapper.is(":visible"))) return;
        ensureEwayButtonOrTab(frm);
        reorderFormTabs(frm);
        reorderTotalsSection(frm);
        attachTabSwitchHook(frm);
        attachSectionMemory(frm);
        applyMoreFieldsPrefs(frm);
        injectCompactFormToggle(frm);
        injectUniversalActionButtons();
      }, 150);
    }
  });
  if (window.frappe && frappe.after_ajax) {
    frappe.after_ajax(() => {
      if (!window.fwp_ui.loaded) loadPrefs();
    });
  }
})();
