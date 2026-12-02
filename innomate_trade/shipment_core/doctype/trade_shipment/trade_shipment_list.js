frappe.listview_settings["Trade Shipment"] = {
	add_fields: ["status", "direction", "eta", "progress", "next_step"],
	get_indicator(doc) {
		const colors = {
			Draft: "gray", Ordered: "blue", Booked: "blue", Shipped: "orange", Stuffed: "orange",
			Arrived: "yellow", "D/O Released": "yellow", Cleared: "purple", Departed: "orange",
			Received: "green", "BL Released": "green", Closed: "darkgrey",
		};
		return [__(doc.status), colors[doc.status] || "gray", `status,=,${doc.status}`];
	},
	formatters: {
		progress(value) {
			const pct = Math.round(flt(value));
			const color = pct >= 100 ? "var(--green-500)" : pct >= 50 ? "var(--blue-500)" : "var(--orange-400)";
			return `<div title="${pct}%" style="display:flex;align-items:center;gap:6px">
				<div style="flex:1;height:6px;background:var(--gray-200);border-radius:3px;overflow:hidden;min-width:50px">
				<div style="width:${pct}%;height:100%;background:${color}"></div></div><span class="small">${pct}%</span></div>`;
		},
	},
	onload(listview) {
		listview.page.add_inner_button(__("New Import from a Purchase Order"), () =>
			frappe.msgprint({
				title: __("How to start an import"),
				message: __("Open the submitted <b>Purchase Order</b> and click <b>Create → Trade Shipment</b>. Everything from the order is filled in for you."),
				indicator: "blue",
			})
		);
		listview.page.add_inner_button(__("New Export from a Sales Order"), () =>
			frappe.msgprint({
				title: __("How to start an export"),
				message: __("Open the submitted <b>Sales Order</b> and click <b>Create → Trade Shipment</b>. Everything from the order is filled in for you."),
				indicator: "blue",
			})
		);
	},
};
