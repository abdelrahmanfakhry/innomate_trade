# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class TradePackageType(Document):
	def validate(self):
		for field in ("length_cm", "width_cm", "height_cm", "tare_weight_kg"):
			if flt(self.get(field)) < 0:
				frappe.throw(_("{0} cannot be negative.").format(self.meta.get_label(field)))
