frappe.listview_settings["Trade Shipment"] = {
	add_fields: ["status", "direction", "eta"],
	get_indicator(doc) {
		const colors = {
			Draft: "gray", Ordered: "blue", Booked: "blue", Shipped: "orange", Stuffed: "orange",
			Arrived: "yellow", "D/O Released": "yellow", Cleared: "purple", Departed: "orange",
			Received: "green", "BL Released": "green", Closed: "darkgrey",
		};
		return [__(doc.status), colors[doc.status] || "gray", `status,=,${doc.status}`];
	},
};
