# Innomate Trade

Import & export management for **manufacturers** on ERPNext: one shipment file per import or export, linked to Purchase / Sales Orders, with customs, ACI (NAFEZA), demurrage, letters of credit and automatic landed cost.

**Version 0.5.0 · Compatible with Frappe / ERPNext v15 and v16 · English and Arabic.**

## Installation

```bash
cd frappe-bench
bench get-app https://github.com/abdelrahmanfakhry/innomate_trade
bench --site your-site install-app innomate_trade
bench --site your-site migrate
```

The installer:
- creates roles **Import Export Officer** and **Trade Manager**
- adds custom fields to Item, Purchase Order, Sales Order, Purchase Receipt, Purchase Invoice, Delivery Note, Sales Invoice, Journal Entry and Landed Cost Voucher
- creates service items (Ocean Freight, Customs Duty, Trucking, ...) under item group *Import Export Services*
- fills **Import Export Settings** with a default document checklist

## What's inside

| Module | DocType / Report | Purpose |
|---|---|---|
| Shipment Core | **Trade Shipment** | Import or export file: orders, route, dates, ACID, D/O, booking, cut-offs, BL, documents checklist, customs entries, containers, packages, costs |
| Shipment Core | Trade Port, Trade Container Type | Masters |
| Shipment Core | Import Export Settings | ACID rule, free days, demurrage rate, landed cost basis, alert days, default document checklist |
| Trade | **Letter of Credit** | Import / export LCs with amount, tolerance, utilization from shipments, dates and status |
| Reports | 9 reports (see Dashboards and reports) | |
| Workspace | Import Export | Shortcuts, links and reports |
| Print Format | Trade Shipment Packing List | |

## Flow

**Import**
1. Submit the Purchase Order → **Create → Trade Shipment**
2. Fill ACID, ETD/ETA, BL, containers, customs entries, D/O as the shipment moves. Status updates automatically from the dates: Ordered → Shipped → Arrived → D/O Released → Cleared → Received
3. Add cost lines (freight, customs, trucking...) with estimates → **Create → Purchase Invoice (Costs)**. When a Purchase Invoice linked to the shipment is submitted, its service lines update the actual cost.
4. **Create → Purchase Receipt** from the shipment
5. **Create → Landed Cost Voucher**: pulls the receipts and all invoiced costs marked *Add to Landed Cost*
6. **Close Shipment**: blocked until mandatory documents are received, all costs are invoiced and the Landed Cost Voucher is submitted

**Export**
1. Submit the Sales Order → **Create → Trade Shipment**
2. Booking No., cut-offs, stuffing, containers / VGM, export customs, BL status and release
3. **Create → Delivery Note** from the shipment; book freight and export costs with Purchase Invoices linked to the shipment
4. **Close Shipment** after BL release

## Arabic (v0.5.0)

The whole app is translated into Modern Standard Arabic: screens, field labels, help texts, statuses, buttons, the step-by-step guide, the tour, warnings and error messages, reports, dashboard cards and charts, the workspace and the packing list. Trade abbreviations (ETD, ATA, VGM, CBM, TEU, POL...) are kept as used in the industry, and the hover help explains each one in Arabic.

To use it: **User → Language → Arabic (ar)** (or set the default language in System Settings). The layout switches to right-to-left automatically. Translations live in `innomate_trade/translations/ar.csv`; edit a line there to change a wording.

## Built for first-time users (v0.4.0)

Nobody needs training to use it. The screen always says what to do next:

- **"What to do now" box** at the top of each shipment: the next step, why, and a button that does it (Create Purchase Receipt, Enter a supplier bill, Create Landed Cost Voucher, Close Shipment...) or jumps to the right field.
- **Next Step and Progress columns** in the shipment list, so a manager sees where every shipment stands without opening it.
- **Warnings at the top of the form** in plain words: ETA passed but no ATA, ETD passed but no ATD, no ACID yet, D/O not released 3 days before arrival, container free time ending or passed, cut-off in 2 days, LC documents deadline, cargo over container capacity.
- **Help menu → Take a Tour**: a guided tour that highlights each important field and explains it, adapted to import / export and the mode.
- **Help menu → How this screen works**: what goes on each tab, in one page.
- **What's missing to close?** button: lists exactly what is left before the shipment can be closed.
- **Only the buttons that make sense** are shown (no Landed Cost Voucher before goods are received, no cost-invoice button without cost lines, Reopen only for Trade Managers).
- **Required when it matters**: ports become required once the shipment departs, ACID once a sea / air import arrives, Booking No. once an export departs.
- **Examples inside empty fields** (container No., BL No., vessel, booking).
- **Setup checklist** on Import Export Settings: what is still missing before the first shipment (expense accounts on cost items, duty % on items, exchange rates, user roles...), each with an Open button.
- **Hints on orders and LCs**: a submitted PO / SO reminds you to create the shipment; each LC status explains what to do next.

## User experience (v0.3.0)

- **Step-by-step guide** at the top of every Trade Shipment: a progress bar, each step ticked off automatically, the next step highlighted, and a click on a step jumps to its field. Import and export have their own steps; steps that don't apply (ACID on land, stuffing on air) are hidden. Can be collapsed per user.
- **Hover help on every abbreviation** (ACID, D/O, ETD, ATA, MBL, VGM, CBM, TEU, W/M, LC, CIF, FOB, POL...): dotted labels show the meaning on hover, in forms, table column headers, report columns and list views. Key fields also have their own explanation.
- **Fields that don't apply are hidden**: containers and utilization on air shipments, VGM cut-off off sea, W/M only on sea, ACID not on land.
- **Connections tab** on Trade Shipment (orders, receipts, invoices, delivery notes, landed cost vouchers, journal entries) and on Letter of Credit (orders and shipments).

## Validations

Errors block the save; warnings show once, together, and the save goes through.

| Check | Result |
|---|---|
| Actual dates (ATD, ATA, D/O release, BL release, customs release) in the future | Error |
| ETA before ETD · ATA before ATD · export ATD before stuffing · BL release before ATD | Error |
| Customs release before declaration · empty return before gate out | Error |
| Port of loading = port of discharge · port mode ≠ shipment mode | Error |
| Load type not valid for the mode (e.g. FCL on air) · containers on an air shipment | Error |
| Same container twice · package qty < 1 · negative sizes, weights, amounts | Error |
| Stock item used as a cost line | Error |
| LC of the wrong type, company or party, or a closed LC | Error |
| Supplier / customer different from the linked orders | Error |
| LC amount ≤ 0, tolerance outside 0–100%, deferred LC with no days | Error |
| Settings: rates outside 0–100%, negative days, duplicate checklist documents | Error |
| D/O released before ATA · ACID date after ATD · cut-off after ETD | Warning |
| Container No. not in 4 letters + 7 digits format · no VGM on a departed sea export | Warning |
| Freight cost line when the Incoterm says the other party pays freight | Warning |
| Expired LC · missing exchange rate · orders for different parties · duplicate un-invoiced cost | Warning |

Container numbers are cleaned automatically (spaces and dashes removed, upper case), and ticking a document as received fills today's date.

## Dashboards and reports

- **Workspace** *Import Export*: 6 number cards (Open Shipments, Imports In Transit, Awaiting Customs Clearance, Open Exports, Estimated Demurrage, Open Letters of Credit) and charts (Shipments per Month, Shipments by Status, Logistics Cost per Month).
- **Dashboard** *Import Export* (Dashboard view): the cards plus Shipments by Mode and Demurrage per Month.
- **Reports (9):** Shipments In Transit, Demurrage Risk, Document Checklist Status, Shipment Cost Analysis, Landed Cost by Item, Customs Duty and VAT (estimate vs actual), Shipment Lead Time (with average transit per route chart), Logistics Supplier Performance (estimate vs actual by supplier and cost type), Letter of Credit Register.

## Standard master data (loaded automatically)

Loaded on install (or right after the setup wizard on a new site), and on upgrade. Re-load any time with **Import Export Settings → Load Standard Master Data**. It only adds missing records and never changes existing ones.

- **42 ports**: Egyptian sea ports and airports, Saudi ports and airports, Gulf, China, Asia, Europe and US hubs (UN/LOCODE or IATA code)
- **11 container types** with TEU, typical capacity (CBM), max payload and tare: 20GP, 40GP, 40HC, 45HC, 20RF, 40RH, 20OT, 40OT, 20FR, 40FR, LCL
- **10 package types** with standard dimensions (Euro pallet, standard pallet, drum, IBC, jumbo bag...)
- **14 cost items** tagged with a *Trade Cost Type* (Freight, Insurance, Customs Duty, Import VAT, Clearance, Port & Line, Trucking, Storage, Demurrage, Documentation, Inspection, Bank Charges)
- **6 supplier groups**: Shipping Line, Airline, Freight Forwarder, Customs Broker, Trucking Company, Insurance Company
- **15 checklist documents** (import, export and both)
- Incoterms 2020 are already shipped by ERPNext

## Automatic calculations

| Calculation | How |
|---|---|
| Exchange rate & value in company currency | From Currency Exchange on the shipment date (or typed) |
| Customs value (CIF) | Goods + freight + insurance; freight/insurance only when the buyer pays them under the Incoterm (EXW/FCA/FAS/FOB, CFR/CPT for insurance) |
| Estimated customs duty | Customs value split over PO items by value × each item's *Customs Duty %* |
| Estimated import VAT | (Customs value + duty) × VAT rate (14% default) |
| Duty / VAT cost lines | Empty *Customs Duty* / *Import VAT* cost lines get the estimate; Import VAT is never added to landed cost |
| Estimated landed cost & factor | Goods + capitalised costs (actual if invoiced, else estimate); factor = landed ÷ goods |
| Logistics cost % | Total costs ÷ goods value |
| W/M revenue tons | Higher of CBM and gross tonnes (sea LCL) |
| Container utilization | Cargo CBM and weight vs container capacity and payload, with a warning over 100% |
| Free time end date | Per container |
| Transit & delay days | ATA − ATD; delay = ATA − ETA (import) / ATD − ETD (export) |
| LC documents deadline | Shipment date + 21 days (UCP 600), capped at LC expiry; warning when shipping after the LC latest shipment date |

## Rules and calculations

- **ACID**: sea and air imports can't pass *Shipped* without an ACID No. (can be turned off in settings)
- **Packages**: CBM = L×W×H×qty / 1,000,000; air volumetric weight = L×W×H×qty / 6000 (divisor in settings); chargeable weight for air = max(gross, volumetric)
- **Demurrage**: import counts from ATA (or gate-out) to empty return; export from empty pickup to ATD. Free days come from the row, then the container type, then settings.
- **Letter of Credit**: utilized = invoice value of shipments linked to the LC (same currency); balance includes tolerance %. Status turns *Expired* daily after the expiry date.
- **Daily alerts** (notifications to the alert role): ETA near with no D/O, free time ending, export cut-offs, LC expiry / latest shipment date.

## Notes

- Set a **default expense account** on each cost item (Item → Item Defaults), e.g. a freight / customs clearing account. The Landed Cost Voucher credits the same account the Purchase Invoice was booked to.
- Tested on Frappe/ERPNext **v15** (Python 3.11) and **v16** (Python 3.14): install, full import cycle (PO → shipment → cost invoice → receipt → landed cost → close) and export cycle (SO → shipment → delivery note → BL release), alerts and reports.
- Customs duty and import VAT treatment should be confirmed with the client's accountant. Import VAT is normally booked as recoverable input tax, not added to landed cost.
- A Purchase Order can be linked to more than one shipment (partial shipments); the order shows the latest one.

## License

MIT
