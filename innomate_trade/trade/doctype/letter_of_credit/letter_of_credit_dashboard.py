from frappe import _


def get_data():
	return {
		"fieldname": "custom_letter_of_credit",
		"non_standard_fieldnames": {"Trade Shipment": "letter_of_credit"},
		"transactions": [
			{"label": _("Orders"), "items": ["Purchase Order", "Sales Order"]},
			{"label": _("Shipments"), "items": ["Trade Shipment"]},
		],
	}
