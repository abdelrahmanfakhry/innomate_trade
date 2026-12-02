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
