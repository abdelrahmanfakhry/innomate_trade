# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Supplier"), "fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "width": 180},
		{"label": _("Cost Type"), "fieldname": "cost_type", "fieldtype": "Data", "width": 130},
		{"label": _("Shipments"), "fieldname": "shipments", "fieldtype": "Int", "width": 90},
		{"label": _("Invoiced Lines"), "fieldname": "invoiced", "fieldtype": "Int", "width": 100},
		{"label": _("Estimated"), "fieldname": "estimated", "fieldtype": "Currency", "width": 120},
		{"label": _("Actual"), "fieldname": "actual", "fieldtype": "Currency", "width": 120},
		{"label": _("Variance"), "fieldname": "variance", "fieldtype": "Currency", "width": 110},
		{"label": _("Variance %"), "fieldname": "variance_pct", "fieldtype": "Percent", "width": 90},
	]
	conditions = {}
	if filters.get("company"):
		conditions["company"] = filters.company
	if filters.get("from_date") and filters.get("to_date"):
		conditions["posting_date"] = ["between", (filters.from_date, filters.to_date)]
	ships = frappe.get_all("Trade Shipment", filters=conditions, pluck="name")
	groups = {}
	if ships:
		for c in frappe.get_all("Trade Shipment Cost", filters={"parent": ["in", ships], "parenttype": "Trade Shipment",
				"supplier": ["is", "set"]}, fields=["parent", "supplier", "cost_type", "estimated_amount", "actual_amount", "purchase_invoice"]):
			g = groups.setdefault((c.supplier, c.cost_type or _("Other")), {"ships": set(), "invoiced": 0, "est": 0, "act": 0, "est_inv": 0})
			g["ships"].add(c.parent)
			g["est"] += flt(c.estimated_amount)
			if c.purchase_invoice:
				g["invoiced"] += 1
				g["act"] += flt(c.actual_amount)
				g["est_inv"] += flt(c.estimated_amount)
	data = []
	for (supplier, cost_type), g in sorted(groups.items()):
		variance = g["act"] - g["est_inv"]
		data.append({"supplier": supplier, "cost_type": cost_type, "shipments": len(g["ships"]), "invoiced": g["invoiced"],
			"estimated": g["est"], "actual": g["act"], "variance": variance,
			"variance_pct": flt(variance / g["est_inv"] * 100, 1) if g["est_inv"] else None})
	return columns, data
