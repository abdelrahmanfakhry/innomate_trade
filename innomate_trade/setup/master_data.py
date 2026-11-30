# Copyright (c) 2026, Innomate and contributors
# For license information, please see license.txt

"""Standard master data for import / export. Every loader only inserts what is missing."""

import frappe
from frappe import _

# (code, name, mode, country candidates, city)
PORTS = [
	# Egypt - sea
	("EGALY", "Alexandria", "Sea", ["Egypt"], "Alexandria"),
	("EGDEK", "El Dekheila", "Sea", ["Egypt"], "Alexandria"),
	("EGDAM", "Damietta", "Sea", ["Egypt"], "Damietta"),
	("EGPSD", "Port Said", "Sea", ["Egypt"], "Port Said"),
	("EGSOK", "Ain Sokhna", "Sea", ["Egypt"], "Suez"),
	# Egypt - air
	("CAI", "Cairo International Airport", "Air", ["Egypt"], "Cairo"),
	("HBE", "Borg El Arab Airport", "Air", ["Egypt"], "Alexandria"),
	# Saudi Arabia
	("SAJED", "Jeddah Islamic Port", "Sea", ["Saudi Arabia"], "Jeddah"),
	("SADMM", "King Abdulaziz Port Dammam", "Sea", ["Saudi Arabia"], "Dammam"),
	("SAKAC", "King Abdullah Port", "Sea", ["Saudi Arabia"], "Rabigh"),
	("JED", "King Abdulaziz International Airport", "Air", ["Saudi Arabia"], "Jeddah"),
	("RUH", "King Khalid International Airport", "Air", ["Saudi Arabia"], "Riyadh"),
	("DMM", "King Fahd International Airport", "Air", ["Saudi Arabia"], "Dammam"),
	# Gulf & Middle East
	("AEJEA", "Jebel Ali", "Sea", ["United Arab Emirates"], "Dubai"),
	("DXB", "Dubai International Airport", "Air", ["United Arab Emirates"], "Dubai"),
	("JOAQJ", "Aqaba", "Sea", ["Jordan"], "Aqaba"),
	("OMSLL", "Salalah", "Sea", ["Oman"], "Salalah"),
	# Asia
	("CNSHA", "Shanghai", "Sea", ["China"], "Shanghai"),
	("CNNGB", "Ningbo", "Sea", ["China"], "Ningbo"),
	("CNYTN", "Yantian (Shenzhen)", "Sea", ["China"], "Shenzhen"),
	("CNTAO", "Qingdao", "Sea", ["China"], "Qingdao"),
	("CNTXG", "Tianjin (Xingang)", "Sea", ["China"], "Tianjin"),
	("PVG", "Shanghai Pudong Airport", "Air", ["China"], "Shanghai"),
	("HKHKG", "Hong Kong", "Sea", ["Hong Kong"], "Hong Kong"),
	("HKG", "Hong Kong International Airport", "Air", ["Hong Kong"], "Hong Kong"),
	("SGSIN", "Singapore", "Sea", ["Singapore"], "Singapore"),
	("INNSA", "Nhava Sheva (JNPT)", "Sea", ["India"], "Mumbai"),
	("INMUN", "Mundra", "Sea", ["India"], "Mundra"),
	# Europe
	("NLRTM", "Rotterdam", "Sea", ["Netherlands"], "Rotterdam"),
	("BEANR", "Antwerp", "Sea", ["Belgium"], "Antwerp"),
	("DEHAM", "Hamburg", "Sea", ["Germany"], "Hamburg"),
	("ESVLC", "Valencia", "Sea", ["Spain"], "Valencia"),
	("ITGOA", "Genoa", "Sea", ["Italy"], "Genoa"),
	("GRPIR", "Piraeus", "Sea", ["Greece"], "Piraeus"),
	("TRMER", "Mersin", "Sea", ["Turkey", "Türkiye"], "Mersin"),
	("TRAMR", "Ambarli (Istanbul)", "Sea", ["Turkey", "Türkiye"], "Istanbul"),
	("GBFXT", "Felixstowe", "Sea", ["United Kingdom"], "Felixstowe"),
	("FRA", "Frankfurt Airport", "Air", ["Germany"], "Frankfurt"),
	("AMS", "Amsterdam Schiphol Airport", "Air", ["Netherlands"], "Amsterdam"),
	("IST", "Istanbul Airport", "Air", ["Turkey", "Türkiye"], "Istanbul"),
	# Americas
	("USNYC", "New York / New Jersey", "Sea", ["United States"], "New York"),
	("USLAX", "Los Angeles", "Sea", ["United States"], "Los Angeles"),
]

# (name, size, teu, free days, capacity cbm, max payload kg, tare kg, reefer, description)
CONTAINER_TYPES = [
	("20GP", "20", 1, 0, 33.2, 28200, 2200, 0, "20' standard dry"),
	("40GP", "40", 2, 0, 67.7, 26700, 3750, 0, "40' standard dry"),
	("40HC", "40", 2, 0, 76.3, 26500, 3900, 0, "40' high cube dry"),
	("45HC", "45", 2.25, 0, 86.0, 27700, 4800, 0, "45' high cube dry"),
	("20RF", "20", 1, 0, 28.3, 27400, 3000, 1, "20' reefer"),
	("40RH", "40", 2, 0, 67.3, 29000, 4500, 1, "40' high cube reefer"),
	("20OT", "20", 1, 0, 32.5, 28100, 2300, 0, "20' open top"),
	("40OT", "40", 2, 0, 65.9, 26600, 3900, 0, "40' open top"),
	("20FR", "20", 1, 0, 0, 30000, 2700, 0, "20' flat rack"),
	("40FR", "40", 2, 0, 0, 39000, 5000, 0, "40' flat rack"),
	("LCL", "LCL", 0, 0, 0, 0, 0, 0, "Less than container load (shared)"),
]

# (name, L, W, H cm, tare kg, description)
PACKAGE_TYPES = [
	("Euro Pallet", 120, 80, 15, 25, "EUR / EPAL 1 pallet, height excludes cargo"),
	("Standard Pallet", 120, 100, 15, 28, "Industrial pallet 1200 x 1000"),
	("US Pallet", 121.9, 101.6, 15, 25, "48 x 40 inch"),
	("Carton", 0, 0, 0, 0, "Enter dimensions per shipment"),
	("Bag", 0, 0, 0, 0, "25 / 50 kg bags"),
	("Jumbo Bag (FIBC)", 90, 90, 100, 2, "Bulk bag, about 1 m3"),
	("Drum", 58, 58, 88, 20, "200 litre drum"),
	("IBC Tank", 120, 100, 116, 60, "1000 litre intermediate bulk container"),
	("Wooden Crate", 0, 0, 0, 0, "Enter dimensions per shipment"),
	("Roll", 0, 0, 0, 0, "Enter dimensions per shipment"),
]

# cost item -> cost type
COST_TYPES = {
	"Ocean Freight": "Freight",
	"Air Freight": "Freight",
	"Land Freight": "Freight",
	"Cargo Insurance": "Insurance",
	"Customs Duty": "Customs Duty",
	"Import VAT": "Import VAT",
	"Customs Clearance Fees": "Clearance",
	"Port & Line Charges": "Port & Line Charges",
	"Trucking": "Trucking",
	"Storage": "Storage",
	"Demurrage & Detention": "Demurrage",
	"Documentation Fees": "Documentation",
	"Inspection Fees": "Inspection",
	"LC Bank Charges": "Bank Charges",
}
NOT_IN_LANDED_COST = {"Import VAT", "Demurrage & Detention"}

SUPPLIER_GROUPS = [
	"Shipping Line",
	"Airline",
	"Freight Forwarder",
	"Customs Broker",
	"Trucking Company",
	"Insurance Company",
]

EXTRA_DOCUMENTS = [
	("Import", "Pre-alert / Shipping Advice", 0),
	("Import", "Arrival Notice", 0),
	("Both", "Insurance Certificate", 0),
	("Both", "Health / Phytosanitary Certificate", 0),
	("Export", "Shipping Instructions", 0),
	("Export", "VGM Declaration", 0),
]


@frappe.whitelist()
def load_master_data():
	"""Button on Import Export Settings. Inserts only missing records."""
	frappe.only_for(("System Manager", "Trade Manager"))
	result = load_all()
	frappe.msgprint(
		_("Standard master data loaded: {0}").format(", ".join(f"{v} {k}" for k, v in result.items())),
		title=_("Master Data"),
	)
	return result


def load_all():
	result = {
		"ports": load_ports(),
		"container types": load_container_types(),
		"package types": load_package_types(),
		"supplier groups": load_supplier_groups(),
		"documents": load_documents(),
	}
	set_cost_types()
	frappe.db.set_single_value("Import Export Settings", "master_data_loaded", 1)
	return result


def load_if_needed():
	if frappe.db.get_single_value("Import Export Settings", "master_data_loaded"):
		set_cost_types()
		return
	if not frappe.db.get_value("Item Group", {"is_group": 1, "parent_item_group": ["is", "not set"]}):
		return  # setup wizard not done yet
	try:
		load_all()
	except Exception:
		frappe.log_error(title="Innomate Trade: could not load master data")


def _country(candidates):
	for c in candidates:
		if frappe.db.exists("Country", c):
			return c
	return None


def load_ports():
	n = 0
	for code, name, mode, countries, city in PORTS:
		if frappe.db.exists("Trade Port", code):
			continue
		frappe.get_doc(
			{"doctype": "Trade Port", "port_code": code, "port_name": name, "mode": mode,
			 "country": _country(countries), "city": city}
		).insert(ignore_permissions=True)
		n += 1
	return n


def load_container_types():
	n = 0
	for name, size, teu, free, cbm, payload, tare, reefer, desc in CONTAINER_TYPES:
		if frappe.db.exists("Trade Container Type", name):
			continue
		frappe.get_doc(
			{"doctype": "Trade Container Type", "container_type": name, "size": size, "teu": teu,
			 "default_free_days": free or None, "capacity_cbm": cbm, "max_payload_kg": payload,
			 "tare_weight_kg": tare, "is_reefer": reefer, "description": desc}
		).insert(ignore_permissions=True)
		n += 1
	return n


def load_package_types():
	n = 0
	for name, length, width, height, tare, desc in PACKAGE_TYPES:
		if frappe.db.exists("Trade Package Type", name):
			continue
		frappe.get_doc(
			{"doctype": "Trade Package Type", "package_type": name, "length_cm": length, "width_cm": width,
			 "height_cm": height, "tare_weight_kg": tare, "description": desc}
		).insert(ignore_permissions=True)
		n += 1
	return n


def load_supplier_groups():
	root = frappe.db.get_value("Supplier Group", {"is_group": 1, "parent_supplier_group": ["is", "not set"]})
	if not root:
		return 0
	n = 0
	for name in SUPPLIER_GROUPS:
		if frappe.db.exists("Supplier Group", name):
			continue
		frappe.get_doc(
			{"doctype": "Supplier Group", "supplier_group_name": name, "parent_supplier_group": root, "is_group": 0}
		).insert(ignore_permissions=True)
		n += 1
	return n


def load_documents():
	settings = frappe.get_single("Import Export Settings")
	existing = {(d.direction, d.document_name) for d in settings.document_requirements}
	n = 0
	for direction, name, mandatory in EXTRA_DOCUMENTS:
		if (direction, name) not in existing:
			settings.append("document_requirements", {"direction": direction, "document_name": name, "mandatory": mandatory})
			n += 1
	if n:
		settings.flags.ignore_permissions = True
		settings.save()
	return n


def set_cost_types():
	"""Fill the Trade Cost Type on the standard cost items when empty."""
	if not frappe.db.has_column("Item", "custom_trade_cost_type"):
		return
	for item, cost_type in COST_TYPES.items():
		if frappe.db.exists("Item", item) and not frappe.db.get_value("Item", item, "custom_trade_cost_type"):
			frappe.db.set_value("Item", item, "custom_trade_cost_type", cost_type, update_modified=False)
