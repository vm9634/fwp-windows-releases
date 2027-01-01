frappe.pages["fwp-home"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: "Home Dashboard",
    single_column: false,
  });

  page.set_title("Home Dashboard");
  document.title = "Home Dashboard";
  const $root = $('<div class="fwp-split-shell"></div>').appendTo(page.body);
  let activeTab = "overview";
  let subHidden = false;

  let lastSummary = null;
  let _homeSeq = 0;
  async function render(forceRefresh = false) {
    let s = lastSummary;
    if (!s || forceRefresh) {
      const seq = ++_homeSeq;
      const r = await frappe.call({ method: "fwp_simple_ui.api.get_home_summary" });
      if (seq !== _homeSeq) return;
      s = r.message || {};
      lastSummary = s;
    }
    const fmt = (v) => window.fwp_ui.fmtCurrency(v, s.currency || "INR");

    $root.toggleClass("fwp-sub-hidden", subHidden);
    let mainHtml = "";
    if (activeTab === "overview") {
      mainHtml = `
        <div class="fwp-kpi-grid">
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Today Sales</div><div class="fwp-kpi-value">${fmt(s.today_sales)}</div></div>
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">To Receive</div><div class="fwp-kpi-value" style="color:#047857;">${fmt(s.receivable)}</div></div>
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">To Pay</div><div class="fwp-kpi-value" style="color:#b45309;">${fmt(s.payable)}</div></div>
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Draft Bills</div><div class="fwp-kpi-value">${s.draft_bills || 0}</div></div>
        </div>
        <div class="fwp-section-card">
          <div class="fwp-section-title"><span>Quick Actions</span></div>
          <div class="fwp-quick-grid">
            <button class="fwp-quick-btn" data-act="si"><span>+ Sales Invoice</span><span class="fwp-badge">F8</span></button>
            <button class="fwp-quick-btn" data-act="pi"><span>+ Purchase Bill</span><span class="fwp-badge">F9</span></button>
            <button class="fwp-quick-btn" data-act="rec"><span>+ Receipt</span><span class="fwp-badge">F6</span></button>
            <button class="fwp-quick-btn" data-act="pay"><span>+ Payment</span><span class="fwp-badge">F5</span></button>
            <button class="fwp-quick-btn" data-act="jv"><span>+ Journal / Contra</span><span class="fwp-badge">F4</span></button>
            <button class="fwp-quick-btn" data-act="db"><span>Day Book</span></button>
            <button class="fwp-quick-btn" data-act="mst"><span>All Masters</span></button>
            <button class="fwp-quick-btn" data-act="rep"><span>All Reports</span></button>
          </div>
        </div>`;
    } else if (activeTab === "quick") {
      mainHtml = `
        <div class="fwp-section-card">
          <div class="fwp-quick-grid">
            <button class="fwp-quick-btn" data-act="cust"><span>+ Customer</span></button>
            <button class="fwp-quick-btn" data-act="supp"><span>+ Supplier</span></button>
            <button class="fwp-quick-btn" data-act="item"><span>+ Item / Service</span></button>
            <button class="fwp-quick-btn" data-act="qtn"><span>+ Quotation</span></button>
            <button class="fwp-quick-btn" data-act="so"><span>+ Sales Order</span></button>
            <button class="fwp-quick-btn" data-act="mr"><span>+ Requisition</span></button>
            <button class="fwp-quick-btn" data-act="po"><span>+ Purchase Order</span></button>
            <button class="fwp-quick-btn" data-act="exp"><span>+ Expense Claim</span></button>
            <button class="fwp-quick-btn" data-act="lcv"><span>+ Landed Cost</span></button>
          </div>
        </div>`;
    } else {
      mainHtml = `
        <div class="fwp-kpi-grid">
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Pending Sales Orders</div><div class="fwp-kpi-value">${s.pending_so || 0}</div></div>
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Pending Purchase Orders</div><div class="fwp-kpi-value">${s.pending_po || 0}</div></div>
          <div class="fwp-kpi-card"><div class="fwp-kpi-label">Draft Bills</div><div class="fwp-kpi-value">${s.draft_bills || 0}</div></div>
        </div>`;
    }

    $root.html(`
      <aside class="fwp-left-tabs">
        <div class="fwp-left-tab-hdr">
          <span>Home</span>
          <button type="button" class="fwp-rail-hide-btn" id="fwp-h-hide-sub" title="Hide Tabs" style="width:22px;height:22px;font-size:12px;">&#8249;</button>
        </div>
        <button type="button" class="fwp-left-tab ${activeTab === "overview" ? "active" : ""}" data-tab="overview"><span>Overview</span></button>
        <button type="button" class="fwp-left-tab ${activeTab === "quick" ? "active" : ""}" data-tab="quick"><span>Quick Entry</span></button>
        <button type="button" class="fwp-left-tab ${activeTab === "alerts" ? "active" : ""}" data-tab="alerts"><span>Alerts</span></button>
      </aside>
      <div class="fwp-split-main">
        ${subHidden ? `<div class="fwp-subtab-toggle-row"><button type="button" class="fwp-show-sub-btn" id="fwp-h-show-sub">&#9776; Tabs</button></div>` : ""}
        ${mainHtml}
      </div>
    `);

    $root.find("#fwp-h-hide-sub").on("click", () => {
      subHidden = true;
      render();
    });
    $root.find("#fwp-h-show-sub").on("click", () => {
      subHidden = false;
      render();
    });
    $root.find(".fwp-left-tab").on("click", function () {
      activeTab = $(this).data("tab");
      render();
    });

    const actions = {
      si: () => frappe.new_doc("Sales Invoice"),
      pi: () => frappe.new_doc("Purchase Invoice"),
      rec: () => frappe.new_doc("Payment Entry", { payment_type: "Receive" }),
      pay: () => frappe.new_doc("Payment Entry", { payment_type: "Pay" }),
      jv: () => frappe.new_doc("Journal Entry"),
      cust: () => frappe.new_doc("Customer"),
      supp: () => frappe.new_doc("Supplier"),
      item: () => frappe.new_doc("Item"),
      qtn: () => frappe.new_doc("Quotation"),
      so: () => frappe.new_doc("Sales Order"),
      mr: () => frappe.new_doc("Material Request"),
      po: () => frappe.new_doc("Purchase Order"),
      exp: () => frappe.new_doc("Expense Claim"),
      lcv: () => frappe.new_doc("Landed Cost Voucher"),
      db: () => frappe.set_route("fwp-day-book"),
      mst: () => frappe.set_route("fwp-all-masters"),
      rep: () => frappe.set_route("fwp-all-reports"),
    };
    $root.find("[data-act]").on("click", function () {
      const fn = actions[$(this).data("act")];
      if (fn) fn();
    });
  }

  page.set_primary_action("Refresh", () => render(true));
  render(true);
};
