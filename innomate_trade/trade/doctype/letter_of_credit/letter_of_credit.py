# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, today

ORDER_DOCTYPE = {"Import": "Purchase Order", "Export": "Sales Order"}


class LetterofCredit(Document):
	def validate(self):
		self.validate_party()
		self.validate_dates()
		self.validate_orders()
		self.set_utilization()
		self.set_status()

	def validate_party(self):
		if self.lc_type == "Import":
			self.customer = None
		else:
			self.supplier = None

	def validate_dates(self):
		if self.expiry_date and self.issue_date and getdate(self.expiry_date) < getdate(self.issue_date):
			frappe.throw(_("Expiry Date cannot be before Issue Date."))
		if self.latest_shipment_date and self.expiry_date and getdate(self.latest_shipment_date) > getdate(
			self.expiry_date
		):
			frappe.throw(_("Latest Shipment Date cannot be after Expiry Date."))

	def validate_orders(self):
		expected = ORDER_DOCTYPE[self.lc_type]
		for row in self.orders:
			if row.reference_doctype != expected:
				frappe.throw(_("Row {0}: {1} LCs can only link {2}.").format(row.idx, self.lc_type, expected))
			if not flt(row.amount):
				row.amount = frappe.db.get_value(row.reference_doctype, row.reference_name, "grand_total")

	def set_utilization(self):
		self.utilized_amount = get_utilized_amount(self.name, self.currency) if not self.is_new() else 0
		allowed = flt(self.amount) * (1 + flt(self.tolerance_percent) / 100)
		self.balance_amount = flt(allowed - flt(self.utilized_amount), 2)
		if self.balance_amount < 0:
			frappe.msgprint(
				_("Shipments on this LC exceed the LC amount (including tolerance) by {0}.").format(
					frappe.format_value(abs(self.balance_amount), {"fieldtype": "Currency", "options": self.currency})
				),
				indicator="orange",
				alert=True,
			)

	def set_status(self):
		if self.status == "Closed":
			return
		if self.expiry_date and getdate(self.expiry_date) < getdate(today()):
			self.status = "Expired"
		elif self.status in ("Opened", "Amended") and flt(self.utilized_amount) and self.balance_amount <= 0:
			self.status = "Utilized"


def get_utilized_amount(lc_name, currency):
	rows = frappe.get_all(
		"Trade Shipment",
		filters={"letter_of_credit": lc_name},
		fields=["invoice_value", "currency"],
	)
	return flt(sum(flt(r.invoice_value) for r in rows if not r.currency or r.currency == currency), 2)


def update_utilization(lc_name):
	if not frappe.db.exists("Letter of Credit", lc_name):
		return
	amount, tolerance, currency = frappe.db.get_value(
		"Letter of Credit", lc_name, ["amount", "tolerance_percent", "currency"]
	)
	utilized = get_utilized_amount(lc_name, currency)
	balance = flt(flt(amount) * (1 + flt(tolerance) / 100) - utilized, 2)
	frappe.db.set_value(
		"Letter of Credit", lc_name, {"utilized_amount": utilized, "balance_amount": balance}, update_modified=False
	)


def mark_expired_lcs():
	names = frappe.get_all(
		"Letter of Credit",
		filters={"status": ["not in", ("Closed", "Expired")], "expiry_date": ["<", today()]},
		pluck="name",
	)
	for name in names:
		frappe.db.set_value("Letter of Credit", name, "status", "Expired", update_modified=False)
