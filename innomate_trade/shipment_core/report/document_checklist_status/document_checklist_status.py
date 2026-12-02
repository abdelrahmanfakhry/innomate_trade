# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import cint


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Shipment"), "fieldname": "name", "fieldtype": "Link", "options": "Trade Shipment", "width": 140},
		{"label": _("Direction"), "fieldname": "direction", "fieldtype": "Data", "width": 80},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Party"), "fieldname": "party", "fieldtype": "Data", "width": 160},
		{"label": _("ETA"), "fieldname": "eta", "fieldtype": "Date", "width": 95},
		{"label": _("Received"), "fieldname": "received", "fieldtype": "Int", "width": 80},
		{"label": _("Missing (mandatory)"), "fieldname": "missing_count", "fieldtype": "Int", "width": 110},
		{"label": _("Missing Documents"), "fieldname": "missing", "fieldtype": "Data", "width": 320},
	]
	conditions = {"status": ["!=", "Closed"]}
	for key in ("company", "direction"):
		if filters.get(key):
			conditions[key] = filters.get(key)
	data = []
	for s in frappe.get_all("Trade Shipment", filters=conditions, fields=["name", "direction", "status", "supplier", "customer", "eta"], order_by="eta asc"):
		docs = frappe.get_all("Trade Shipment Document", filters={"parent": s.name, "parenttype": "Trade Shipment"},
			fields=["document_name", "mandatory", "received"])
		missing = [d.document_name for d in docs if cint(d.mandatory) and not cint(d.received)]
		if filters.get("missing_only") and not missing:
			continue
		s.party = s.supplier if s.direction == "Import" else s.customer
		s.received = sum(1 for d in docs if cint(d.received))
		s.missing_count = len(missing)
		s.missing = ", ".join(missing)
		data.append(s)
	return columns, data
