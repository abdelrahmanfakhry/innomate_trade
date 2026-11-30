// Copyright (c) 2026, Innomate and contributors
// For license information, please see license.txt

frappe.ui.form.on("Import Export Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Load Standard Master Data"), () =>
			frappe.confirm(
				__("Add standard ports, container types, package types, supplier groups and documents? Existing records are not changed."),
				() =>
					frappe
						.call({ method: "innomate_trade.setup.master_data.load_master_data", freeze: true })
						.then(() => frm.reload_doc())
			)
		);
	},
});
