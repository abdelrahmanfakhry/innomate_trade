import frappe


def execute():
	"""v0.2: Package Type became a link. Create a Trade Package Type for every value already used."""
	if not frappe.db.table_exists("Trade Package Type"):
		return
	values = frappe.get_all("Trade Shipment Package", filters={"package_type": ["is", "set"]}, pluck="package_type", distinct=True)
	for value in values:
		if not frappe.db.exists("Trade Package Type", value):
			frappe.get_doc({"doctype": "Trade Package Type", "package_type": value}).insert(ignore_permissions=True)
