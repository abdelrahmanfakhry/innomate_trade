# Innomate Trade

Import & export management for **manufacturers** on ERPNext: one shipment file per import or export, linked to Purchase / Sales Orders, with customs, ACI (NAFEZA), demurrage, letters of credit and automatic landed cost.

**Version 0.2.0 · Compatible with Frappe / ERPNext v15 and v16.**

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
| Reports | Shipments In Transit, Shipment Cost Analysis, Letter of Credit Register | |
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
