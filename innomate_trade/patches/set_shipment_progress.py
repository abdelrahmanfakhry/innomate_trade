import frappe


def execute():
	"""v0.4: fill Next Step and Progress on existing shipments."""
	if not frappe.db.has_column("Trade Shipment", "next_step"):
		return
	for name in frappe.get_all("Trade Shipment", pluck="name"):
		doc = frappe.get_doc("Trade Shipment", name)
		doc.set_progress()
		frappe.db.set_value("Trade Shipment", name, {"next_step": doc.next_step, "progress": doc.progress}, update_modified=False)
