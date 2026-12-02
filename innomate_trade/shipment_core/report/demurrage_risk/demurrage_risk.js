frappe.query_reports["Demurrage Risk"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "direction", label: __("Direction"), fieldtype: "Select", options: "\nImport\nExport" },
		{ fieldname: "at_risk_only", label: __("Only free time ending within 3 days or passed"), fieldtype: "Check", default: 1 },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "days_left" && data && data.days_left !== null && data.days_left !== undefined) {
			const color = data.days_left < 0 ? "var(--red-500)" : data.days_left <= 3 ? "var(--orange-500)" : "inherit";
			value = `<span style="color:${color};font-weight:600">${value}</span>`;
		}
		return value;
	},
};
