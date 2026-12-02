# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Shipment"), "fieldname": "shipment", "fieldtype": "Link", "options": "Trade Shipment", "width": 140},
		{"label": _("Purchase Order"), "fieldname": "purchase_order", "fieldtype": "Link", "options": "Purchase Order", "width": 140},
		{"label": _("Item"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 150},
		{"label": _("Qty"), "fieldname": "qty", "fieldtype": "Float", "width": 80},
		{"label": _("UOM"), "fieldname": "uom", "fieldtype": "Data", "width": 60},
		{"label": _("Purchase Rate"), "fieldname": "base_net_rate", "fieldtype": "Currency", "width": 120},
		{"label": _("Customs Duty %"), "fieldname": "duty", "fieldtype": "Percent", "width": 100},
		{"label": _("Landed Cost Factor"), "fieldname": "factor", "fieldtype": "Float", "precision": 4, "width": 110},
		{"label": _("Landed Unit Cost"), "fieldname": "landed_rate", "fieldtype": "Currency", "width": 120},
		{"label": _("Landed Amount"), "fieldname": "landed_amount", "fieldtype": "Currency", "width": 130},
	]
	conditions = {"direction": "Import"}
	for key in ("company", "supplier"):
		if filters.get(key):
			conditions[key] = filters.get(key)
	if filters.get("from_date") and filters.get("to_date"):
		conditions["posting_date"] = ["between", (filters.from_date, filters.to_date)]
	ships = frappe.get_all("Trade Shipment", filters=conditions, fields=["name", "landed_cost_factor"])
	data = []
	for s in ships:
		pos = frappe.get_all("Trade Shipment Order", filters={"parent": s.name, "parenttype": "Trade Shipment",
			"reference_doctype": "Purchase Order"}, pluck="reference_name")
		if not pos:
			continue
		item_filters = {"parent": ["in", pos], "parenttype": "Purchase Order"}
		if filters.get("item_code"):
			item_filters["item_code"] = filters.item_code
		for it in frappe.get_all("Purchase Order Item", filters=item_filters,
				fields=["parent", "item_code", "qty", "uom", "base_net_rate", "base_net_amount"]):
			factor = flt(s.landed_cost_factor) or 1
			data.append({
				"shipment": s.name, "purchase_order": it.parent, "item_code": it.item_code, "qty": it.qty,
				"uom": it.uom, "base_net_rate": it.base_net_rate, "factor": factor,
				"duty": frappe.get_cached_value("Item", it.item_code, "custom_customs_duty_percent"),
				"landed_rate": flt(it.base_net_rate * factor, 2), "landed_amount": flt(it.base_net_amount * factor, 2),
			})
	return columns, data
