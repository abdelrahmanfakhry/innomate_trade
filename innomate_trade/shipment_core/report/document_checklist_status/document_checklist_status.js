frappe.query_reports["Document Checklist Status"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "direction", label: __("Direction"), fieldtype: "Select", options: "\nImport\nExport" },
		{ fieldname: "missing_only", label: __("Only shipments with missing documents"), fieldtype: "Check", default: 1 },
	],
};
