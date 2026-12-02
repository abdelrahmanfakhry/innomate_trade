app_name = "innomate_trade"
app_title = "Innomate Trade"
app_publisher = "Innomate"
app_description = "Import & export management for manufacturers on ERPNext: shipments, customs, ACI, demurrage, letters of credit and landed cost"
app_email = ""
app_license = "mit"

required_apps = ["erpnext"]

# Installation
# ------------
before_install = "innomate_trade.setup.install.before_install"
after_install = "innomate_trade.setup.install.after_install"
after_migrate = "innomate_trade.setup.install.after_migrate"
before_uninstall = "innomate_trade.setup.install.before_uninstall"
setup_wizard_complete = "innomate_trade.setup.install.after_setup_wizard"

# Desk assets: hover glossary for abbreviations (all trade forms, reports, lists)
app_include_js = ["/assets/innomate_trade/js/innomate_trade.js"]

# Client scripts on standard DocTypes
# -----------------------------------
doctype_js = {
	"Purchase Order": "public/js/purchase_order.js",
	"Sales Order": "public/js/sales_order.js",
}

# Document events
# ---------------
doc_events = {
	"Purchase Invoice": {
		"on_submit": "innomate_trade.shipment_core.events.purchase_invoice_on_submit",
		"on_cancel": "innomate_trade.shipment_core.events.purchase_invoice_on_cancel",
	},
	"Purchase Receipt": {
		"on_submit": "innomate_trade.shipment_core.events.purchase_receipt_on_submit",
		"on_cancel": "innomate_trade.shipment_core.events.purchase_receipt_on_cancel",
	},
	"Delivery Note": {
		"on_submit": "innomate_trade.shipment_core.events.delivery_note_on_change",
		"on_cancel": "innomate_trade.shipment_core.events.delivery_note_on_change",
	},
	"Landed Cost Voucher": {
		"on_submit": "innomate_trade.shipment_core.events.landed_cost_voucher_on_submit",
		"on_cancel": "innomate_trade.shipment_core.events.landed_cost_voucher_on_cancel",
	},
}

# Scheduled tasks
# ---------------
scheduler_events = {
	"daily": [
		"innomate_trade.shipment_core.alerts.send_daily_alerts",
		"innomate_trade.trade.doctype.letter_of_credit.letter_of_credit.mark_expired_lcs",
	],
}
