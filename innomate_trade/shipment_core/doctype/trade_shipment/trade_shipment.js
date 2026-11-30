// Copyright (c) 2026, Innomate and contributors
// For license information, please see license.txt

const TS_METHOD = "innomate_trade.shipment_core.doctype.trade_shipment.trade_shipment";

frappe.ui.form.on("Trade Shipment", {
	setup(frm) {
		const port_query = () => ({ filters: { mode: frm.doc.mode, disabled: 0 } });
		frm.set_query("port_of_loading", port_query);
		frm.set_query("port_of_discharge", port_query);

		frm.set_query("reference_name", "orders", (doc, cdt, cdn) => {
			const row = locals[cdt][cdn];
			const filters = { docstatus: 1, company: doc.company };
			if (row.reference_doctype === "Purchase Order" && doc.supplier) filters.supplier = doc.supplier;
			if (row.reference_doctype === "Sales Order" && doc.customer) filters.customer = doc.customer;
			return { filters };
		});

		frm.set_query("letter_of_credit", () => ({
			filters: {
				lc_type: frm.doc.direction,
				company: frm.doc.company,
				status: ["in", ["Draft", "Opened", "Amended"]],
			},
		}));

		frm.set_query("cost_item", "costs", () => ({ filters: { is_stock_item: 0, disabled: 0 } }));
	},

	refresh(frm) {
		frm.trigger("set_status_indicator");
		if (frm.is_new()) return;

		if (frm.doc.status === "Closed") {
			frm.add_custom_button(__("Reopen"), () =>
				frappe.call({ method: `${TS_METHOD}.reopen_shipment`, args: { name: frm.doc.name } }).then(() =>
					frm.reload_doc()
				)
			);
			frm.disable_form();
			return;
		}

		if (frm.doc.direction === "Import") {
			frm.add_custom_button(
				__("Purchase Receipt"),
				() => frappe.model.open_mapped_doc({ method: `${TS_METHOD}.make_purchase_receipt`, frm }),
				__("Create")
			);
			frm.add_custom_button(
				__("Landed Cost Voucher"),
				() => frappe.model.open_mapped_doc({ method: `${TS_METHOD}.make_landed_cost_voucher`, frm }),
				__("Create")
			);
		} else {
			frm.add_custom_button(
				__("Delivery Note"),
				() => frappe.model.open_mapped_doc({ method: `${TS_METHOD}.make_delivery_note`, frm }),
				__("Create")
			);
		}

		frm.add_custom_button(__("Purchase Invoice (Costs)"), () => frm.trigger("make_cost_invoice"), __("Create"));

		frm.add_custom_button(__("Close Shipment"), () =>
			frappe.confirm(__("Close this shipment? It will be locked for editing."), () =>
				frappe.call({ method: `${TS_METHOD}.close_shipment`, args: { name: frm.doc.name } }).then(() =>
					frm.reload_doc()
				)
			)
		);
	},

	set_status_indicator(frm) {
		const colors = {
			Draft: "gray", Ordered: "blue", Booked: "blue", Shipped: "orange", Stuffed: "orange",
			Arrived: "yellow", "D/O Released": "yellow", Cleared: "purple", Departed: "orange",
			Received: "green", "BL Released": "green", Closed: "darkgrey",
		};
		if (!frm.is_new()) frm.page.set_indicator(__(frm.doc.status), colors[frm.doc.status] || "gray");
	},

	make_cost_invoice(frm) {
		const suppliers = [...new Set((frm.doc.costs || []).filter((r) => r.supplier && !r.purchase_invoice).map((r) => r.supplier))];
		if (!suppliers.length) {
			frappe.msgprint(__("Add cost lines with a supplier and no Purchase Invoice first."));
			return;
		}
		frappe.prompt(
			{ fieldname: "supplier", fieldtype: "Select", label: __("Supplier"), options: suppliers, reqd: 1, default: suppliers[0] },
			(values) =>
				frappe
					.call({
						method: `${TS_METHOD}.make_purchase_invoice`,
						args: { source_name: frm.doc.name, supplier: values.supplier },
						freeze: true,
					})
					.then((r) => {
						if (!r.message) return;
						const doc = frappe.model.sync(r.message)[0];
						frappe.set_route("Form", doc.doctype, doc.name);
					}),
			__("Create Purchase Invoice for Costs")
		);
	},

	direction(frm) {
		frm.set_value("naming_series", frm.doc.direction === "Export" ? "EXP-.YY.-.#####" : "IMP-.YY.-.#####");
		frm.set_value(frm.doc.direction === "Export" ? "supplier" : "customer", null);
		(frm.doc.orders || []).forEach((row) =>
			frappe.model.set_value(row.doctype, row.name, "reference_doctype",
				frm.doc.direction === "Export" ? "Sales Order" : "Purchase Order")
		);
	},

	mode(frm) {
		["port_of_loading", "port_of_discharge"].forEach((f) => frm.set_value(f, null));
	},
});

frappe.ui.form.on("Trade Shipment Order", {
	orders_add(frm, cdt, cdn) {
		frappe.model.set_value(cdt, cdn, "reference_doctype",
			frm.doc.direction === "Export" ? "Sales Order" : "Purchase Order");
	},
});

frappe.ui.form.on("Trade Shipment Package", {
	length_cm: calc_package,
	width_cm: calc_package,
	height_cm: calc_package,
	qty: calc_package,
});

function calc_package(frm, cdt, cdn) {
	const p = locals[cdt][cdn];
	const vol = flt(p.length_cm) * flt(p.width_cm) * flt(p.height_cm) * cint(p.qty);
	frappe.model.set_value(cdt, cdn, "cbm", flt(vol / 1000000, 3));
	frappe.model.set_value(cdt, cdn, "volumetric_weight_kg", flt(vol / 6000, 2));
}
