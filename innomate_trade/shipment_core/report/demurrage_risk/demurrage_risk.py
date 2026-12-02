# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import date_diff, flt, getdate, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Shipment"), "fieldname": "shipment", "fieldtype": "Link", "options": "Trade Shipment", "width": 140},
		{"label": _("Direction"), "fieldname": "direction", "fieldtype": "Data", "width": 80},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Container No."), "fieldname": "container_no", "fieldtype": "Data", "width": 130},
		{"label": _("Type"), "fieldname": "container_type", "fieldtype": "Link", "options": "Trade Container Type", "width": 70},
		{"label": _("Free Time Ends"), "fieldname": "free_time_ends", "fieldtype": "Date", "width": 110},
		{"label": _("Days Left"), "fieldname": "days_left", "fieldtype": "Int", "width": 80},
		{"label": _("Days Over"), "fieldname": "demurrage_days", "fieldtype": "Int", "width": 80},
		{"label": _("Est. Demurrage"), "fieldname": "demurrage_amount", "fieldtype": "Currency", "width": 120},
		{"label": _("Empty Returned"), "fieldname": "empty_return_date", "fieldtype": "Date", "width": 110},
	]
	conditions = {"status": ["!=", "Closed"]}
	for key in ("company", "direction"):
		if filters.get(key):
			conditions[key] = filters.get(key)
	ships = {s.name: s for s in frappe.get_all("Trade Shipment", filters=conditions, fields=["name", "direction", "status", "atd"])}
	data = []
	if ships:
		rows = frappe.get_all(
			"Trade Shipment Container",
			filters={"parent": ["in", list(ships)], "parenttype": "Trade Shipment"},
			fields=["parent", "container_no", "container_type", "free_time_ends", "demurrage_days", "demurrage_amount", "empty_return_date"],
		)
		for r in rows:
			s = ships[r.parent]
			done = r.empty_return_date if s.direction == "Import" else s.atd
			r.update({"shipment": r.parent, "direction": s.direction, "status": s.status})
			r.days_left = None if (done or not r.free_time_ends) else date_diff(getdate(r.free_time_ends), getdate(today()))
			if filters.get("at_risk_only") and not (r.days_left is not None and r.days_left <= 3):
				continue
			data.append(r)
	data.sort(key=lambda r: (r.days_left is None, r.days_left if r.days_left is not None else 0))
	return columns, data
