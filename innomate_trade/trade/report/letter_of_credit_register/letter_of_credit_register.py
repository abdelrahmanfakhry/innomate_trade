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
		{"label": _("LC"), "fieldname": "name", "fieldtype": "Link", "options": "Letter of Credit", "width": 130},
		{"label": _("LC No."), "fieldname": "lc_no", "fieldtype": "Data", "width": 130},
		{"label": _("Type"), "fieldname": "lc_type", "fieldtype": "Data", "width": 70},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 90},
		{"label": _("Bank"), "fieldname": "bank", "fieldtype": "Link", "options": "Bank", "width": 130},
		{"label": _("Party"), "fieldname": "party", "fieldtype": "Data", "width": 170},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 70},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Utilized"), "fieldname": "utilized_amount", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Balance"), "fieldname": "balance_amount", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Issue Date"), "fieldname": "issue_date", "fieldtype": "Date", "width": 95},
		{"label": _("Latest Shipment"), "fieldname": "latest_shipment_date", "fieldtype": "Date", "width": 110},
		{"label": _("Expiry"), "fieldname": "expiry_date", "fieldtype": "Date", "width": 95},
		{"label": _("Days to Expiry"), "fieldname": "days_to_expiry", "fieldtype": "Int", "width": 100},
	]


def get_data(filters):
	conditions = {}
	for key in ("company", "lc_type", "status", "bank"):
		if filters.get(key):
			conditions[key] = filters.get(key)
	rows = frappe.get_all(
		"Letter of Credit",
		filters=conditions,
		fields=["name", "lc_no", "lc_type", "status", "bank", "supplier", "customer", "currency", "amount",
				"utilized_amount", "balance_amount", "issue_date", "latest_shipment_date", "expiry_date"],
		order_by="expiry_date asc",
	)
	for r in rows:
		r.party = r.supplier if r.lc_type == "Import" else r.customer
		r.days_to_expiry = date_diff(getdate(r.expiry_date), getdate(today())) if r.expiry_date else None
	return rows
