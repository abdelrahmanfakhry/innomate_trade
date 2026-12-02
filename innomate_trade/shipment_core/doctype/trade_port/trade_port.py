# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class TradePort(Document):
	def validate(self):
		self.port_code = (self.port_code or "").strip().upper()
		if self.mode == "Sea" and len(self.port_code) != 5:
			frappe.msgprint(_("Sea ports usually use a 5-character UN/LOCODE, e.g. EGALY."), indicator="orange", alert=True)
		if self.mode == "Air" and len(self.port_code) != 3:
			frappe.msgprint(_("Airports usually use a 3-letter IATA code, e.g. CAI."), indicator="orange", alert=True)
