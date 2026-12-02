# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, date_diff, flt, getdate, today

IMPORT_SERIES = "IMP-.YY.-.#####"
EXPORT_SERIES = "EXP-.YY.-.#####"
ORDER_DOCTYPE = {"Import": "Purchase Order", "Export": "Sales Order"}
POST_SHIPPED_IMPORT = ("Arrived", "D/O Released", "Cleared", "Received")

# Incoterms where the buyer (importer) pays main freight / insurance, so they enter the customs value
BUYER_PAYS_FREIGHT = {"EXW", "FCA", "FAS", "FOB"}
BUYER_PAYS_INSURANCE = BUYER_PAYS_FREIGHT | {"CFR", "CPT"}
NOT_CAPITALISED = {"Import VAT"}
SELLER_PAYS_FREIGHT = {"CFR", "CIF", "CPT", "CIP", "DAP", "DPU", "DDP"}
LOAD_TYPE_MODE = {"FCL": "Sea", "LCL": "Sea", "Break Bulk": "Sea", "Air Cargo": "Air", "Courier": "Air", "Truck": "Land"}
CONTAINER_NO = re.compile(r"^[A-Z]{4}[0-9]{7}$")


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
		self.set_exchange_rate()
		self.validate_logic()
		self.calculate_packages()
		self.calculate_containers()
		self.calculate_utilization()
		self.calculate_transit()
		self.set_cost_types()
		self.calculate_customs()
		self.calculate_costs()
		self.calculate_landed_cost()
		self.set_lc_deadline()
		self.set_status()
		self.validate_acid()
		self.set_progress()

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

	def onload(self):
		counts = {}
		for doctype in ("Purchase Receipt", "Purchase Invoice", "Delivery Note", "Sales Invoice", "Landed Cost Voucher"):
			counts[doctype] = frappe.db.count(doctype, {"custom_trade_shipment": self.name, "docstatus": 1})
		self.set_onload("linked_counts", counts)

	def validate_logic(self):
		"""Business-logic checks. Errors block the save; warnings are shown once, together."""
		errors, warnings = [], []
		now = getdate(today())

		def d(value):
			return getdate(value) if value else None

		# actual dates cannot be in the future
		for field, label in (
			("atd", _("ATD (actual departure)")),
			("ata", _("ATA (actual arrival)")),
			("do_release_date", _("D/O release date")),
			("bl_release_date", _("BL release date")),
		):
			if d(self.get(field)) and d(self.get(field)) > now:
				errors.append(_("{0} cannot be in the future ({1}).").format(label, self.get(field)))

		# date sequences
		if d(self.etd) and d(self.eta) and d(self.eta) < d(self.etd):
			errors.append(_("ETA ({0}) cannot be before ETD ({1}).").format(self.eta, self.etd))
		if d(self.atd) and d(self.ata) and d(self.ata) < d(self.atd):
			errors.append(_("ATA ({0}) cannot be before ATD ({1}).").format(self.ata, self.atd))
		if self.direction == "Import":
			if d(self.ata) and d(self.do_release_date) and d(self.do_release_date) < d(self.ata):
				warnings.append(_("D/O was released ({0}) before the arrival date ATA ({1}).").format(self.do_release_date, self.ata))
			if d(self.acid_date) and d(self.atd) and d(self.acid_date) > d(self.atd):
				warnings.append(_("ACID date ({0}) is after ATD ({1}); the ACID must be issued before shipping.").format(self.acid_date, self.atd))
		else:
			if d(self.stuffing_date) and d(self.atd) and d(self.atd) < d(self.stuffing_date):
				errors.append(_("ATD ({0}) cannot be before the stuffing date ({1}).").format(self.atd, self.stuffing_date))
			if d(self.bl_release_date) and d(self.atd) and d(self.bl_release_date) < d(self.atd):
				errors.append(_("BL release date ({0}) cannot be before ATD ({1}).").format(self.bl_release_date, self.atd))
			if d(self.bl_release_date) and not self.atd:
				errors.append(_("Enter ATD before the BL release date."))
			if d(self.booking_date) and d(self.stuffing_date) and d(self.stuffing_date) < d(self.booking_date):
				warnings.append(_("Stuffing date ({0}) is before the booking date ({1}).").format(self.stuffing_date, self.booking_date))
			plan = d(self.etd)
			for field, label in (("documents_cutoff", _("Documents cut-off")), ("cargo_cutoff", _("Cargo cut-off")), ("vgm_cutoff", _("VGM cut-off"))):
				if plan and self.get(field) and d(self.get(field)) > plan:
					warnings.append(_("{0} is after ETD ({1}).").format(label, self.etd))
		for ce in self.customs_entries:
			if d(ce.release_date) and d(ce.declaration_date) and d(ce.release_date) < d(ce.declaration_date):
				errors.append(_("Customs row {0}: release date cannot be before the declaration date.").format(ce.idx))
			if d(ce.release_date) and d(ce.release_date) > now:
				errors.append(_("Customs row {0}: release date cannot be in the future.").format(ce.idx))

		# mode, load type and ports
		if self.load_type and LOAD_TYPE_MODE.get(self.load_type) and LOAD_TYPE_MODE[self.load_type] != self.mode:
			errors.append(_("Load type {0} is only for {1} shipments.").format(self.load_type, LOAD_TYPE_MODE[self.load_type]))
		if self.port_of_loading and self.port_of_loading == self.port_of_discharge:
			errors.append(_("Port of loading and port of discharge cannot be the same."))
		for field in ("port_of_loading", "port_of_discharge"):
			port = self.get(field)
			if port:
				port_mode = frappe.get_cached_value("Trade Port", port, "mode")
				if port_mode and port_mode != self.mode:
					errors.append(_("{0} is set up for {1} shipments, but this is a {2} shipment.").format(port, port_mode, self.mode))

		# containers
		if self.mode == "Air" and self.containers:
			errors.append(_("Air shipments cannot have containers. Use the Packages table."))
		seen = set()
		for c in self.containers:
			if c.container_no:
				c.container_no = re.sub(r"[\s-]", "", c.container_no).upper()
				if c.container_no in seen:
					errors.append(_("Container {0} is listed twice.").format(c.container_no))
				seen.add(c.container_no)
				if not CONTAINER_NO.match(c.container_no):
					warnings.append(_("Container No. {0} is not in the standard format (4 letters + 7 digits).").format(c.container_no))
			if d(c.gate_out_date) and d(c.empty_return_date) and d(c.empty_return_date) < d(c.gate_out_date):
				errors.append(_("Container row {0}: empty return cannot be before gate out.").format(c.idx))
			if flt(c.vgm_weight) < 0 or cint(c.free_days) < 0 or flt(c.demurrage_rate) < 0:
				errors.append(_("Container row {0}: VGM, free days and rate cannot be negative.").format(c.idx))
			if self.direction == "Export" and self.atd and self.mode == "Sea" and not flt(c.vgm_weight):
				warnings.append(_("Container {0} has no VGM weight; VGM is required before loading.").format(c.container_no or c.idx))

		# packages
		for p in self.packages:
			if cint(p.qty) <= 0:
				errors.append(_("Package row {0}: quantity must be at least 1.").format(p.idx))
			if min(flt(p.length_cm), flt(p.width_cm), flt(p.height_cm), flt(p.gross_weight_kg)) < 0:
				errors.append(_("Package row {0}: dimensions and weight cannot be negative.").format(p.idx))

		# money
		if flt(self.invoice_value) < 0:
			errors.append(_("Invoice value cannot be negative."))
		company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if self.currency and self.currency != company_currency and not flt(self.exchange_rate):
			warnings.append(_("No exchange rate found for {0} to {1}. Enter it, or add a Currency Exchange record.").format(self.currency, company_currency))

		# costs
		pending = set()
		for row in self.costs:
			if flt(row.estimated_amount) < 0:
				errors.append(_("Cost row {0}: estimated amount cannot be negative.").format(row.idx))
			if row.cost_item and frappe.get_cached_value("Item", row.cost_item, "is_stock_item"):
				errors.append(_("Cost row {0}: {1} is a stock item. Cost lines must use non-stock service items.").format(row.idx, row.cost_item))
			key = (row.cost_item, row.supplier)
			if not row.purchase_invoice:
				if key in pending:
					warnings.append(_("{0} from {1} is listed twice without an invoice.").format(row.cost_item, row.supplier or _("no supplier")))
				pending.add(key)
		incoterm = (self.incoterm or "").upper()
		has_freight = any(
			frappe.get_cached_value("Item", r.cost_item, "custom_trade_cost_type") == "Freight" for r in self.costs if r.cost_item
		)
		if has_freight and self.direction == "Import" and incoterm in SELLER_PAYS_FREIGHT:
			warnings.append(_("Under {0} the seller pays the main freight. Check the freight cost line.").format(incoterm))
		if has_freight and self.direction == "Export" and incoterm in BUYER_PAYS_FREIGHT:
			warnings.append(_("Under {0} the buyer pays the main freight. Check the freight cost line.").format(incoterm))

		# letter of credit
		if self.letter_of_credit:
			lc = frappe.db.get_value(
				"Letter of Credit", self.letter_of_credit,
				["lc_type", "company", "supplier", "customer", "status", "expiry_date"], as_dict=True,
			)
			if lc:
				if lc.lc_type != self.direction:
					errors.append(_("{0} is an {1} LC; this is an {2} shipment.").format(self.letter_of_credit, lc.lc_type, self.direction))
				if lc.company != self.company:
					errors.append(_("{0} belongs to company {1}.").format(self.letter_of_credit, lc.company))
				party = self.supplier if self.direction == "Import" else self.customer
				lc_party = lc.supplier if self.direction == "Import" else lc.customer
				if party and lc_party and party != lc_party:
					errors.append(_("{0} is for {1}, not {2}.").format(self.letter_of_credit, lc_party, party))
				if lc.status == "Closed":
					errors.append(_("{0} is closed.").format(self.letter_of_credit))
				elif lc.status == "Expired" or (lc.expiry_date and getdate(lc.expiry_date) < now):
					warnings.append(_("{0} has expired.").format(self.letter_of_credit))

		# orders vs party
		parties = {r.party for r in self.orders if r.party}
		party = self.supplier if self.direction == "Import" else self.customer
		if party and parties and party not in parties:
			errors.append(_("The {0} ({1}) does not match the party on the linked orders.").format(
				_("supplier") if self.direction == "Import" else _("customer"), party))
		elif len(parties) > 1:
			warnings.append(_("The linked orders are for different parties: {0}.").format(", ".join(sorted(parties))))

		# documents: received needs a date
		for doc in self.documents:
			if cint(doc.received) and not doc.received_date:
				doc.received_date = today()

		if errors:
			frappe.throw("<br>".join("• " + e for e in errors), title=_("Please correct the shipment"))
		if warnings:
			frappe.msgprint("<br>".join("• " + w for w in warnings), title=_("Please check"), indicator="orange")

	# ----------------------------------------------------------- calculations
	def calculate_packages(self):
		divisor = cint(get_settings().air_volumetric_divisor) or 6000
		total_qty = total_weight = total_cbm = total_vol_weight = 0
		for p in self.packages:
			if p.package_type and not (flt(p.length_cm) or flt(p.width_cm) or flt(p.height_cm)):
				dims = frappe.get_cached_value(
					"Trade Package Type", p.package_type, ["length_cm", "width_cm", "height_cm"], as_dict=True
				)
				if dims:
					p.length_cm, p.width_cm, p.height_cm = dims.length_cm, dims.width_cm, dims.height_cm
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
		self.chargeable_volume_wm = flt(max(self.total_cbm, total_weight / 1000), 3)

	def calculate_containers(self):
		settings = get_settings()
		total_amount = total_teu = capacity = payload = 0
		for c in self.containers:
			type_defaults = (
				frappe.get_cached_value(
					"Trade Container Type",
					c.container_type,
					["teu", "default_free_days", "capacity_cbm", "max_payload_kg"],
					as_dict=True,
				)
				if c.container_type
				else None
			) or frappe._dict()
			total_teu += flt(type_defaults.teu)
			capacity += flt(type_defaults.capacity_cbm)
			payload += flt(type_defaults.max_payload_kg)

			free_days = cint(c.free_days) or cint(type_defaults.default_free_days) or cint(settings.default_free_days)
			if self.direction == "Import":
				start, end = self.ata or c.gate_out_date, c.empty_return_date
			else:
				start, end = c.gate_out_date, self.atd
			if start:
				days_used = date_diff(getdate(end or today()), getdate(start)) + 1
				c.demurrage_days = max(0, days_used - free_days)
				c.free_time_ends = add_days(start, free_days - 1) if free_days else start
			else:
				c.demurrage_days = 0
				c.free_time_ends = None
			rate = flt(c.demurrage_rate) or flt(settings.demurrage_rate_per_day)
			c.demurrage_amount = flt(c.demurrage_days * rate, 2)
			total_amount += c.demurrage_amount

		self.total_teu = flt(total_teu, 2)
		self.total_demurrage_amount = flt(total_amount, 2)
		self.container_capacity_cbm = flt(capacity, 2)
		self.container_payload_kg = flt(payload, 2)

	def calculate_utilization(self):
		cargo_weight = flt(self.total_gross_weight) or sum(flt(c.vgm_weight) for c in self.containers)
		self.volume_utilization = (
			flt(flt(self.total_cbm) / self.container_capacity_cbm * 100, 1) if self.container_capacity_cbm else 0
		)
		self.weight_utilization = (
			flt(cargo_weight / self.container_payload_kg * 100, 1) if self.container_payload_kg else 0
		)
		if self.weight_utilization > 100 or self.volume_utilization > 100:
			frappe.msgprint(
				_("Cargo exceeds container capacity: volume {0}%, weight {1}%.").format(
					self.volume_utilization, self.weight_utilization
				),
				indicator="orange",
				alert=True,
			)

	def calculate_transit(self):
		self.transit_days = date_diff(self.ata, self.atd) if self.atd and self.ata else None
		if self.direction == "Import":
			self.delay_days = date_diff(self.ata, self.eta) if self.ata and self.eta else None
		else:
			self.delay_days = date_diff(self.atd, self.etd) if self.atd and self.etd else None

	def set_exchange_rate(self):
		company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if not self.currency:
			self.currency = company_currency
		if self.currency == company_currency:
			self.exchange_rate = 1
		elif not flt(self.exchange_rate):
			from erpnext.setup.utils import get_exchange_rate

			args = "for_buying" if self.direction == "Import" else "for_selling"
			self.exchange_rate = flt(get_exchange_rate(self.currency, company_currency, self.posting_date, args))
		self.base_invoice_value = flt(flt(self.invoice_value) * flt(self.exchange_rate), 2)

	def set_cost_types(self):
		for row in self.costs:
			if row.cost_item:
				row.cost_type = frappe.get_cached_value("Item", row.cost_item, "custom_trade_cost_type")
			if row.cost_type in NOT_CAPITALISED:
				row.add_to_landed_cost = 0
			elif row.cost_type == "Demurrage" and not row.get("creation"):
				row.add_to_landed_cost = 0

	@staticmethod
	def _cost_amount(row):
		return flt(row.actual_amount) if row.purchase_invoice else flt(row.estimated_amount)

	def _sum_costs(self, cost_type):
		return sum(self._cost_amount(r) for r in self.costs if r.cost_type == cost_type)

	def calculate_customs(self):
		if self.direction != "Import":
			self.customs_value = self.estimated_customs_duty = 0
			self.estimated_import_vat = self.total_estimated_taxes = 0
			return

		settings = get_settings()
		goods = flt(self.base_invoice_value)
		incoterm = (self.incoterm or "").upper()

		freight = self._sum_costs("Freight") if (not incoterm or incoterm in BUYER_PAYS_FREIGHT) else 0
		insurance = 0
		if not incoterm or incoterm in BUYER_PAYS_INSURANCE:
			insurance = self._sum_costs("Insurance")
			if not insurance and flt(settings.default_insurance_rate):
				insurance = (goods + freight) * 1.1 * flt(settings.default_insurance_rate) / 100

		self.customs_value = flt(goods + freight + insurance, 2)
		self.estimated_customs_duty = flt(self._estimate_duty(self.customs_value), 2)
		self.estimated_import_vat = flt(
			(self.customs_value + self.estimated_customs_duty) * flt(settings.import_vat_rate) / 100, 2
		)
		self.total_estimated_taxes = flt(self.estimated_customs_duty + self.estimated_import_vat, 2)

		# fill empty estimate lines for duty and VAT
		for row in self.costs:
			if row.purchase_invoice or flt(row.estimated_amount):
				continue
			if row.cost_type == "Customs Duty":
				row.estimated_amount = self.estimated_customs_duty
			elif row.cost_type == "Import VAT":
				row.estimated_amount = self.estimated_import_vat

	def _estimate_duty(self, customs_value):
		"""Split the customs value over the order items by value and apply each item's duty %."""
		po_names = [r.reference_name for r in self.orders if r.reference_doctype == "Purchase Order"]
		if not po_names or not customs_value:
			return 0
		items = frappe.get_all(
			"Purchase Order Item",
			filters={"parent": ["in", po_names], "parenttype": "Purchase Order"},
			fields=["item_code", "base_net_amount"],
		)
		total = sum(flt(i.base_net_amount) for i in items)
		if not total:
			return 0
		duty = 0
		for i in items:
			rate = flt(frappe.get_cached_value("Item", i.item_code, "custom_customs_duty_percent"))
			duty += customs_value * flt(i.base_net_amount) / total * rate / 100
		return duty

	def calculate_landed_cost(self):
		goods = flt(self.base_invoice_value)
		if self.direction == "Import":
			costs = sum(
				self._cost_amount(r)
				for r in self.costs
				if cint(r.add_to_landed_cost) and r.cost_type not in NOT_CAPITALISED
			)
			if not any(r.cost_type == "Customs Duty" for r in self.costs):
				costs += flt(self.estimated_customs_duty)
			self.landed_cost_value = flt(goods + costs, 2)
			self.landed_cost_factor = flt(self.landed_cost_value / goods, 4) if goods else 0
		else:
			costs = sum(self._cost_amount(r) for r in self.costs)
			self.landed_cost_value = 0
			self.landed_cost_factor = 0
		self.cost_percent_of_value = flt(costs / goods * 100, 2) if goods else 0

	def set_lc_deadline(self):
		if not self.letter_of_credit:
			self.lc_documents_deadline = None
			return
		lc = frappe.db.get_value(
			"Letter of Credit", self.letter_of_credit, ["latest_shipment_date", "expiry_date"], as_dict=True
		)
		if not lc:
			return
		ship_date = self.atd or self.etd
		if ship_date:
			days = cint(get_settings().lc_presentation_days) or 21
			deadline = getdate(add_days(ship_date, days))
			if lc.expiry_date and getdate(lc.expiry_date) < deadline:
				deadline = getdate(lc.expiry_date)
			self.lc_documents_deadline = deadline
		else:
			self.lc_documents_deadline = lc.expiry_date
		check_date = self.atd or self.etd
		if lc.latest_shipment_date and check_date and getdate(check_date) > getdate(lc.latest_shipment_date):
			frappe.msgprint(
				_("Shipment date {0} is after the LC latest shipment date {1}.").format(
					check_date, lc.latest_shipment_date
				),
				indicator="red",
				alert=True,
			)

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

	# ------------------------------------------------------------- guidance
	def get_guide_steps(self):
		"""Same steps as the guide panel on the form. Returns [(title, done), ...]."""
		count = lambda dt: frappe.db.count(dt, {"custom_trade_shipment": self.name, "docstatus": 1}) if not self.is_new() else 0
		costs = self.costs or []
		docs = self.documents or []
		mandatory_done = bool(docs) and all(cint(d.received) for d in docs if cint(d.mandatory))
		costs_invoiced = bool(costs) and all(r.purchase_invoice for r in costs)
		needs_lcv = any(cint(r.add_to_landed_cost) and r.purchase_invoice for r in costs)
		cargo = bool(self.containers or self.packages)
		cleared = any(ce.release_date for ce in self.customs_entries)
		route = bool(self.port_of_loading and self.port_of_discharge and self.etd)
		closed = self.status == "Closed"
		if self.direction == "Export":
			steps = [
				(_("Link the Sales Order"), bool(self.orders)),
				(_("Route and plan dates"), route),
				(_("Book with the carrier"), bool(self.booking_no)),
				(_("Containers and packages"), cargo),
			]
			if self.mode != "Air":
				steps.append((_("Stuffing"), bool(self.stuffing_date)))
			steps += [
				(_("Delivery Note"), count("Delivery Note") > 0),
				(_("Export customs"), cleared),
				(_("Departure"), bool(self.atd)),
				(_("BL released"), bool(self.bl_release_date)),
				(_("Cost invoices"), costs_invoiced),
				(_("Documents received"), mandatory_done),
				(_("Close the shipment"), closed),
			]
			return steps
		steps = [
			(_("Link the Purchase Order"), bool(self.orders)),
			(_("Route and plan dates"), route),
		]
		if self.mode != "Land":
			steps.append((_("Register ACID (NAFEZA)"), bool(self.acid_no)))
		steps += [
			(_("Containers and packages"), cargo),
			(_("Estimated costs"), bool(costs)),
			(_("Departure"), bool(self.atd)),
			(_("Arrival"), bool(self.ata)),
			(_("Delivery Order released"), bool(self.do_release_date)),
			(_("Customs clearance"), cleared),
			(_("Cost invoices"), costs_invoiced),
			(_("Receive the goods"), bool(self.received_date)),
			(_("Landed cost"), bool(self.received_date) and (not needs_lcv or bool(self.landed_cost_voucher))),
			(_("Documents received"), mandatory_done),
			(_("Close the shipment"), closed),
		]
		return steps

	def set_progress(self):
		steps = self.get_guide_steps()
		done = sum(1 for _title, ok in steps if ok)
		self.progress = flt(done * 100 / len(steps), 0) if steps else 0
		pending = next((title for title, ok in steps if not ok), None)
		self.next_step = pending or _("Done")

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
def get_close_check(name):
	"""For the 'What's missing to close?' button."""
	doc = _get_shipment(name, "read")
	return doc.get_close_blockers()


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
