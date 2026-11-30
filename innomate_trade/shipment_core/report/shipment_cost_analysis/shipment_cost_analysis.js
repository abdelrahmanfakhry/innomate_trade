frappe.query_reports["Shipment Cost Analysis"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company",
		  default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date",
		  default: frappe.datetime.add_months(frappe.datetime.get_today(), -3) },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "direction", label: __("Direction"), fieldtype: "Select", options: "\nImport\nExport" },
		{ fieldname: "mode", label: __("Mode"), fieldtype: "Select", options: "\nSea\nAir\nLand" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "cost_variance" && data && data.cost_variance > 0) {
			value = `<span style="color: var(--red-500);">${value}</span>`;
		}
		return value;
	},
};
