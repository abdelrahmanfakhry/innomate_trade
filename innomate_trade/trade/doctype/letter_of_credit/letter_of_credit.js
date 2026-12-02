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
		const tips = {
			Draft: __("Fill in the bank's LC details, then set Status to <b>Opened</b> when the bank issues it."),
			Opened: __("Link this LC on the Purchase / Sales Order or the shipment. Usage and balance update automatically."),
			Amended: __("Amended by the bank. Check amount, dates and tolerance match the amendment."),
			Utilized: __("The full amount (plus tolerance) is used by shipments. Set to <b>Closed</b> once settled with the bank."),
			Expired: __("Past its expiry date. Amend it with the bank or set it to <b>Closed</b>."),
			Closed: __("Closed: it can no longer be linked to shipments."),
		};
		if (tips[frm.doc.status]) frm.set_intro(tips[frm.doc.status], frm.doc.status === "Expired" ? "red" : "blue");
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
