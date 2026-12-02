# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class ImportExportSettings(Document):
	def validate(self):
		for field, label in (("import_vat_rate", _("Import VAT Rate %")), ("default_insurance_rate", _("Default Insurance Rate %"))):
			if not 0 <= flt(self.get(field)) <= 100:
				frappe.throw(_("{0} must be between 0 and 100.").format(label))
		if cint(self.air_volumetric_divisor) <= 0:
			frappe.throw(_("Air Volumetric Divisor must be greater than zero (usually 6000)."))
		if flt(self.demurrage_rate_per_day) < 0:
			frappe.throw(_("Demurrage rate cannot be negative."))
		for field in ("default_free_days", "lc_presentation_days", "alert_days_eta", "alert_days_free_time",
				"alert_days_cutoff", "alert_days_lc"):
			if cint(self.get(field)) < 0:
				frappe.throw(_("{0} cannot be negative.").format(self.meta.get_label(field)))
		seen = set()
		for row in self.document_requirements:
			key = (row.direction, (row.document_name or "").strip().lower())
			if key in seen:
				frappe.throw(_("Document {0} ({1}) is listed twice.").format(row.document_name, row.direction))
			seen.add(key)


@frappe.whitelist()
def get_setup_status():
	"""Checklist shown on top of Import Export Settings."""
	frappe.only_for(("System Manager", "Trade Manager"))
	from innomate_trade.setup.install import COST_ITEMS

	companies = frappe.get_all("Company", pluck="name")
	items = [i for i in COST_ITEMS if frappe.db.exists("Item", i)]
	missing_account = []
	for item in items:
		accounts = frappe.get_all("Item Default", filters={"parent": item, "parenttype": "Item"}, pluck="expense_account")
		if not any(accounts):
			missing_account.append(item)
	officers = frappe.get_all("Has Role", filters={"role": "Import Export Officer", "parenttype": "User",
		"parent": ["not in", ["Administrator", "Guest"]]}, pluck="parent", distinct=True)
	managers = frappe.get_all("Has Role", filters={"role": "Trade Manager", "parenttype": "User",
		"parent": ["not in", ["Administrator", "Guest"]]}, pluck="parent", distinct=True)
	settings = frappe.get_single("Import Export Settings")
	return [
		{"key": "company", "title": _("Company created"), "ok": bool(companies),
		 "hint": _("Finish the ERPNext setup wizard."), "route": ["List", "Company"]},
		{"key": "master", "title": _("Standard ports, containers and package types loaded"),
		 "ok": bool(frappe.db.count("Trade Port")) and bool(frappe.db.count("Trade Container Type")),
		 "hint": _("Click Load Standard Master Data above."), "route": ["List", "Trade Port"]},
		{"key": "accounts", "title": _("Expense account set on every cost item"), "ok": bool(items) and not missing_account,
		 "hint": _("Missing on: {0}. Open each item → Item Defaults → Default Expense Account.").format(", ".join(missing_account) or "-"),
		 "route": ["List", "Item", {"item_group": "Import Export Services"}]},
		{"key": "duty", "title": _("Customs Duty % filled on imported items"),
		 "ok": bool(frappe.db.count("Item", {"custom_customs_duty_percent": [">", 0]})),
		 "hint": _("Open each imported raw material → Customs Duty %."), "route": ["List", "Item"]},
		{"key": "fx", "title": _("Exchange rates entered"), "ok": bool(frappe.db.count("Currency Exchange")),
		 "hint": _("Add today's USD / EUR rates in Currency Exchange."), "route": ["List", "Currency Exchange"]},
		{"key": "officers", "title": _("Users given the Import Export Officer role"), "ok": bool(officers),
		 "hint": _("User → Roles → Import Export Officer."), "route": ["List", "User"]},
		{"key": "managers", "title": _("A Trade Manager assigned (can reopen closed shipments)"), "ok": bool(managers),
		 "hint": _("User → Roles → Trade Manager."), "route": ["List", "User"]},
		{"key": "docs", "title": _("Document checklist reviewed"), "ok": bool(settings.document_requirements),
		 "hint": _("Edit the Default Document Checklist below."), "route": None},
	]
