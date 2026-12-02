# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Shipment"), "fieldname": "name", "fieldtype": "Link", "options": "Trade Shipment", "width": 140},
		{"label": _("Direction"), "fieldname": "direction", "fieldtype": "Data", "width": 80},
		{"label": _("Mode"), "fieldname": "mode", "fieldtype": "Data", "width": 60},
		{"label": _("POL"), "fieldname": "port_of_loading", "fieldtype": "Link", "options": "Trade Port", "width": 80},
		{"label": _("POD"), "fieldname": "port_of_discharge", "fieldtype": "Link", "options": "Trade Port", "width": 80},
		{"label": _("Carrier"), "fieldname": "carrier", "fieldtype": "Link", "options": "Supplier", "width": 140},
		{"label": _("ETD"), "fieldname": "etd", "fieldtype": "Date", "width": 95},
		{"label": _("ATD"), "fieldname": "atd", "fieldtype": "Date", "width": 95},
		{"label": _("ETA"), "fieldname": "eta", "fieldtype": "Date", "width": 95},
		{"label": _("ATA"), "fieldname": "ata", "fieldtype": "Date", "width": 95},
		{"label": _("Transit Days"), "fieldname": "transit_days", "fieldtype": "Int", "width": 90},
		{"label": _("Delay Days"), "fieldname": "delay_days", "fieldtype": "Int", "width": 90},
	]
	conditions = {"atd": ["is", "set"]}
	for key in ("company", "direction", "mode", "carrier"):
		if filters.get(key):
			conditions[key] = filters.get(key)
	if filters.get("from_date") and filters.get("to_date"):
		conditions["atd"] = ["between", (filters.from_date, filters.to_date)]
	data = frappe.get_all("Trade Shipment", filters=conditions, order_by="atd desc",
		fields=["name", "direction", "mode", "port_of_loading", "port_of_discharge", "carrier", "etd", "atd", "eta", "ata", "transit_days", "delay_days"])

	routes = {}
	for r in data:
		if r.transit_days is not None and r.port_of_loading and r.port_of_discharge:
			routes.setdefault(f"{r.port_of_loading} → {r.port_of_discharge}", []).append(r.transit_days)
	chart = None
	if routes:
		labels = list(routes)[:15]
		chart = {"data": {"labels": labels, "datasets": [{"name": _("Avg transit days"),
			"values": [flt(sum(routes[k]) / len(routes[k]), 1) for k in labels]}]}, "type": "bar"}
	return columns, data, None, chart
