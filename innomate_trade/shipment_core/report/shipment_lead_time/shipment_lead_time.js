frappe.query_reports["Shipment Lead Time"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "from_date", label: __("ATD From"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -6) },
		{ fieldname: "to_date", label: __("ATD To"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "direction", label: __("Direction"), fieldtype: "Select", options: "\nImport\nExport" },
		{ fieldname: "mode", label: __("Mode"), fieldtype: "Select", options: "\nSea\nAir\nLand" },
		{ fieldname: "carrier", label: __("Carrier"), fieldtype: "Link", options: "Supplier" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "delay_days" && data && data.delay_days > 0) value = `<span style="color:var(--red-500)">${value}</span>`;
		return value;
	},
};
