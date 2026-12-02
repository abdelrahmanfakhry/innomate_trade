// Copyright (c) 2026, Innomate and contributors
// For license information, please see license.txt

frappe.ui.form.on("Import Export Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Load Standard Master Data"), () =>
			frappe.confirm(
				__("Add standard ports, container types, package types, supplier groups and documents? Existing records are not changed."),
				() => frappe.call({ method: "innomate_trade.setup.master_data.load_master_data", freeze: true }).then(() => frm.reload_doc())
			)
		);
		frm.trigger("render_setup");
	},

	render_setup(frm) {
		const $w = frm.fields_dict.setup_html && frm.fields_dict.setup_html.$wrapper;
		if (!$w) return;
		frappe
			.call("innomate_trade.shipment_core.doctype.import_export_settings.import_export_settings.get_setup_status")
			.then((r) => {
				const items = r.message || [];
				const done = items.filter((i) => i.ok).length;
				const esc = frappe.utils.escape_html;
				let html = `<div style="margin-bottom:8px"><b>${__("{0} of {1} setup steps done", [done, items.length])}</b>
					<span class="text-muted"> · ${__("Finish these once, before the first shipment.")}</span></div><div>`;
				items.forEach((i, n) => {
					html += `<div style="display:flex;gap:10px;align-items:flex-start;padding:6px 0;border-bottom:1px solid var(--border-color)">
						<span class="indicator-pill ${i.ok ? "green" : "orange"}" style="min-width:64px;justify-content:center">${i.ok ? __("Done") : __("To do")}</span>
						<div style="flex:1"><div style="font-weight:600">${esc(i.title)}</div>
						${i.ok ? "" : `<div class="text-muted small">${esc(i.hint)}</div>`}</div>
						${!i.ok && i.route ? `<button class="btn btn-xs btn-default it-open" data-n="${n}">${__("Open")}</button>` : ""}</div>`;
				});
				html += `</div>`;
				$w.html(html);
				$w.find(".it-open").on("click", function () {
					const item = items[cint($(this).attr("data-n"))];
					if (item && item.route) frappe.set_route(...item.route);
				});
			});
	},
});
