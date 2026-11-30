# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

"""Daily alerts for shipments and letters of credit (system notifications)."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, today

OPEN_IMPORT = ("Draft", "Ordered", "Shipped", "Arrived", "D/O Released", "Cleared")
OPEN_EXPORT = ("Draft", "Ordered", "Booked", "Stuffed", "Cleared")


def send_daily_alerts():
	settings = frappe.get_single("Import Export Settings")
	users = _get_users(settings.alert_role or "Import Export Officer")
	if not users:
		return

	alerts = []
	alerts += _eta_without_do(cint(settings.alert_days_eta) or 3)
	alerts += _free_time_ending(settings, cint(settings.alert_days_free_time) or 3)
	alerts += _export_cutoffs(cint(settings.alert_days_cutoff) or 2)
	alerts += _lc_dates(cint(settings.alert_days_lc) or 7)

	for doctype, name, subject in alerts:
		for user in users:
			_notify(user, doctype, name, subject)


def _get_users(role):
	users = frappe.get_all(
		"Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent", distinct=True
	)
	return [
		u for u in users if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")
	]


def _notify(user, doctype, name, subject):
	if frappe.db.exists(
		"Notification Log",
		{"for_user": user, "document_type": doctype, "document_name": name, "subject": subject,
		 "creation": [">=", today()]},
	):
		return
	frappe.get_doc(
		{
			"doctype": "Notification Log",
			"for_user": user,
			"type": "Alert",
			"document_type": doctype,
			"document_name": name,
			"subject": subject,
			"email_content": subject,
		}
	).insert(ignore_permissions=True)


def _eta_without_do(days):
	rows = frappe.get_all(
		"Trade Shipment",
		filters={
			"direction": "Import",
			"status": ["in", ("Draft", "Ordered", "Shipped", "Arrived")],
			"eta": ["between", (today(), add_days(today(), days))],
			"do_release_date": ["is", "not set"],
		},
		fields=["name", "eta"],
	)
	return [
		("Trade Shipment", r.name, _("{0}: arrives on {1} and the Delivery Order is not released").format(r.name, r.eta))
		for r in rows
	]


def _free_time_ending(settings, days):
	alerts = []
	ships = frappe.get_all(
		"Trade Shipment",
		filters={"status": ["!=", "Closed"]},
		fields=["name", "direction", "ata", "atd"],
	)
	for s in ships:
		start_field = "ata" if s.direction == "Import" else None
		containers = frappe.get_all(
			"Trade Shipment Container",
			filters={"parent": s.name, "parenttype": "Trade Shipment"},
			fields=["container_no", "container_type", "free_days", "gate_out_date", "empty_return_date"],
		)
		for c in containers:
			if s.direction == "Import" and c.empty_return_date:
				continue
			if s.direction == "Export" and s.atd:
				continue
			start = s.get(start_field) if start_field else None
			start = start or c.gate_out_date
			if not start:
				continue
			free = cint(c.free_days) or cint(
				frappe.get_cached_value("Trade Container Type", c.container_type, "default_free_days")
				if c.container_type
				else 0
			) or cint(settings.default_free_days)
			ends = add_days(start, free - 1)
			if getdate(today()) <= getdate(ends) <= getdate(add_days(today(), days)):
				alerts.append(
					("Trade Shipment", s.name,
					 _("{0}: free time for container {1} ends on {2}").format(s.name, c.container_no or "", ends))
				)
	return alerts


def _export_cutoffs(days):
	alerts = []
	horizon = add_days(today(), days)
	ships = frappe.get_all(
		"Trade Shipment",
		filters={"direction": "Export", "status": ["in", OPEN_EXPORT]},
		fields=["name", "booking_no", "documents_cutoff", "cargo_cutoff", "vgm_cutoff"],
	)
	for s in ships:
		for field, label in (("documents_cutoff", _("Documents")), ("cargo_cutoff", _("Cargo")), ("vgm_cutoff", _("VGM"))):
			value = s.get(field)
			if value and getdate(today()) <= getdate(value) <= getdate(horizon):
				alerts.append(("Trade Shipment", s.name, _("{0}: {1} cut-off on {2}").format(s.name, label, value)))
		if not s.booking_no and any(s.get(f) for f in ("documents_cutoff", "cargo_cutoff")):
			alerts.append(("Trade Shipment", s.name, _("{0}: cut-off is set but there is no booking No.").format(s.name)))
	return alerts


def _lc_dates(days):
	alerts = []
	horizon = add_days(today(), days)
	lcs = frappe.get_all(
		"Letter of Credit",
		filters={"status": ["in", ("Opened", "Amended")]},
		fields=["name", "lc_no", "expiry_date", "latest_shipment_date"],
	)
	for lc in lcs:
		if lc.latest_shipment_date and getdate(today()) <= getdate(lc.latest_shipment_date) <= getdate(horizon):
			alerts.append(("Letter of Credit", lc.name,
						   _("LC {0}: latest shipment date is {1}").format(lc.lc_no, lc.latest_shipment_date)))
		if lc.expiry_date and getdate(today()) <= getdate(lc.expiry_date) <= getdate(horizon):
			alerts.append(("Letter of Credit", lc.name, _("LC {0}: expires on {1}").format(lc.lc_no, lc.expiry_date)))
	return alerts
