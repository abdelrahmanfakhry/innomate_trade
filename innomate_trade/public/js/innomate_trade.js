// Innomate Trade: hover help for import / export abbreviations and fields.
// Loaded on every desk page (hooks.app_include_js).

frappe.provide("innomate_trade");

innomate_trade.GLOSSARY = {
	ACID: "Advance Cargo Information Declaration: the number Egypt's NAFEZA platform issues before goods are shipped. Required to clear sea / air imports.",
	ACI: "Advance Cargo Information: Egypt's customs pre-registration system for imports.",
	NAFEZA: "Egypt's national single window for foreign trade (where ACID numbers are issued).",
	"D/O": "Delivery Order: the shipping line's or airline's release that lets you collect the cargo.",
	DO: "Delivery Order: the shipping line's or airline's release that lets you collect the cargo.",
	ETD: "Estimated Time of Departure: the planned sailing / flight date.",
	ETA: "Estimated Time of Arrival: the planned arrival date.",
	ATD: "Actual Time of Departure: the date the vessel / flight really left.",
	ATA: "Actual Time of Arrival: the date the vessel / flight really arrived (discharged).",
	BL: "Bill of Lading: the carrier's receipt and title document for sea cargo. Whoever holds it can claim the goods.",
	"B/L": "Bill of Lading: the carrier's receipt and title document for sea cargo.",
	MBL: "Master Bill of Lading: issued by the shipping line to the forwarder.",
	HBL: "House Bill of Lading: issued by the forwarder to the shipper.",
	AWB: "Air Waybill: the transport document for air cargo.",
	MAWB: "Master Air Waybill: issued by the airline to the forwarder.",
	HAWB: "House Air Waybill: issued by the forwarder to the shipper.",
	VGM: "Verified Gross Mass: the certified total weight of a packed container, required before loading (SOLAS rule).",
	CBM: "Cubic metre (m³): volume of the cargo. L × W × H in metres.",
	TEU: "Twenty-foot Equivalent Unit: a 20' container = 1 TEU, a 40' = 2 TEU.",
	"W/M": "Weight or Measurement: sea LCL freight is charged on the higher of gross tonnes or CBM (revenue tons).",
	FCL: "Full Container Load: one shipper uses the whole container.",
	LCL: "Less than Container Load: cargo shares a container with other shippers.",
	LC: "Letter of Credit: a bank's promise to pay the seller when the agreed documents are presented.",
	"UCP 600": "ICC rules for letters of credit: documents must be presented within 21 days after shipment and before expiry.",
	UCP: "ICC rules for letters of credit (UCP 600).",
	POL: "Port of Loading: where the cargo is loaded on the vessel / aircraft.",
	POD: "Port of Discharge: where the cargo is unloaded.",
	SI: "Shipping Instructions: the shipper's details the carrier uses to issue the bill of lading.",
	HS: "Harmonized System code: the customs tariff number of a product.",
	CIF: "Cost, Insurance and Freight: goods value + freight + insurance. The usual basis of the customs value.",
	FOB: "Free On Board: the seller loads the goods on the vessel; the buyer pays freight and insurance from there.",
	EXW: "Ex Works: the buyer collects at the seller's premises and pays all transport.",
	FCA: "Free Carrier: the seller hands over to the buyer's carrier; the buyer pays main freight.",
	FAS: "Free Alongside Ship: the seller delivers next to the vessel; the buyer pays loading and freight.",
	CFR: "Cost and Freight: the seller pays freight to the destination port; the buyer insures.",
	CPT: "Carriage Paid To: the seller pays carriage to the named place; the buyer insures.",
	CIP: "Carriage and Insurance Paid To: the seller pays carriage and insurance to the named place.",
	DAP: "Delivered at Place: the seller delivers to the named place, not unloaded, duties unpaid.",
	DPU: "Delivered at Place Unloaded: the seller delivers and unloads at the named place.",
	DDP: "Delivered Duty Paid: the seller delivers with import duties paid.",
	VAT: "Value Added Tax. Import VAT is paid at customs and is normally recoverable (not part of item cost).",
	FIBC: "Flexible Intermediate Bulk Container (jumbo bag, about 1 m³).",
	IBC: "Intermediate Bulk Container: a 1,000 litre tank on a pallet.",
	IATA: "International Air Transport Association: 3-letter airport codes (e.g. CAI).",
	"UN/LOCODE": "United Nations location code: 5-character port code (e.g. EGALY = Alexandria).",
	FX: "Foreign exchange: converts the order currency to company currency.",
	PO: "Purchase Order.",
	SO: "Sales Order.",
	LCV: "Landed Cost Voucher: adds freight, duty and other costs to the value of received stock.",
};

// Extra help for specific fields (doctype -> fieldname -> text)
innomate_trade.FIELD_HELP = {
	"Trade Shipment": {
		guide_html: "Follow the steps in order. Click a step to jump to its field.",
		next_step: "The next thing to do on this shipment. Updated every time it is saved.",
		progress: "Share of the steps already done for this shipment.",
		responsible: "The person following this shipment.",
		direction: "Import = goods you buy from abroad (from a Purchase Order). Export = goods you sell abroad (from a Sales Order).",
		mode: "How the goods travel. It decides which ports, containers and checks apply.",
		status: "Set automatically from the dates you enter. You never pick it by hand.",
		incoterm: "Incoterm: who pays freight and insurance. EXW / FCA / FAS / FOB: buyer pays main freight. CFR / CPT: seller pays freight. CIF / CIP: seller pays freight + insurance. DAP / DPU / DDP: seller delivers.",
		invoice_value: "Goods value of the linked orders, in the order currency.",
		exchange_rate: "1 unit of the order currency in company currency. Fetched automatically from Currency Exchange; type it to override.",
		lc_documents_deadline: "Last day to present the LC documents to the bank: shipment date + 21 days (UCP 600), never after the LC expiry.",
		received_date: "Filled when the first Purchase Receipt linked to this shipment is submitted.",
		landed_cost_voucher: "Created from this shipment with Create → Landed Cost Voucher.",
		customs_value: "Customs value (CIF) = goods + freight + insurance in company currency, depending on the Incoterm.",
		estimated_customs_duty: "Customs value split over the order items by value × each item's Customs Duty %.",
		estimated_import_vat: "(Customs value + duty) × Import VAT rate from settings (default 14%).",
		landed_cost_factor: "Landed cost ÷ goods value. 1.18 means every 1.00 of supplier price costs 1.18 landed.",
		cost_percent_of_value: "All logistics costs as a % of the goods value.",
		volume_utilization: "Cargo CBM ÷ total container capacity.",
		weight_utilization: "Cargo weight ÷ total container max payload.",
		transit_days: "Days from ATD to ATA.",
		delay_days: "Import: ATA − ETA. Export: ATD − ETD. Positive = late.",
		total_demurrage_amount: "Estimated demurrage / detention for all containers: days over free time × daily rate.",
		documents: "Tick Received when each document arrives. Documents marked Mandatory must be received before closing.",
		costs: "One line per cost (freight, customs, trucking...). Enter the estimate; the actual fills in when the Purchase Invoice is submitted.",
	},
	"Trade Shipment Container": {
		free_days: "Days the line allows before charging. Blank = container type default, then settings default.",
		free_time_ends: "Last free day. After it, demurrage / detention is charged.",
		demurrage_days: "Days past the free time (until empty return for imports, until ATD for exports).",
		gate_out_date: "Import: full container leaves the port. Export: empty container picked up for stuffing.",
	},
	"Trade Shipment Cost": {
		add_to_landed_cost: "Ticked lines are added to the item cost by the Landed Cost Voucher. Import VAT is always excluded.",
		cost_type: "From the cost item. Drives the customs value and landed cost estimates.",
	},
	"Letter of Credit": {
		tolerance_percent: "Allowed over-shipment, e.g. 5% lets shipments reach 105% of the LC amount.",
		utilized_amount: "Invoice value of all shipments linked to this LC (same currency).",
		latest_shipment_date: "Goods must ship on or before this date.",
		payment_terms: "At Sight: paid when documents are accepted. Deferred: paid X days later.",
	},
};

innomate_trade.explain = function (text) {
	if (!text) return [];
	const found = [];
	const plain = String(text).replace(/<[^>]*>/g, " ");
	Object.keys(innomate_trade.GLOSSARY)
		.sort((a, b) => b.length - a.length)
		.forEach((key) => {
			const esc = key.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");
			const re = new RegExp(`(^|[^A-Za-z0-9/])${esc}([^A-Za-z0-9/]|$)`);
			if (re.test(plain) && !found.some((f) => f.includes(key))) found.push(key);
		});
	return found.map((k) => `${k}: ${__(innomate_trade.GLOSSARY[k])}`);
};

innomate_trade.tooltip_for = function (doctype, df) {
	const parts = [];
	const help = (innomate_trade.FIELD_HELP[doctype] || {})[df.fieldname];
	if (help) parts.push(__(help));
	innomate_trade.explain(df.label).forEach((line) => {
		if (!parts.includes(line)) parts.push(line);
	});
	return parts.join("\n\n");
};

innomate_trade._style = function () {
	if (document.getElementById("innomate-trade-style")) return;
	const style = document.createElement("style");
	style.id = "innomate-trade-style";
	style.textContent =
		".it-help{text-decoration:underline dotted var(--text-muted);text-underline-offset:3px;cursor:help}" +
		".it-guide .it-step{display:flex;gap:10px;align-items:flex-start;padding:6px 8px;border-radius:6px;cursor:pointer}" +
		".it-guide .it-step:hover{background:var(--subtle-fg)}" +
		".it-guide .it-dot{flex:0 0 22px;height:22px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:600;border:1px solid var(--border-color)}" +
		".it-guide .done .it-dot{background:var(--green-100);color:var(--green-700);border-color:var(--green-300)}" +
		".it-guide .next .it-dot{background:var(--blue-100);color:var(--blue-700);border-color:var(--blue-400)}" +
		".it-guide .next{background:var(--blue-50)}" +
		".it-guide .it-title{font-weight:600}.it-guide .done .it-title{color:var(--text-muted);text-decoration:line-through}" +
		".it-guide .it-hint{font-size:12px;color:var(--text-muted)}" +
		".it-guide .it-bar{height:6px;background:var(--gray-200);border-radius:3px;overflow:hidden;margin:6px 0 10px}" +
		".it-guide .it-bar>div{height:100%;background:var(--green-500)}";
	document.head.appendChild(style);
};

innomate_trade._tip = function ($el, text) {
	if (!$el || !$el.length || !text) return;
	$el.attr("title", text).addClass("it-help");
};

innomate_trade.apply_glossary = function (frm) {
	if (!frm || !frm.meta) return;
	innomate_trade._style();
	(frm.meta.fields || []).forEach((df) => {
		const field = frm.fields_dict[df.fieldname];
		if (!field) return;
		const text = innomate_trade.tooltip_for(frm.doctype, df);
		if (!text) return;
		if (["Section Break", "Tab Break"].includes(df.fieldtype)) {
			innomate_trade._tip($(field.wrapper || field.$wrapper).find(".section-head, .head-title").first(), text);
			innomate_trade._tip(frm.$wrapper.find(`.form-tabs [data-fieldname="${df.fieldname}"]`).first(), text);
			return;
		}
		const $w = field.$wrapper || $(field.wrapper);
		innomate_trade._tip($w.find(".control-label, .label-area, .grid-field-label").first(), text);
		if (df.fieldtype === "Table" && field.grid) {
			const child = frappe.get_meta(df.options);
			(child ? child.fields : []).forEach((cdf) => {
				const tip = innomate_trade.tooltip_for(df.options, cdf);
				if (tip) {
					innomate_trade._tip(
						field.grid.wrapper.find(`.grid-heading-row [data-fieldname="${cdf.fieldname}"] .static-area`),
						tip
					);
				}
			});
		}
	});
};

innomate_trade.watch = function (frm) {
	innomate_trade.apply_glossary(frm);
	if (frm.__it_observer || !window.MutationObserver) return;
	let timer = null;
	frm.__it_observer = new MutationObserver(() => {
		clearTimeout(timer);
		timer = setTimeout(() => innomate_trade.apply_glossary(frm), 250);
	});
	frm.__it_observer.observe(frm.wrapper, { childList: true, subtree: true });
};

[
	"Trade Shipment",
	"Letter of Credit",
	"Import Export Settings",
	"Trade Port",
	"Trade Container Type",
	"Trade Package Type",
	"Purchase Order",
	"Sales Order",
	"Purchase Receipt",
	"Purchase Invoice",
	"Delivery Note",
	"Landed Cost Voucher",
	"Item",
].forEach((doctype) => {
	frappe.ui.form.on(doctype, {
		refresh(frm) {
			setTimeout(() => innomate_trade.watch(frm), 300);
		},
	});
});

// Report tables and list views: explain abbreviations in column headers.
innomate_trade.REPORTS = [
	"Shipments In Transit", "Shipment Cost Analysis", "Letter of Credit Register", "Demurrage Risk",
	"Landed Cost by Item", "Customs Duty and VAT", "Shipment Lead Time", "Logistics Supplier Performance",
	"Document Checklist Status",
];
innomate_trade.LISTS = ["Trade Shipment", "Letter of Credit", "Trade Port", "Trade Container Type", "Trade Package Type"];

innomate_trade.apply_headers = function () {
	const route = (frappe.get_route && frappe.get_route()) || [];
	const onReport = route[0] === "query-report" && innomate_trade.REPORTS.includes(route[1]);
	const onList = route[0] === "List" && innomate_trade.LISTS.includes(route[1]);
	if (!onReport && !onList) return;
	innomate_trade._style();
	const selector = onReport ? ".dt-cell--header .dt-cell__content" : ".list-row-head .list-row-col span, .list-row-head .list-subject span";
	$(selector).each(function () {
		const $el = $(this);
		if ($el.attr("data-it-done")) return;
		const lines = innomate_trade.explain($el.text());
		$el.attr("data-it-done", 1);
		if (lines.length) innomate_trade._tip($el, lines.join("\n\n"));
	});
};

$(document).ready(() => {
	if (!window.MutationObserver) return;
	let timer = null;
	new MutationObserver(() => {
		clearTimeout(timer);
		timer = setTimeout(innomate_trade.apply_headers, 400);
	}).observe(document.body, { childList: true, subtree: true });
});
