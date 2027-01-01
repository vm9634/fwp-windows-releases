app_name = "fwp_simple_ui"
app_title = "FWP Simple UI"
app_publisher = "FWP Windows Platform"
app_description = "Optional Simple Business Mode, Day Book, All Masters, All Reports Hub, and Indian Business Starter Presets."
app_email = "dev@fwp-local.invalid"
app_license = "GPL-3.0"

required_apps = ["frappe", "erpnext"]

# Always load stylesheet & JS into Desk so the top-right User Profile toggle
# (tick/untick Simple Business Mode) and Setup Wizard width fix (FWP-018) work
# even when Simple Business Mode is OFF (default). Version query busts browser cache.
app_include_css = ["/assets/fwp_simple_ui/css/fwp_simple_ui.css?v=0.9.19"]
app_include_js = ["/assets/fwp_simple_ui/js/fwp_simple_ui.js?v=0.9.19"]

# Idempotent setup: creates User custom fields (default OFF) & Indian starter lists.
after_install = "fwp_simple_ui.setup.after_install"
after_migrate = "fwp_simple_ui.setup.after_migrate"

