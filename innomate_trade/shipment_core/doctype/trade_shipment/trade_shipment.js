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
		innomate_trade_guide.render(frm);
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


// ---------------------------------------------------------------- step-by-step guide
const innomate_trade_guide = {
	filled: (v) => v !== undefined && v !== null && v !== "" && v !== 0,

	steps(frm) {
		const d = frm.doc;
		const f = this.filled;
		const counts = (d.__onload && d.__onload.linked_counts) || {};
		const costs = d.costs || [];
		const docs = d.documents || [];
		const mandatoryDone = docs.filter((x) => x.mandatory).every((x) => x.received);
		const costsInvoiced = costs.length > 0 && costs.every((c) => c.purchase_invoice);
		const needsLcv = costs.some((c) => c.add_to_landed_cost && c.purchase_invoice);
		const cargo = (d.containers || []).length > 0 || (d.packages || []).length > 0;
		const seaAir = d.mode !== "Land";
		const closed = d.status === "Closed";

		if (d.direction === "Export") {
			return [
				{ t: __("Link the Sales Order"), h: __("Create the shipment from a submitted Sales Order, or add it under Orders."), done: (d.orders || []).length > 0, field: "orders" },
				{ t: __("Route and plan dates"), h: __("Port of loading, port of discharge, ETD and ETA."), done: f(d.port_of_loading) && f(d.port_of_discharge) && f(d.etd), field: "port_of_loading" },
				{ t: __("Book with the carrier"), h: __("Booking No. and the documents / cargo / VGM cut-offs."), done: f(d.booking_no), field: "booking_no" },
				{ t: __("Containers and packages"), h: __("Container No., seal, VGM weight; package sizes and weights."), done: cargo, field: d.mode === "Air" ? "packages" : "containers" },
				{ t: __("Stuffing"), h: __("Empty pickup (gate out) and stuffing date."), done: d.mode === "Air" || f(d.stuffing_date), skip: d.mode === "Air", field: "stuffing_date" },
				{ t: __("Delivery Note"), h: __("Create → Delivery Note from this shipment and submit it."), done: counts["Delivery Note"] > 0, field: "orders" },
				{ t: __("Export customs"), h: __("Add the customs declaration with its release date."), done: (d.customs_entries || []).some((c) => c.release_date), field: "customs_entries" },
				{ t: __("Departure"), h: __("Enter ATD when the vessel / flight leaves."), done: f(d.atd), field: "atd" },
				{ t: __("BL released"), h: __("BL status, release type and BL release date."), done: f(d.bl_release_date), field: "bl_release_date" },
				{ t: __("Cost invoices"), h: __("Create → Purchase Invoice (Costs) for each supplier."), done: costsInvoiced, field: "costs" },
				{ t: __("Documents received"), h: __("Tick every mandatory document in the checklist."), done: docs.length > 0 && mandatoryDone, field: "documents" },
				{ t: __("Close the shipment"), h: __("Press Close Shipment once everything above is done."), done: closed, field: "status" },
			].filter((s) => !s.skip);
		}
		return [
			{ t: __("Link the Purchase Order"), h: __("Create the shipment from a submitted Purchase Order, or add it under Orders."), done: (d.orders || []).length > 0, field: "orders" },
			{ t: __("Route and plan dates"), h: __("Port of loading, port of discharge, ETD and ETA."), done: f(d.port_of_loading) && f(d.port_of_discharge) && f(d.etd), field: "port_of_loading" },
			{ t: __("Register ACID (NAFEZA)"), h: __("ACID No. and date, before the goods ship."), done: f(d.acid_no), skip: !seaAir, field: "acid_no" },
			{ t: __("Containers and packages"), h: __("Container No., type; package sizes and weights."), done: cargo, field: d.mode === "Air" ? "packages" : "containers" },
			{ t: __("Estimated costs"), h: __("Freight, insurance, customs, trucking... with estimated amounts."), done: costs.length > 0, field: "costs" },
			{ t: __("Departure"), h: __("Enter ATD when the vessel / flight leaves."), done: f(d.atd), field: "atd" },
			{ t: __("Arrival"), h: __("Enter ATA and the arrival notice date."), done: f(d.ata), field: "ata" },
			{ t: __("Delivery Order released"), h: __("D/O No. and release date from the line / airline."), done: f(d.do_release_date), field: "do_release_date" },
			{ t: __("Customs clearance"), h: __("Add the customs declaration with its release date."), done: (d.customs_entries || []).some((c) => c.release_date), field: "customs_entries" },
			{ t: __("Cost invoices"), h: __("Create → Purchase Invoice (Costs) for each supplier."), done: costsInvoiced, field: "costs" },
			{ t: __("Receive the goods"), h: __("Create → Purchase Receipt from this shipment and submit it."), done: f(d.received_date), field: "received_date" },
			{ t: __("Landed cost"), h: __("Create → Landed Cost Voucher and submit it."), done: f(d.received_date) && (!needsLcv || f(d.landed_cost_voucher)), field: "landed_cost_voucher" },
			{ t: __("Documents received"), h: __("Tick every mandatory document in the checklist."), done: docs.length > 0 && mandatoryDone, field: "documents" },
			{ t: __("Close the shipment"), h: __("Press Close Shipment once everything above is done."), done: closed, field: "status" },
		].filter((s) => !s.skip);
	},

	hidden() {
		try {
			return window.localStorage.getItem("innomate_trade_guide_hidden") === "1";
		} catch (e) {
			return false;
		}
	},

	set_hidden(value) {
		try {
			window.localStorage.setItem("innomate_trade_guide_hidden", value ? "1" : "0");
		} catch (e) {
			// storage unavailable: keep the current view only
		}
	},

	render(frm) {
		const field = frm.fields_dict.guide_html;
		if (!field) return;
		if (window.innomate_trade && innomate_trade._style) innomate_trade._style();
		const $w = field.$wrapper;
		if (frm.is_new() && !frm.doc.direction) {
			$w.html("");
			return;
		}
		const steps = this.steps(frm);
		const done = steps.filter((s) => s.done).length;
		const next = steps.findIndex((s) => !s.done);
		const pct = Math.round((done / steps.length) * 100);
		const hidden = this.hidden();
		const nextText = next === -1 ? __("All steps are done.") : __("Next: {0}", [steps[next].t]);

		let html = `<div class="it-guide"><div style="display:flex;justify-content:space-between;align-items:center">
			<div><b>${__("{0} of {1} steps done", [done, steps.length])}</b> &middot; <span class="text-muted">${frappe.utils.escape_html(nextText)}</span></div>
			<a class="it-toggle text-muted small">${hidden ? __("Show steps") : __("Hide steps")}</a></div>
			<div class="it-bar"><div style="width:${pct}%"></div></div>`;
		if (!hidden) {
			html += `<div class="row">`;
			const half = Math.ceil(steps.length / 2);
			[steps.slice(0, half), steps.slice(half)].forEach((col, c) => {
				html += `<div class="col-sm-6">`;
				col.forEach((s, i) => {
					const n = c * half + i;
					const cls = s.done ? "done" : n === next ? "next" : "";
					html += `<div class="it-step ${cls}" data-field="${s.field}">
						<div class="it-dot">${s.done ? "✓" : n + 1}</div>
						<div><div class="it-title">${frappe.utils.escape_html(s.t)}</div>
						<div class="it-hint">${frappe.utils.escape_html(s.h)}</div></div></div>`;
				});
				html += `</div>`;
			});
			html += `</div>`;
		}
		html += `</div>`;
		$w.html(html);
		$w.find(".it-toggle").on("click", () => {
			this.set_hidden(!hidden);
			this.render(frm);
		});
		$w.find(".it-step").on("click", function () {
			const target = $(this).attr("data-field");
			if (target && frm.fields_dict[target]) frm.scroll_to_field(target);
		});
	},
};

frappe.ui.form.on("Trade Shipment", {
	direction: (frm) => innomate_trade_guide.render(frm),
	mode: (frm) => innomate_trade_guide.render(frm),
	port_of_loading: (frm) => innomate_trade_guide.render(frm),
	port_of_discharge: (frm) => innomate_trade_guide.render(frm),
	etd: (frm) => innomate_trade_guide.render(frm),
	atd: (frm) => innomate_trade_guide.render(frm),
	ata: (frm) => innomate_trade_guide.render(frm),
	acid_no: (frm) => innomate_trade_guide.render(frm),
	do_release_date: (frm) => innomate_trade_guide.render(frm),
	booking_no: (frm) => innomate_trade_guide.render(frm),
	stuffing_date: (frm) => innomate_trade_guide.render(frm),
	bl_release_date: (frm) => innomate_trade_guide.render(frm),
	after_save: (frm) => innomate_trade_guide.render(frm),
});
