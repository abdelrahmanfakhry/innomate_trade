# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import date_diff, getdate, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"label": _("Shipment"), "fieldname": "name", "fieldtype": "Link", "options": "Trade Shipment", "width": 150},
		{"label": _("Direction"), "fieldname": "direction", "fieldtype": "Data", "width": 80},
		{"label": _("Mode"), "fieldname": "mode", "fieldtype": "Data", "width": 60},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Party"), "fieldname": "party", "fieldtype": "Data", "width": 170},
		{"label": _("POL"), "fieldname": "port_of_loading", "fieldtype": "Link", "options": "Trade Port", "width": 90},
		{"label": _("POD"), "fieldname": "port_of_discharge", "fieldtype": "Link", "options": "Trade Port", "width": 90},
		{"label": _("ETD"), "fieldname": "etd", "fieldtype": "Date", "width": 95},
		{"label": _("ETA"), "fieldname": "eta", "fieldtype": "Date", "width": 95},
		{"label": _("Days to ETA"), "fieldname": "days_to_eta", "fieldtype": "Int", "width": 90},
		{"label": _("BL / AWB"), "fieldname": "bl", "fieldtype": "Data", "width": 130},
		{"label": _("ACID No."), "fieldname": "acid_no", "fieldtype": "Data", "width": 120},
		{"label": _("D/O Released"), "fieldname": "do_release_date", "fieldtype": "Date", "width": 100},
		{"label": _("Demurrage"), "fieldname": "total_demurrage_amount", "fieldtype": "Currency", "width": 110},
	]


def get_data(filters):
	conditions = {"status": ["not in", ("Closed", "Received", "BL Released")]}
	for key in ("company", "direction", "mode"):
		if filters.get(key):
			conditions[key] = filters.get(key)

	rows = frappe.get_all(
		"Trade Shipment",
		filters=conditions,
		fields=["name", "direction", "mode", "status", "supplier", "customer", "port_of_loading",
				"port_of_discharge", "etd", "eta", "mbl_no", "hbl_no", "acid_no", "do_release_date",
				"total_demurrage_amount"],
		order_by="eta asc",
	)
	for r in rows:
		r.party = r.supplier if r.direction == "Import" else r.customer
		r.bl = r.hbl_no or r.mbl_no
		r.days_to_eta = date_diff(getdate(r.eta), getdate(today())) if r.eta else None
	return rows
