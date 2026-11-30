# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"label": _("Shipment"), "fieldname": "name", "fieldtype": "Link", "options": "Trade Shipment", "width": 150},
		{"label": _("Date"), "fieldname": "posting_date", "fieldtype": "Date", "width": 95},
		{"label": _("Direction"), "fieldname": "direction", "fieldtype": "Data", "width": 80},
		{"label": _("Mode"), "fieldname": "mode", "fieldtype": "Data", "width": 60},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Party"), "fieldname": "party", "fieldtype": "Data", "width": 170},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 70},
		{"label": _("Invoice Value"), "fieldname": "invoice_value", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Estimated Cost"), "fieldname": "total_estimated_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Actual Cost"), "fieldname": "total_actual_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Variance"), "fieldname": "cost_variance", "fieldtype": "Currency", "width": 110},
		{"label": _("Cost % of Value"), "fieldname": "cost_percent_of_value", "fieldtype": "Percent", "width": 100},
		{"label": _("Landed Cost Factor"), "fieldname": "landed_cost_factor", "fieldtype": "Float", "precision": 4, "width": 110},
		{"label": _("Est. Duty + VAT"), "fieldname": "total_estimated_taxes", "fieldtype": "Currency", "width": 120},
		{"label": _("Demurrage (calc.)"), "fieldname": "total_demurrage_amount", "fieldtype": "Currency", "width": 120},
		{"label": _("Chargeable Wt (kg)"), "fieldname": "chargeable_weight", "fieldtype": "Float", "width": 110},
		{"label": _("CBM"), "fieldname": "total_cbm", "fieldtype": "Float", "width": 80},
		{"label": _("Cost / kg"), "fieldname": "cost_per_kg", "fieldtype": "Currency", "width": 100},
	]


def get_data(filters):
	conditions = {}
	for key in ("company", "direction", "mode", "status"):
		if filters.get(key):
			conditions[key] = filters.get(key)
	if filters.get("from_date") and filters.get("to_date"):
		conditions["posting_date"] = ["between", (filters.from_date, filters.to_date)]

	rows = frappe.get_all(
		"Trade Shipment",
		filters=conditions,
		fields=["name", "posting_date", "direction", "mode", "status", "supplier", "customer", "currency",
				"invoice_value", "total_estimated_cost", "total_actual_cost", "cost_variance",
				"total_demurrage_amount", "chargeable_weight", "total_cbm", "cost_percent_of_value",
				"landed_cost_factor", "total_estimated_taxes"],
		order_by="posting_date desc",
	)
	for r in rows:
		r.party = r.supplier if r.direction == "Import" else r.customer
		cost = flt(r.total_actual_cost) or flt(r.total_estimated_cost)
		r.cost_per_kg = flt(cost / r.chargeable_weight, 2) if flt(r.chargeable_weight) else None
	return rows
