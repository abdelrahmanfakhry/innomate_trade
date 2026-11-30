frappe.query_reports["Shipments In Transit"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company",
		  default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "direction", label: __("Direction"), fieldtype: "Select", options: "\nImport\nExport" },
		{ fieldname: "mode", label: __("Mode"), fieldtype: "Select", options: "\nSea\nAir\nLand" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "days_to_eta" && data && data.days_to_eta !== null && data.days_to_eta <= 3) {
			value = `<span style="color: var(--red-500); font-weight: 600;">${value}</span>`;
		}
		return value;
	},
};
