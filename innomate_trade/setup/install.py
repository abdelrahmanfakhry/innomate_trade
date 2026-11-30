# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

ROLES = ["Import Export Officer", "Trade Manager"]

ITEM_GROUP = "Import Export Services"
COST_ITEMS = [
	"Ocean Freight",
	"Air Freight",
	"Land Freight",
	"Cargo Insurance",
	"Customs Duty",
	"Import VAT",
	"Customs Clearance Fees",
	"Port & Line Charges",
	"Trucking",
	"Storage",
	"Demurrage & Detention",
	"Documentation Fees",
	"Inspection Fees",
	"LC Bank Charges",
]

COST_TYPE_OPTIONS = (
	"\nFreight\nInsurance\nCustoms Duty\nImport VAT\nClearance\nPort & Line Charges\nTrucking"
	"\nStorage\nDemurrage\nDocumentation\nInspection\nBank Charges\nOther"
)

DEFAULT_DOCUMENTS = [
	("Both", "Commercial Invoice", 1),
	("Both", "Packing List", 1),
	("Both", "Bill of Lading / Airway Bill", 1),
	("Both", "Certificate of Origin", 0),
	("Import", "ACID Registration", 1),
	("Import", "Delivery Order", 1),
	("Import", "Customs Release", 1),
	("Export", "Export Customs Declaration", 1),
	("Export", "Booking Confirmation", 1),
]


def get_custom_fields():
	shipment = {
		"fieldname": "custom_trade_shipment",
		"label": "Trade Shipment",
		"fieldtype": "Link",
		"options": "Trade Shipment",
		"search_index": 1,
	}

	def ship(insert_after, **kw):
		d = dict(shipment, insert_after=insert_after)
		d.update(kw)
		return d

	lc = {
		"fieldname": "custom_letter_of_credit",
		"label": "Letter of Credit",
		"fieldtype": "Link",
		"options": "Letter of Credit",
		"allow_on_submit": 1,
	}

	return {
		"Item": [
			{
				"fieldname": "custom_customs_duty_percent",
				"label": "Customs Duty %",
				"fieldtype": "Percent",
				"insert_after": "customs_tariff_number",
				"description": "Used to estimate customs duty on import shipments",
			},
			{
				"fieldname": "custom_trade_cost_type",
				"label": "Trade Cost Type",
				"fieldtype": "Select",
				"options": COST_TYPE_OPTIONS,
				"insert_after": "custom_customs_duty_percent",
				"description": "For import/export cost items: drives customs value and landed cost estimates",
			},
		],
		"Purchase Order": [
			dict(lc, insert_after="supplier"),
			ship("custom_letter_of_credit", read_only=1, no_copy=1),
		],
		"Sales Order": [
			dict(lc, insert_after="customer"),
			ship("custom_letter_of_credit", read_only=1, no_copy=1),
		],
		"Purchase Receipt": [ship("supplier")],
		"Purchase Invoice": [ship("supplier")],
		"Delivery Note": [ship("customer")],
		"Sales Invoice": [ship("customer")],
		"Journal Entry": [ship("company")],
		"Landed Cost Voucher": [ship("company", read_only=1)],
	}


def before_install():
	create_roles()


def after_install():
	create_roles()
	create_custom_fields(get_custom_fields(), update=True)
	setup_defaults()
	create_cost_items()
	load_master_data()
	frappe.db.commit()


NEW_SETTING_DEFAULTS = {
	"import_vat_rate": 14,
	"default_insurance_rate": 0,
	"lc_presentation_days": 21,
}


def after_migrate():
	create_roles()
	create_custom_fields(get_custom_fields(), update=True)
	set_missing_setting_defaults()
	create_cost_items()
	load_master_data()


def after_setup_wizard(args=None):
	create_cost_items()
	load_master_data()


def load_master_data():
	from innomate_trade.setup.master_data import load_if_needed

	load_if_needed()


def before_uninstall():
	for doctype, fields in get_custom_fields().items():
		for df in fields:
			name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": df["fieldname"]})
			if name:
				frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)


def set_missing_setting_defaults():
	"""Give settings added in later versions their default, without touching values already saved."""
	for field, value in NEW_SETTING_DEFAULTS.items():
		saved = frappe.db.sql(
			"select 1 from `tabSingles` where doctype='Import Export Settings' and field=%s", field
		)
		if not saved:
			frappe.db.set_single_value("Import Export Settings", field, value)


def create_roles():
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(
				ignore_permissions=True
			)


def setup_defaults():
	settings = frappe.get_single("Import Export Settings")
	if not settings.document_requirements:
		for direction, name, mandatory in DEFAULT_DOCUMENTS:
			settings.append(
				"document_requirements",
				{"direction": direction, "document_name": name, "mandatory": mandatory},
			)
	settings.require_acid = 1 if settings.require_acid is None else settings.require_acid
	settings.air_volumetric_divisor = settings.air_volumetric_divisor or 6000
	settings.default_free_days = settings.default_free_days or 14
	settings.landed_cost_split_basis = settings.landed_cost_split_basis or "Amount"
	settings.alert_role = settings.alert_role or "Import Export Officer"
	settings.alert_days_eta = settings.alert_days_eta or 3
	settings.alert_days_free_time = settings.alert_days_free_time or 3
	settings.alert_days_cutoff = settings.alert_days_cutoff or 2
	settings.alert_days_lc = settings.alert_days_lc or 7
	settings.flags.ignore_permissions = True
	settings.save()


def create_cost_items():
	"""Create non-stock service items used on shipment cost lines. Safe to skip on failure."""
	root = frappe.db.get_value("Item Group", {"is_group": 1, "parent_item_group": ["is", "not set"]})
	if not root:
		return  # site not set up yet; runs again after the setup wizard / next migrate
	if all(frappe.db.exists("Item", item) for item in COST_ITEMS):
		return
	try:
		if not frappe.db.exists("Item Group", ITEM_GROUP):
			parent = root
			frappe.get_doc(
				{
					"doctype": "Item Group",
					"item_group_name": ITEM_GROUP,
					"parent_item_group": parent,
					"is_group": 0,
				}
			).insert(ignore_permissions=True)

		uom = "Nos" if frappe.db.exists("UOM", "Nos") else frappe.db.get_value("UOM", {}, "name")
		for item in COST_ITEMS:
			if frappe.db.exists("Item", item):
				continue
			frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": item,
					"item_name": item,
					"item_group": ITEM_GROUP,
					"stock_uom": uom,
					"is_stock_item": 0,
					"include_item_in_manufacturing": 0,
					"is_purchase_item": 1,
					"is_sales_item": 0,
				}
			).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(title="Innomate Trade: could not create cost items")
