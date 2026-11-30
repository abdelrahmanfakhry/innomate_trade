frappe.query_reports["Letter of Credit Register"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company",
		  default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "lc_type", label: __("LC Type"), fieldtype: "Select", options: "\nImport\nExport" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select",
		  options: "\nDraft\nOpened\nAmended\nUtilized\nExpired\nClosed" },
		{ fieldname: "bank", label: __("Bank"), fieldtype: "Link", options: "Bank" },
	],
};
