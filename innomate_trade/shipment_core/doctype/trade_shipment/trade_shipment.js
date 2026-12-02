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

		frm.set_query("letter_of_credit", () => {
			const filters = { lc_type: frm.doc.direction, company: frm.doc.company, status: ["in", ["Draft", "Opened", "Amended"]] };
			if (frm.doc.direction === "Import" && frm.doc.supplier) filters.supplier = frm.doc.supplier;
			if (frm.doc.direction === "Export" && frm.doc.customer) filters.customer = frm.doc.customer;
			return { filters };
		});

		frm.set_query("cost_item", "costs", () => ({ filters: { is_stock_item: 0, disabled: 0 } }));
	},

	refresh(frm) {
		frm.trigger("set_status_indicator");
		innomate_trade_guide.render(frm);
		innomate_trade_alerts.show(frm);

		frm.add_custom_button(__("Take a Tour"), () => innomate_trade_tour.start(frm), __("Help"));
		frm.add_custom_button(__("How this screen works"), () => innomate_trade_help.show(frm), __("Help"));

		if (frm.is_new()) return;

		if (frm.doc.status === "Closed") {
			if (frappe.user.has_role(["Trade Manager", "System Manager"])) {
				frm.add_custom_button(__("Reopen"), () =>
					frappe.confirm(__("Reopen this shipment so it can be edited again?"), () =>
						frappe.call({ method: `${TS_METHOD}.reopen_shipment`, args: { name: frm.doc.name } }).then(() => frm.reload_doc())
					)
				);
			}
			frm.set_intro(__("This shipment is closed and locked. A Trade Manager can reopen it."), "blue");
			frm.disable_form();
			return;
		}

		const has_orders = (frm.doc.orders || []).length > 0;
		if (frm.doc.direction === "Import") {
			if (has_orders) {
				frm.add_custom_button(__("Purchase Receipt"), () => innomate_trade_actions.receipt(frm), __("Create"));
			}
			if (frm.doc.received_date && !frm.doc.landed_cost_voucher) {
				frm.add_custom_button(__("Landed Cost Voucher"), () => innomate_trade_actions.lcv(frm), __("Create"));
			}
		} else if (has_orders) {
			frm.add_custom_button(__("Delivery Note"), () => innomate_trade_actions.delivery(frm), __("Create"));
		}
		if ((frm.doc.costs || []).some((r) => r.supplier && !r.purchase_invoice)) {
			frm.add_custom_button(__("Purchase Invoice (Costs)"), () => frm.trigger("make_cost_invoice"), __("Create"));
		}

		frm.add_custom_button(__("What's missing to close?"), () => innomate_trade_actions.check_close(frm, false));
		frm.add_custom_button(__("Close Shipment"), () => innomate_trade_actions.check_close(frm, true));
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
			frappe.msgprint({
				title: __("Nothing to invoice yet"),
				message: __("Add cost lines on the <b>Costs</b> tab first, each with a <b>Supplier</b> and an <b>Estimated</b> amount."),
				indicator: "blue",
			});
			return;
		}
		frappe.prompt(
			{
				fieldname: "supplier", fieldtype: "Select", label: __("Which supplier's bill are you entering?"),
				options: suppliers, reqd: 1, default: suppliers[0],
				description: __("A draft Purchase Invoice opens with that supplier's cost lines. Correct the amounts from the bill, then Submit."),
			},
			(values) =>
				frappe
					.call({ method: `${TS_METHOD}.make_purchase_invoice`, args: { source_name: frm.doc.name, supplier: values.supplier }, freeze: true })
					.then((r) => {
						if (!r.message) return;
						const doc = frappe.model.sync(r.message)[0];
						frappe.set_route("Form", doc.doctype, doc.name);
					}),
			__("Create Purchase Invoice for Costs"),
			__("Create")
		);
	},

	direction(frm) {
		frm.set_value("naming_series", frm.doc.direction === "Export" ? "EXP-.YY.-.#####" : "IMP-.YY.-.#####");
		frm.set_value(frm.doc.direction === "Export" ? "supplier" : "customer", null);
		(frm.doc.orders || []).forEach((row) =>
			frappe.model.set_value(row.doctype, row.name, "reference_doctype", frm.doc.direction === "Export" ? "Sales Order" : "Purchase Order")
		);
		innomate_trade_guide.render(frm);
	},

	mode(frm) {
		["port_of_loading", "port_of_discharge"].forEach((f) => frm.set_value(f, null));
		const allowed = { Sea: ["", "FCL", "LCL", "Break Bulk"], Air: ["", "Air Cargo", "Courier"], Land: ["", "Truck"] };
		if (frm.doc.load_type && !(allowed[frm.doc.mode] || []).includes(frm.doc.load_type)) frm.set_value("load_type", "");
		innomate_trade_guide.render(frm);
	},
});

frappe.ui.form.on("Trade Shipment Order", {
	orders_add(frm, cdt, cdn) {
		frappe.model.set_value(cdt, cdn, "reference_doctype", frm.doc.direction === "Export" ? "Sales Order" : "Purchase Order");
	},
});

frappe.ui.form.on("Trade Shipment Package", {
	length_cm: calc_package,
	width_cm: calc_package,
	height_cm: calc_package,
	qty: calc_package,
});

frappe.ui.form.on("Trade Shipment Document", {
	received(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.received && !row.received_date) frappe.model.set_value(cdt, cdn, "received_date", frappe.datetime.get_today());
	},
});

function calc_package(frm, cdt, cdn) {
	const p = locals[cdt][cdn];
	const vol = flt(p.length_cm) * flt(p.width_cm) * flt(p.height_cm) * cint(p.qty);
	frappe.model.set_value(cdt, cdn, "cbm", flt(vol / 1000000, 3));
	frappe.model.set_value(cdt, cdn, "volumetric_weight_kg", flt(vol / 6000, 2));
}

// ---------------------------------------------------------------- actions
const innomate_trade_actions = {
	receipt: (frm) => frappe.model.open_mapped_doc({ method: `${TS_METHOD}.make_purchase_receipt`, frm }),
	lcv: (frm) => frappe.model.open_mapped_doc({ method: `${TS_METHOD}.make_landed_cost_voucher`, frm }),
	delivery: (frm) => frappe.model.open_mapped_doc({ method: `${TS_METHOD}.make_delivery_note`, frm }),

	check_close(frm, and_close) {
		const go = () =>
			frappe.call({ method: `${TS_METHOD}.get_close_check`, args: { name: frm.doc.name } }).then((r) => {
				const blockers = r.message || [];
				if (blockers.length) {
					frappe.msgprint({
						title: __("Before this shipment can be closed"),
						message: `<p>${__("Finish these first:")}</p><ul>${blockers.map((b) => `<li>${b}</li>`).join("")}</ul>`,
						indicator: "orange",
					});
					return;
				}
				if (!and_close) {
					frappe.msgprint({ title: __("Ready to close"), message: __("Everything is done. Press <b>Close Shipment</b>."), indicator: "green" });
					return;
				}
				frappe.confirm(__("Everything is done. Close this shipment? It will be locked for editing."), () =>
					frappe.call({ method: `${TS_METHOD}.close_shipment`, args: { name: frm.doc.name } }).then(() => frm.reload_doc())
				);
			});
		if (frm.is_dirty()) frm.save().then(go);
		else go();
	},
};

// ---------------------------------------------------------------- alerts at the top of the form
const innomate_trade_alerts = {
	show(frm) {
		const d = frm.doc;
		if (frm.is_new() || d.status === "Closed") return;
		const today = frappe.datetime.get_today();
		const diff = (a) => frappe.datetime.get_diff(a, today);
		const alerts = [];

		if (d.eta && !d.ata && diff(d.eta) < 0) alerts.push(["red", __("ETA {0} has passed but ATA is not entered. Has it arrived?", [frappe.datetime.str_to_user(d.eta)])]);
		if (d.etd && !d.atd && diff(d.etd) < 0) alerts.push(["orange", __("ETD {0} has passed but ATD is not entered. Has it departed?", [frappe.datetime.str_to_user(d.etd)])]);
		if (d.direction === "Import" && d.mode !== "Land" && !d.acid_no) alerts.push(["orange", __("No ACID No. yet. Register the shipment on NAFEZA before it ships.")]);
		if (d.direction === "Import" && d.eta && !d.do_release_date && diff(d.eta) >= 0 && diff(d.eta) <= 3) alerts.push(["orange", __("Arrives in {0} day(s) and the Delivery Order is not released yet.", [diff(d.eta)])]);
		(d.containers || []).forEach((c) => {
			const done = d.direction === "Import" ? c.empty_return_date : d.atd;
			if (!c.free_time_ends || done) return;
			const left = diff(c.free_time_ends);
			if (left < 0) alerts.push(["red", __("Container {0}: free time ended {1} day(s) ago. Demurrage is being charged.", [c.container_no || c.idx, -left])]);
			else if (left <= 3) alerts.push(["orange", __("Container {0}: free time ends in {1} day(s).", [c.container_no || c.idx, left])]);
		});
		if (d.direction === "Export") {
			[["documents_cutoff", __("Documents cut-off")], ["cargo_cutoff", __("Cargo cut-off")], ["vgm_cutoff", __("VGM cut-off")]].forEach(([f, label]) => {
				if (d[f] && !d.atd) {
					const left = diff(d[f].slice(0, 10));
					if (left >= 0 && left <= 2) alerts.push(["orange", __("{0} is in {1} day(s).", [label, left])]);
				}
			});
		}
		if (d.lc_documents_deadline && d.atd) {
			const left = diff(d.lc_documents_deadline);
			if (left >= 0 && left <= 5) alerts.push(["orange", __("LC documents must reach the bank within {0} day(s).", [left])]);
			if (left < 0) alerts.push(["red", __("The LC documents deadline has passed.")]);
		}
		if (flt(d.weight_utilization) > 100 || flt(d.volume_utilization) > 100) alerts.push(["red", __("Cargo is more than the containers can take. Add a container or change the type.")]);

		if (!alerts.length) return;
		const color = alerts.some(([c]) => c === "red") ? "red" : "orange";
		const html = alerts.slice(0, 5).map(([, text]) => `• ${frappe.utils.escape_html(text)}`).join("<br>");
		frm.dashboard.set_headline_alert(html, color);
	},
};

// ---------------------------------------------------------------- step-by-step guide
const innomate_trade_guide = {
	filled: (v) => v !== undefined && v !== null && v !== "" && v !== 0,

	steps(frm) {
		const d = frm.doc;
		const f = this.filled;
		const counts = (d.__onload && d.__onload.linked_counts) || {};
		const costs = d.costs || [];
		const docs = d.documents || [];
		const mandatoryDone = docs.length > 0 && docs.filter((x) => x.mandatory).every((x) => x.received);
		const costsInvoiced = costs.length > 0 && costs.every((c) => c.purchase_invoice);
		const needsLcv = costs.some((c) => c.add_to_landed_cost && c.purchase_invoice);
		const cargo = (d.containers || []).length > 0 || (d.packages || []).length > 0;
		const cleared = (d.customs_entries || []).some((c) => c.release_date);
		const closed = d.status === "Closed";
		const saved = !frm.is_new();
		const act = (label, fn) => (saved ? { label, fn } : null);

		if (d.direction === "Export") {
			return [
				{ t: __("Link the Sales Order"), h: __("Create the shipment from a submitted Sales Order (Create → Trade Shipment), or add it under Orders."), done: (d.orders || []).length > 0, field: "orders" },
				{ t: __("Route and plan dates"), h: __("Pick the port of loading and discharge, then the planned ETD and ETA."), done: f(d.port_of_loading) && f(d.port_of_discharge) && f(d.etd), field: "port_of_loading" },
				{ t: __("Book with the carrier"), h: __("Enter the Booking No. and the cut-off dates you received from the carrier."), done: f(d.booking_no), field: "booking_no" },
				{ t: __("Containers and packages"), h: __("Add each container (number, seal, VGM weight) and the package sizes and weights."), done: cargo, field: d.mode === "Air" ? "packages" : "containers" },
				{ t: __("Stuffing"), h: __("Enter the empty pickup date on each container and the stuffing date."), done: f(d.stuffing_date), skip: d.mode === "Air", field: "stuffing_date" },
				{ t: __("Delivery Note"), h: __("Create the Delivery Note from this shipment and submit it when the goods leave."), done: counts["Delivery Note"] > 0, field: "orders", action: act(__("Create Delivery Note"), () => innomate_trade_actions.delivery(frm)) },
				{ t: __("Export customs"), h: __("Add the customs declaration and its release date on the Documents & BL tab."), done: cleared, field: "customs_entries" },
				{ t: __("Departure"), h: __("Enter ATD on the day the vessel or flight leaves."), done: f(d.atd), field: "atd" },
				{ t: __("BL released"), h: __("Update the BL status and enter the BL release date."), done: f(d.bl_release_date), field: "bl_release_date" },
				{ t: __("Cost invoices"), h: __("Enter each supplier's bill: Create → Purchase Invoice (Costs)."), done: costsInvoiced, field: "costs", action: act(__("Enter a supplier bill"), () => frm.trigger("make_cost_invoice")) },
				{ t: __("Documents received"), h: __("Tick Received on every mandatory document in the checklist."), done: mandatoryDone, field: "documents" },
				{ t: __("Close the shipment"), h: __("When all steps are ticked, close the shipment."), done: closed, field: "status", action: act(__("Close Shipment"), () => innomate_trade_actions.check_close(frm, true)) },
			].filter((s) => !s.skip);
		}
		return [
			{ t: __("Link the Purchase Order"), h: __("Create the shipment from a submitted Purchase Order (Create → Trade Shipment), or add it under Orders."), done: (d.orders || []).length > 0, field: "orders" },
			{ t: __("Route and plan dates"), h: __("Pick the port of loading and discharge, then the planned ETD and ETA."), done: f(d.port_of_loading) && f(d.port_of_discharge) && f(d.etd), field: "port_of_loading" },
			{ t: __("Register ACID (NAFEZA)"), h: __("Register the shipment on NAFEZA and enter the ACID No. and date here, before it ships."), done: f(d.acid_no), skip: d.mode === "Land", field: "acid_no" },
			{ t: __("Containers and packages"), h: __("Add each container (number and type) and the package sizes and weights."), done: cargo, field: d.mode === "Air" ? "packages" : "containers" },
			{ t: __("Estimated costs"), h: __("Add a line for each expected cost (freight, insurance, customs, trucking...) with supplier and estimate."), done: costs.length > 0, field: "costs" },
			{ t: __("Departure"), h: __("Enter ATD on the day the vessel or flight leaves."), done: f(d.atd), field: "atd" },
			{ t: __("Arrival"), h: __("Enter ATA on the day it arrives, and the arrival notice date."), done: f(d.ata), field: "ata" },
			{ t: __("Delivery Order released"), h: __("Enter the D/O No. and release date from the shipping line or airline."), done: f(d.do_release_date), field: "do_release_date" },
			{ t: __("Customs clearance"), h: __("Add the customs declaration and its release date on the Documents & BL tab."), done: cleared, field: "customs_entries" },
			{ t: __("Cost invoices"), h: __("Enter each supplier's bill: Create → Purchase Invoice (Costs)."), done: costsInvoiced, field: "costs", action: act(__("Enter a supplier bill"), () => frm.trigger("make_cost_invoice")) },
			{ t: __("Receive the goods"), h: __("When the goods reach the warehouse, create the Purchase Receipt from here and submit it."), done: f(d.received_date), field: "received_date", action: act(__("Create Purchase Receipt"), () => innomate_trade_actions.receipt(frm)) },
			{ t: __("Landed cost"), h: __("Add the freight, duty and other costs to the stock value: create and submit the Landed Cost Voucher."), done: f(d.received_date) && (!needsLcv || f(d.landed_cost_voucher)), field: "landed_cost_voucher", action: f(d.received_date) ? act(__("Create Landed Cost Voucher"), () => innomate_trade_actions.lcv(frm)) : null },
			{ t: __("Documents received"), h: __("Tick Received on every mandatory document in the checklist."), done: mandatoryDone, field: "documents" },
			{ t: __("Close the shipment"), h: __("When all steps are ticked, close the shipment."), done: closed, field: "status", action: act(__("Close Shipment"), () => innomate_trade_actions.check_close(frm, true)) },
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
		const steps = this.steps(frm);
		const done = steps.filter((s) => s.done).length;
		const nextIdx = steps.findIndex((s) => !s.done);
		const next = nextIdx === -1 ? null : steps[nextIdx];
		const pct = Math.round((done / steps.length) * 100);
		const hidden = this.hidden();
		const esc = frappe.utils.escape_html;

		let html = `<div class="it-guide">`;
		if (next) {
			const label = next.action ? next.action.label : __("Go there");
			html += `<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 12px;border:1px solid var(--blue-300);background:var(--blue-50);border-radius:8px;margin-bottom:8px">
				<div><div class="text-muted small">${__("Step {0} of {1} · what to do now", [nextIdx + 1, steps.length])}</div>
				<div style="font-size:15px;font-weight:600">${esc(next.t)}</div>
				<div class="it-hint">${esc(next.h)}</div></div>
				<button class="btn btn-sm ${next.action ? "btn-primary" : "btn-default"} it-next-action" style="white-space:nowrap">${esc(label)}</button></div>`;
		} else {
			html += `<div style="padding:10px 12px;border:1px solid var(--green-300);background:var(--green-50);border-radius:8px;margin-bottom:8px;font-weight:600">${__("All steps are done.")}</div>`;
		}
		html += `<div style="display:flex;justify-content:space-between;align-items:center">
			<div class="small"><b>${__("{0} of {1} steps done", [done, steps.length])}</b></div>
			<a class="it-toggle text-muted small">${hidden ? __("Show all steps") : __("Hide steps")}</a></div>
			<div class="it-bar"><div style="width:${pct}%"></div></div>`;
		if (!hidden) {
			html += `<div class="row">`;
			const half = Math.ceil(steps.length / 2);
			[steps.slice(0, half), steps.slice(half)].forEach((col, c) => {
				html += `<div class="col-sm-6">`;
				col.forEach((s, i) => {
					const n = c * half + i;
					const cls = s.done ? "done" : n === nextIdx ? "next" : "";
					html += `<div class="it-step ${cls}" data-idx="${n}">
						<div class="it-dot">${s.done ? "✓" : n + 1}</div>
						<div><div class="it-title">${esc(s.t)}</div><div class="it-hint">${esc(s.h)}</div></div></div>`;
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
		$w.find(".it-next-action").on("click", () => {
			if (next && next.action) next.action.fn();
			else if (next && frm.fields_dict[next.field]) frm.scroll_to_field(next.field);
		});
		$w.find(".it-step").on("click", function () {
			const s = steps[cint($(this).attr("data-idx"))];
			if (s && frm.fields_dict[s.field]) frm.scroll_to_field(s.field);
		});
	},
};

frappe.ui.form.on("Trade Shipment", {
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

// ---------------------------------------------------------------- guided tour
const innomate_trade_tour = {
	steps(frm) {
		const d = frm.doc;
		const imp = d.direction !== "Export";
		const list = [
			["guide_html", __("Your to-do list"), __("This panel always tells you the next thing to do. Press its button, or click any step to jump to its field.")],
			["direction", __("Import or Export"), __("Import = goods you buy from abroad. Export = goods you sell abroad. It changes the steps and tabs.")],
			["mode", __("Sea, Air or Land"), __("How the goods travel. Ports, containers and checks follow this choice.")],
			[imp ? "supplier" : "customer", imp ? __("Supplier") : __("Customer"), __("Filled from the order. It must match the linked orders.")],
			["incoterm", __("Incoterm"), __("Who pays freight and insurance (EXW, FOB, CIF...). Hover over the label for the meaning.")],
			["letter_of_credit", __("Letter of Credit"), __("If the order is paid by LC, pick it here. The LC deadline is then calculated for you.")],
			["orders", __("Orders"), imp ? __("The Purchase Order(s) in this shipment. Add more if several orders ship together.") : __("The Sales Order(s) in this shipment.")],
			["port_of_loading", __("Ports"), __("Where the goods are loaded and unloaded. Only ports of the chosen mode are offered.")],
			["etd", __("Planned dates"), __("ETD and ETA are the plan. ATD and ATA are what really happened; enter them on the day.")],
			[imp ? "acid_no" : "booking_no", imp ? __("ACID No.") : __("Booking No."), imp ? __("From NAFEZA. Sea and air imports cannot be marked Arrived without it.") : __("From the carrier. Cut-off dates below trigger reminders.")],
			["documents", __("Document checklist"), __("Tick each document as it arrives. Mandatory ones must be ticked before closing.")],
			[d.mode === "Air" ? "packages" : "containers", d.mode === "Air" ? __("Packages") : __("Containers"), __("Sizes, weights and container numbers. CBM, TEU and demurrage are calculated for you.")],
			["costs", __("Costs"), __("One line per cost with an estimate. Actual amounts fill in from the supplier bills.")],
		];
		return list
			.filter(([field]) => {
				const fd = frm.fields_dict[field];
				return fd && !fd.df.hidden && fd.disp_status !== "None";
			})
			.map(([fieldname, title, description], i) => ({ idx: i + 1, fieldname, title, description, position: "Bottom" }));
	},

	start(frm) {
		const steps = this.steps(frm);
		try {
			if (!frm.tour || !frappe.ui.form.FormTour) throw new Error("no tour");
			frm.tour.tour = { steps, save_on_complete: 0 };
			frm.tour.init_driver();
			frm.tour.build_steps();
			frm.tour.update_driver_steps();
			frm.tour.start();
		} catch (e) {
			innomate_trade_help.show(frm);
		}
	},
};

// ---------------------------------------------------------------- help dialog
const innomate_trade_help = {
	show(frm) {
		const imp = frm.doc.direction !== "Export";
		const rows = [
			[__("Details"), __("Import or export, sea / air / land, the supplier or customer, Incoterm, LC and the linked orders.")],
			[__("Route & Dates"), __("Ports, vessel or flight, and the dates: ETD / ETA = plan, ATD / ATA = actual.")],
			imp ? [__("Import"), __("ACID No. (NAFEZA), pre-alert, arrival notice and Delivery Order. Receipt and landed cost links appear here.")]
				: [__("Export"), __("Booking No., cut-off dates, shipping instructions and stuffing.")],
			[__("Documents & BL"), __("Bill of lading numbers and status, the document checklist, and customs declarations.")],
			[__("Cargo"), __("Containers and packages. CBM, TEU, chargeable weight, utilization and demurrage are calculated.")],
			[__("Costs"), __("Every cost with an estimate; actuals fill in from supplier bills. Customs value, duty, VAT and landed cost are estimated for you.")],
		];
		const tips = [
			__("The status changes by itself from the dates you enter. You never set it."),
			__("Labels with a dotted underline explain themselves: hover over them."),
			__("If something is impossible (e.g. arrival before departure) the save is refused and the message says what to fix."),
			__("Use <b>What's missing to close?</b> at any time to see what is left."),
		];
		const d = new frappe.ui.Dialog({
			title: __("How the Trade Shipment screen works"),
			size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }],
			primary_action_label: __("Take the Tour"),
			primary_action: () => {
				d.hide();
				innomate_trade_tour.start(frm);
			},
		});
		d.fields_dict.body.$wrapper.html(
			`<p>${__("One shipment = one container load or consignment, from order to closing. Work from top to bottom and follow the <b>what to do now</b> box.")}</p>
			<table class="table table-bordered"><thead><tr><th style="width:150px">${__("Tab")}</th><th>${__("What goes there")}</th></tr></thead><tbody>
			${rows.map(([a, b]) => `<tr><td><b>${a}</b></td><td>${b}</td></tr>`).join("")}</tbody></table>
			<ul>${tips.map((t) => `<li>${t}</li>`).join("")}</ul>`
		);
		d.show();
	},
};
