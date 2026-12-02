# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Shipment"), "fieldname": "name", "fieldtype": "Link", "options": "Trade Shipment", "width": 140},
		{"label": _("Date"), "fieldname": "posting_date", "fieldtype": "Date", "width": 95},
		{"label": _("Supplier"), "fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "width": 150},
		{"label": _("Incoterm"), "fieldname": "incoterm", "fieldtype": "Data", "width": 70},
		{"label": _("Customs Value (CIF)"), "fieldname": "customs_value", "fieldtype": "Currency", "width": 130},
		{"label": _("Est. Duty"), "fieldname": "estimated_customs_duty", "fieldtype": "Currency", "width": 110},
		{"label": _("Actual Duty"), "fieldname": "actual_duty", "fieldtype": "Currency", "width": 110},
		{"label": _("Duty Difference"), "fieldname": "duty_diff", "fieldtype": "Currency", "width": 110},
		{"label": _("Est. Import VAT"), "fieldname": "estimated_import_vat", "fieldtype": "Currency", "width": 120},
		{"label": _("Actual Import VAT"), "fieldname": "actual_vat", "fieldtype": "Currency", "width": 120},
		{"label": _("VAT Difference"), "fieldname": "vat_diff", "fieldtype": "Currency", "width": 110},
	]
	conditions = {"direction": "Import"}
	if filters.get("company"):
		conditions["company"] = filters.company
	if filters.get("from_date") and filters.get("to_date"):
		conditions["posting_date"] = ["between", (filters.from_date, filters.to_date)]
	rows = frappe.get_all("Trade Shipment", filters=conditions, order_by="posting_date desc",
		fields=["name", "posting_date", "supplier", "incoterm", "customs_value", "estimated_customs_duty", "estimated_import_vat"])
	for r in rows:
		costs = frappe.get_all("Trade Shipment Cost", filters={"parent": r.name, "parenttype": "Trade Shipment",
			"cost_type": ["in", ["Customs Duty", "Import VAT"]], "purchase_invoice": ["is", "set"]}, fields=["cost_type", "actual_amount"])
		r.actual_duty = sum(flt(c.actual_amount) for c in costs if c.cost_type == "Customs Duty")
		r.actual_vat = sum(flt(c.actual_amount) for c in costs if c.cost_type == "Import VAT")
		r.duty_diff = flt(r.actual_duty - flt(r.estimated_customs_duty), 2) if r.actual_duty else None
		r.vat_diff = flt(r.actual_vat - flt(r.estimated_import_vat), 2) if r.actual_vat else None
	return columns, rows
