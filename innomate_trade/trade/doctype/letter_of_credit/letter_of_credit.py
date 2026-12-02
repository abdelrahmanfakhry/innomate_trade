# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate, today

ORDER_DOCTYPE = {"Import": "Purchase Order", "Export": "Sales Order"}


class LetterofCredit(Document):
	def validate(self):
		self.validate_amounts()
		self.validate_party()
		self.validate_dates()
		self.validate_orders()
		self.set_utilization()
		self.set_status()

	def validate_amounts(self):
		if flt(self.amount) <= 0:
			frappe.throw(_("LC Amount must be greater than zero."))
		if not 0 <= flt(self.tolerance_percent) <= 100:
			frappe.throw(_("Tolerance % must be between 0 and 100."))
		if flt(self.lc_margin_amount) < 0 or flt(self.bank_charges) < 0:
			frappe.throw(_("LC margin and bank charges cannot be negative."))
		if self.payment_terms == "Deferred" and cint(self.deferred_days) <= 0:
			frappe.throw(_("Enter the number of deferred days for a deferred LC."))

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
		party_field = "supplier" if self.lc_type == "Import" else "customer"
		lc_party = self.get(party_field)
		for row in self.orders:
			if row.reference_doctype != expected:
				frappe.throw(_("Row {0}: {1} LCs can only link {2}.").format(row.idx, self.lc_type, expected))
			order = frappe.db.get_value(
				row.reference_doctype, row.reference_name,
				["docstatus", "company", "currency", "grand_total", party_field], as_dict=True,
			)
			if not order:
				frappe.throw(_("Row {0}: {1} not found.").format(row.idx, row.reference_name))
			if order.docstatus == 2:
				frappe.throw(_("Row {0}: {1} is cancelled.").format(row.idx, row.reference_name))
			if order.company != self.company:
				frappe.throw(_("Row {0}: {1} belongs to another company.").format(row.idx, row.reference_name))
			if lc_party and order.get(party_field) != lc_party:
				frappe.throw(_("Row {0}: {1} is for {2}, not {3}.").format(row.idx, row.reference_name, order.get(party_field), lc_party))
			if order.currency != self.currency:
				frappe.msgprint(
					_("Row {0}: {1} is in {2}, the LC is in {3}.").format(row.idx, row.reference_name, order.currency, self.currency),
					indicator="orange", alert=True,
				)
			if not flt(row.amount):
				row.amount = order.grand_total
		if self.orders and sum(flt(r.amount) for r in self.orders) > flt(self.amount) * (1 + flt(self.tolerance_percent) / 100):
			frappe.msgprint(_("The linked orders total more than the LC amount including tolerance."), indicator="orange", alert=True)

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
