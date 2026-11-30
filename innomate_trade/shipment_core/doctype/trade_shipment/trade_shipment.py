# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, date_diff, flt, getdate, today

IMPORT_SERIES = "IMP-.YY.-.#####"
EXPORT_SERIES = "EXP-.YY.-.#####"
ORDER_DOCTYPE = {"Import": "Purchase Order", "Export": "Sales Order"}
POST_SHIPPED_IMPORT = ("Arrived", "D/O Released", "Cleared", "Received")


def get_settings():
	return frappe.get_cached_doc("Import Export Settings")


class TradeShipment(Document):
	def before_insert(self):
		if not self.naming_series:
			self.naming_series = IMPORT_SERIES if self.direction == "Import" else EXPORT_SERIES
		self.set_default_documents()

	def validate(self):
		self.validate_closed()
		self.validate_orders()
		self.set_title()
		self.calculate_packages()
		self.calculate_containers()
		self.calculate_costs()
		self.set_status()
		self.validate_acid()

	def on_update(self):
		if self.letter_of_credit:
			from innomate_trade.trade.doctype.letter_of_credit.letter_of_credit import update_utilization

			update_utilization(self.letter_of_credit)
		before = self.get_doc_before_save()
		if before and before.letter_of_credit and before.letter_of_credit != self.letter_of_credit:
			from innomate_trade.trade.doctype.letter_of_credit.letter_of_credit import update_utilization

			update_utilization(before.letter_of_credit)

	# ------------------------------------------------------------------ setup
	def set_default_documents(self):
		existing = {d.document_name for d in self.documents}
		for req in get_settings().document_requirements:
			if req.direction in ("Both", self.direction) and req.document_name not in existing:
				self.append(
					"documents", {"document_name": req.document_name, "mandatory": cint(req.mandatory)}
				)

	def set_title(self):
		party = self.supplier if self.direction == "Import" else self.customer
		route = " → ".join(p for p in (self.port_of_loading, self.port_of_discharge) if p)
		self.title = " | ".join(x for x in (self.direction, party, route) if x)[:140]

	# ------------------------------------------------------------- validation
	def validate_closed(self):
		before = self.get_doc_before_save()
		if before and before.status == "Closed" and not self.flags.ignore_closed:
			frappe.throw(_("Shipment {0} is closed. Reopen it to make changes.").format(self.name))

	def validate_orders(self):
		expected = ORDER_DOCTYPE.get(self.direction)
		seen = set()
		for row in self.orders:
			if row.reference_doctype != expected:
				frappe.throw(
					_("Row {0}: {1} shipments can only link {2}.").format(row.idx, self.direction, expected)
				)
			if row.reference_name in seen:
				frappe.throw(_("Row {0}: {1} is linked twice.").format(row.idx, row.reference_name))
			seen.add(row.reference_name)

			order = frappe.db.get_value(
				row.reference_doctype,
				row.reference_name,
				["docstatus", "company", "transaction_date", "currency", "grand_total", "supplier"
				 if expected == "Purchase Order" else "customer"],
				as_dict=True,
			)
			if not order:
				frappe.throw(_("Row {0}: {1} not found.").format(row.idx, row.reference_name))
			if order.docstatus != 1:
				frappe.throw(_("Row {0}: {1} must be submitted.").format(row.idx, row.reference_name))
			if order.company != self.company:
				frappe.throw(
					_("Row {0}: {1} belongs to company {2}.").format(row.idx, row.reference_name, order.company)
				)
			row.party = order.get("supplier") or order.get("customer")
			row.transaction_date = order.transaction_date
			row.currency = order.currency
			row.grand_total = order.grand_total

		if self.direction == "Import" and not self.supplier and self.orders:
			self.supplier = self.orders[0].party
		if self.direction == "Export" and not self.customer and self.orders:
			self.customer = self.orders[0].party

	def validate_acid(self):
		settings = get_settings()
		if (
			cint(settings.require_acid)
			and self.direction == "Import"
			and self.mode in ("Sea", "Air")
			and self.status in POST_SHIPPED_IMPORT
			and not self.acid_no
		):
			frappe.throw(
				_("ACID No. is required before an import shipment can be marked {0}.").format(self.status),
				title=_("ACID Missing"),
			)

	# ----------------------------------------------------------- calculations
	def calculate_packages(self):
		divisor = cint(get_settings().air_volumetric_divisor) or 6000
		total_qty = total_weight = total_cbm = total_vol_weight = 0
		for p in self.packages:
			volume_cm3 = flt(p.length_cm) * flt(p.width_cm) * flt(p.height_cm) * cint(p.qty)
			p.cbm = flt(volume_cm3 / 1_000_000, 3)
			p.volumetric_weight_kg = flt(volume_cm3 / divisor, 2)
			total_qty += cint(p.qty)
			total_weight += flt(p.gross_weight_kg)
			total_cbm += p.cbm
			total_vol_weight += p.volumetric_weight_kg

		self.total_packages = total_qty
		self.total_gross_weight = flt(total_weight, 2)
		self.total_cbm = flt(total_cbm, 3)
		if self.mode == "Air":
			self.chargeable_weight = flt(max(total_weight, total_vol_weight), 2)
		else:
			self.chargeable_weight = flt(total_weight, 2)

	def calculate_containers(self):
		settings = get_settings()
		total_amount = total_teu = 0
		for c in self.containers:
			type_defaults = (
				frappe.get_cached_value(
					"Trade Container Type", c.container_type, ["teu", "default_free_days"], as_dict=True
				)
				if c.container_type
				else None
			) or frappe._dict()
			total_teu += flt(type_defaults.teu)

			free_days = cint(c.free_days) or cint(type_defaults.default_free_days) or cint(settings.default_free_days)
			if self.direction == "Import":
				start, end = self.ata or c.gate_out_date, c.empty_return_date
			else:
				start, end = c.gate_out_date, self.atd
			if start:
				days_used = date_diff(getdate(end or today()), getdate(start)) + 1
				c.demurrage_days = max(0, days_used - free_days)
			else:
				c.demurrage_days = 0
			rate = flt(c.demurrage_rate) or flt(settings.demurrage_rate_per_day)
			c.demurrage_amount = flt(c.demurrage_days * rate, 2)
			total_amount += c.demurrage_amount

		self.total_teu = flt(total_teu, 2)
		self.total_demurrage_amount = flt(total_amount, 2)

	def calculate_costs(self):
		est = act = 0
		for row in self.costs:
			row.variance = flt(row.actual_amount) - flt(row.estimated_amount) if row.purchase_invoice else 0
			est += flt(row.estimated_amount)
			act += flt(row.actual_amount)
		self.total_estimated_cost = flt(est, 2)
		self.total_actual_cost = flt(act, 2)
		self.cost_variance = flt(act - est, 2) if act else 0

	def set_status(self):
		if self.status == "Closed":
			return
		cleared = any(ce.release_date for ce in self.customs_entries)
		if self.direction == "Import":
			if self.received_date:
				status = "Received"
			elif cleared:
				status = "Cleared"
			elif self.do_release_date:
				status = "D/O Released"
			elif self.ata:
				status = "Arrived"
			elif self.atd:
				status = "Shipped"
			elif self.orders:
				status = "Ordered"
			else:
				status = "Draft"
		else:
			if self.bl_release_date:
				status = "BL Released"
			elif self.atd:
				status = "Departed"
			elif cleared:
				status = "Cleared"
			elif self.stuffing_date:
				status = "Stuffed"
			elif self.booking_no:
				status = "Booked"
			elif self.orders:
				status = "Ordered"
			else:
				status = "Draft"
		self.status = status

	# ---------------------------------------------------------------- closing
	def get_close_blockers(self):
		blockers = []
		missing_docs = [d.document_name for d in self.documents if cint(d.mandatory) and not cint(d.received)]
		if missing_docs:
			blockers.append(_("Mandatory documents not received: {0}").format(", ".join(missing_docs)))

		uninvoiced = [r.cost_item for r in self.costs if not r.purchase_invoice]
		if uninvoiced:
			blockers.append(_("Cost lines without a Purchase Invoice: {0}").format(", ".join(uninvoiced)))

		if self.direction == "Import":
			if not self.received_date:
				blockers.append(_("Goods are not received yet (no submitted Purchase Receipt)."))
			needs_lcv = any(cint(r.add_to_landed_cost) and r.purchase_invoice for r in self.costs)
			lcv_ok = self.landed_cost_voucher and frappe.db.get_value(
				"Landed Cost Voucher", self.landed_cost_voucher, "docstatus"
			) == 1
			if needs_lcv and not lcv_ok:
				blockers.append(_("Landed Cost Voucher is not submitted."))
		else:
			if not self.bl_release_date:
				blockers.append(_("BL release date is not set."))
		return blockers


# ====================================================================== API


def _get_shipment(name, perm="write"):
	doc = frappe.get_doc("Trade Shipment", name)
	doc.check_permission(perm)
	return doc


@frappe.whitelist()
def close_shipment(name):
	doc = _get_shipment(name)
	blockers = doc.get_close_blockers()
	if blockers:
		frappe.throw("<br>".join("• " + b for b in blockers), title=_("Cannot Close Shipment"))
	doc.status = "Closed"
	doc.save()
	return doc.status


@frappe.whitelist()
def reopen_shipment(name):
	frappe.only_for(("Trade Manager", "System Manager"))
	doc = _get_shipment(name)
	doc.flags.ignore_closed = True
	doc.status = "Draft"
	doc.save()
	return doc.status


@frappe.whitelist()
def make_shipment_from_order(source_doctype, source_name):
	if source_doctype not in ("Purchase Order", "Sales Order"):
		frappe.throw(_("Shipments can only be created from Purchase or Sales Orders."))
	src = frappe.get_doc(source_doctype, source_name)
	src.check_permission("read")
	if src.docstatus != 1:
		frappe.throw(_("{0} must be submitted first.").format(source_name))

	direction = "Import" if source_doctype == "Purchase Order" else "Export"
	ship = frappe.new_doc("Trade Shipment")
	ship.direction = direction
	ship.naming_series = IMPORT_SERIES if direction == "Import" else EXPORT_SERIES
	ship.company = src.company
	ship.currency = src.currency
	ship.invoice_value = src.grand_total
	ship.incoterm = src.get("incoterm")
	ship.letter_of_credit = src.get("custom_letter_of_credit")
	if direction == "Import":
		ship.supplier = src.supplier
	else:
		ship.customer = src.customer
	ship.append("orders", {"reference_doctype": source_doctype, "reference_name": source_name})
	ship.insert()

	src.db_set("custom_trade_shipment", ship.name, update_modified=False)
	return ship.name


@frappe.whitelist()
def make_purchase_receipt(source_name, target_doc=None):
	from erpnext.buying.doctype.purchase_order.purchase_order import (
		make_purchase_receipt as _make_purchase_receipt,
	)

	ship = _get_shipment(source_name, "read")
	if ship.direction != "Import":
		frappe.throw(_("Purchase Receipts are only for import shipments."))
	target = None
	for row in ship.orders:
		if row.reference_doctype == "Purchase Order":
			target = _make_purchase_receipt(row.reference_name, target_doc=target)
	if not target:
		frappe.throw(_("Link at least one Purchase Order first."))
	target.custom_trade_shipment = ship.name
	return target


@frappe.whitelist()
def make_delivery_note(source_name, target_doc=None):
	from erpnext.selling.doctype.sales_order.sales_order import (
		make_delivery_note as _make_delivery_note,
	)

	ship = _get_shipment(source_name, "read")
	if ship.direction != "Export":
		frappe.throw(_("Delivery Notes are only for export shipments."))
	target = None
	for row in ship.orders:
		if row.reference_doctype == "Sales Order":
			target = _make_delivery_note(row.reference_name, target_doc=target)
	if not target:
		frappe.throw(_("Link at least one Sales Order first."))
	target.custom_trade_shipment = ship.name
	return target


@frappe.whitelist()
def make_purchase_invoice(source_name, supplier, target_doc=None):
	ship = _get_shipment(source_name, "read")
	rows = [r for r in ship.costs if r.supplier == supplier and not r.purchase_invoice]
	if not rows:
		frappe.throw(_("No un-invoiced cost lines for supplier {0}.").format(supplier))

	pi = frappe.new_doc("Purchase Invoice")
	pi.company = ship.company
	pi.supplier = supplier
	pi.custom_trade_shipment = ship.name
	for row in rows:
		pi.append("items", {"item_code": row.cost_item, "qty": 1, "rate": flt(row.estimated_amount)})
	pi.run_method("set_missing_values")
	if hasattr(pi, "calculate_taxes_and_totals"):
		pi.calculate_taxes_and_totals()
	return pi


@frappe.whitelist()
def make_landed_cost_voucher(source_name, target_doc=None):
	ship = _get_shipment(source_name, "read")
	if ship.direction != "Import":
		frappe.throw(_("Landed cost applies to import shipments only."))
	if ship.landed_cost_voucher and frappe.db.get_value(
		"Landed Cost Voucher", ship.landed_cost_voucher, "docstatus"
	) in (0, 1):
		frappe.throw(_("Landed Cost Voucher {0} already exists.").format(ship.landed_cost_voucher))

	receipts = frappe.get_all(
		"Purchase Receipt",
		filters={"custom_trade_shipment": ship.name, "docstatus": 1},
		fields=["name", "supplier", "posting_date", "base_grand_total"],
	)
	if not receipts:
		frappe.throw(_("Submit a Purchase Receipt linked to this shipment first."))

	charges = {}
	for row in ship.costs:
		if not (cint(row.add_to_landed_cost) and row.purchase_invoice):
			continue
		items = frappe.get_all(
			"Purchase Invoice Item",
			filters={"parent": row.purchase_invoice, "item_code": row.cost_item},
			fields=["expense_account", "base_net_amount"],
		)
		for it in items:
			key = (it.expense_account, row.cost_item)
			charges[key] = charges.get(key, 0) + flt(it.base_net_amount)
	if not charges:
		frappe.throw(_("No invoiced cost lines marked 'Add to Landed Cost'."))

	settings = get_settings()
	lcv = frappe.new_doc("Landed Cost Voucher")
	lcv.company = ship.company
	lcv.custom_trade_shipment = ship.name
	lcv.distribute_charges_based_on = settings.landed_cost_split_basis or "Amount"
	for pr in receipts:
		lcv.append(
			"purchase_receipts",
			{
				"receipt_document_type": "Purchase Receipt",
				"receipt_document": pr.name,
				"supplier": pr.supplier,
				"posting_date": pr.posting_date,
				"grand_total": pr.base_grand_total,
			},
		)
	lcv.get_items_from_purchase_receipts()

	company_currency = frappe.get_cached_value("Company", ship.company, "default_currency")
	tax_meta = frappe.get_meta("Landed Cost Taxes and Charges")
	for (account, item), amount in charges.items():
		row = {"expense_account": account, "description": f"{item} - {ship.name}", "amount": flt(amount, 2)}
		if tax_meta.has_field("base_amount"):
			row["base_amount"] = flt(amount, 2)
		if tax_meta.has_field("exchange_rate"):
			row["exchange_rate"] = 1
		if tax_meta.has_field("account_currency"):
			row["account_currency"] = company_currency
		lcv.append("taxes", row)
	return lcv
