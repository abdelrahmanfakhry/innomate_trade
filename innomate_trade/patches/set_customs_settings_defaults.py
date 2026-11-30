import frappe
from frappe.utils import cint, flt


def execute():
	"""v0.2: defaults for new customs / LC settings on sites upgraded from v0.1 (runs once)."""
	if not flt(frappe.db.get_single_value("Import Export Settings", "import_vat_rate")):
		frappe.db.set_single_value("Import Export Settings", "import_vat_rate", 14)
	if not cint(frappe.db.get_single_value("Import Export Settings", "lc_presentation_days")):
		frappe.db.set_single_value("Import Export Settings", "lc_presentation_days", 21)
