from frappe import _


def get_data():
	return {
		"fieldname": "custom_trade_shipment",
		"transactions": [
			{"label": _("Buying"), "items": ["Purchase Order", "Purchase Receipt", "Purchase Invoice"]},
			{"label": _("Selling"), "items": ["Sales Order", "Delivery Note", "Sales Invoice"]},
			{"label": _("Accounting"), "items": ["Landed Cost Voucher", "Journal Entry"]},
		],
	}
