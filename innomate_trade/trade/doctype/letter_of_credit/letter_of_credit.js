// Copyright (c) 2026, Innomate and contributors
// For license information, please see license.txt

frappe.ui.form.on("Letter of Credit", {
	setup(frm) {
		frm.set_query("reference_name", "orders", (doc, cdt, cdn) => {
			const row = locals[cdt][cdn];
			const filters = { docstatus: 1, company: doc.company };
			if (row.reference_doctype === "Purchase Order" && doc.supplier) filters.supplier = doc.supplier;
			if (row.reference_doctype === "Sales Order" && doc.customer) filters.customer = doc.customer;
			return { filters };
		});
	},
	refresh(frm) {
		if (!frm.is_new()) {
			frm.add_custom_button(__("Shipments"), () =>
				frappe.set_route("List", "Trade Shipment", { letter_of_credit: frm.doc.name })
			, __("View"));
		}
	},
	lc_type(frm) {
		(frm.doc.orders || []).forEach((row) =>
			frappe.model.set_value(row.doctype, row.name, "reference_doctype",
				frm.doc.lc_type === "Export" ? "Sales Order" : "Purchase Order")
		);
	},
});

frappe.ui.form.on("Letter of Credit Order", {
	orders_add(frm, cdt, cdn) {
		frappe.model.set_value(cdt, cdn, "reference_doctype",
			frm.doc.lc_type === "Export" ? "Sales Order" : "Purchase Order");
	},
});
