# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

"""Hooks on standard ERPNext documents that keep Trade Shipments in sync."""

import frappe
from frappe import _
from frappe.utils import flt


def _shipment(doc):
	name = doc.get("custom_trade_shipment")
	if not name or not frappe.db.exists("Trade Shipment", name):
		return None
	return frappe.get_doc("Trade Shipment", name)


def _save(ship):
	ship.flags.ignore_permissions = True
	ship.flags.ignore_closed = True
	ship.save()


# ------------------------------------------------------------ Purchase Invoice
def purchase_invoice_on_submit(doc, method=None):
	"""Record non-stock (service) lines of the invoice as actual shipment costs."""
	ship = _shipment(doc)
	if not ship:
		return
	if ship.status == "Closed":
		frappe.throw(_("Trade Shipment {0} is closed. Reopen it before booking costs.").format(ship.name))

	amounts = {}
	for item in doc.items:
		if not item.item_code:
			continue
		if frappe.get_cached_value("Item", item.item_code, "is_stock_item"):
			continue  # goods, not a shipment cost
		amounts[item.item_code] = amounts.get(item.item_code, 0) + flt(item.base_net_amount)
	if not amounts:
		return

	for item_code, amount in amounts.items():
		row = next(
			(
				c
				for c in ship.costs
				if c.cost_item == item_code
				and not c.purchase_invoice
				and (not c.supplier or c.supplier == doc.supplier)
			),
			None,
		)
		if not row:
			row = ship.append("costs", {"cost_item": item_code, "estimated_amount": 0})
		row.supplier = doc.supplier
		row.purchase_invoice = doc.name
		row.actual_amount = flt(amount, 2)
	_save(ship)


def purchase_invoice_on_cancel(doc, method=None):
	ship = _shipment(doc)
	if not ship:
		return
	changed = False
	for row in list(ship.costs):
		if row.purchase_invoice != doc.name:
			continue
		changed = True
		if not flt(row.estimated_amount):
			ship.remove(row)
		else:
			row.purchase_invoice = None
			row.actual_amount = 0
	if changed:
		_save(ship)


# ------------------------------------------------------------ Purchase Receipt
def purchase_receipt_on_submit(doc, method=None):
	ship = _shipment(doc)
	if ship and not ship.received_date:
		ship.received_date = doc.posting_date
		_save(ship)


def purchase_receipt_on_cancel(doc, method=None):
	ship = _shipment(doc)
	if not ship:
		return
	first = frappe.get_all(
		"Purchase Receipt",
		filters={"custom_trade_shipment": ship.name, "docstatus": 1, "name": ["!=", doc.name]},
		fields=["posting_date"],
		order_by="posting_date asc",
		limit=1,
	)
	ship.received_date = first[0].posting_date if first else None
	if ship.status in ("Received", "Closed"):
		ship.status = "Draft"  # recomputed in validate
	_save(ship)


# --------------------------------------------------------- Landed Cost Voucher
def landed_cost_voucher_on_submit(doc, method=None):
	ship = _shipment(doc)
	if ship:
		ship.landed_cost_voucher = doc.name
		_save(ship)


def landed_cost_voucher_on_cancel(doc, method=None):
	ship = _shipment(doc)
	if ship and ship.landed_cost_voucher == doc.name:
		ship.landed_cost_voucher = None
		_save(ship)


# ------------------------------------------------------- Delivery Note
def delivery_note_on_change(doc, method=None):
	"""Refresh the shipment's guide progress when its delivery note is submitted or cancelled."""
	ship = _shipment(doc)
	if ship and ship.status != "Closed":
		_save(ship)
