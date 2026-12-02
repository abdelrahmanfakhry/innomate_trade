frappe.ui.form.on("Purchase Order", {
	refresh(frm) {
		innomate_trade_add_shipment_button(frm, "Purchase Order");
	},
});

function innomate_trade_add_shipment_button(frm, doctype) {
	if (frm.doc.docstatus !== 1 || !frappe.model.can_create("Trade Shipment")) return;
	frm.add_custom_button(
		__("Trade Shipment"),
		() =>
			frappe
				.call({
					method: "innomate_trade.shipment_core.doctype.trade_shipment.trade_shipment.make_shipment_from_order",
					args: { source_doctype: doctype, source_name: frm.doc.name },
					freeze: true,
				})
				.then((r) => r.message && frappe.set_route("Form", "Trade Shipment", r.message)),
		__("Create")
	);
	if (!frm.doc.custom_trade_shipment) {
		frm.set_intro(__("Shipping this order? Click <b>Create → Trade Shipment</b> to track it."), "blue");
	}
	if (frm.doc.custom_trade_shipment) {
		frm.add_custom_button(
			__("Trade Shipment"),
			() => frappe.set_route("Form", "Trade Shipment", frm.doc.custom_trade_shipment),
			__("View")
		);
	}
}
