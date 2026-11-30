I've delivered `output/submission.zip` with the workbook `conveyance_study.xlsx` and the report `conveyance_study_report.md` at the zip root. All seven items have a recommendation, a priced row for every conveyance type, a design and a pulling calculation. Nothing could be checked against a verifier. I built and opened the workbook and confirmed the live formulas are there, but they have not been recalculated in a spreadsheet application, and the design rests on several judgement calls listed below.

| Item | Recommended | Cable | Route (ft) | Total project cost | $/LF |
|---|---|---|---|---|---|
| C01 SS-1 F1 → MSG-A | Concrete-encased ductbank (CEDB) | 2 sets × 500 kcmil | 1,030 | $348,792 | 338.63 |
| C02 SS-1 F2 → MSG-B | CEDB | 2 sets × 500 kcmil | 1,250 | $435,039 | 348.03 |
| C03 SS-1 F3 → CUP-1 | CEDB, reinforced under parking lot P-1 | 1 set × 500 kcmil | 490 | $120,097 | 245.10 |
| C04 CUP-1 → lift station | Overhead line (OH) with underground runs | 1 set × 250 kcmil + 1/0 ACSR | 1,602 | $243,102 | 151.75 |
| C05 MSG-A → USS-A1 (inside MB-1) | Rigid metal conduit (RMC) | 2 sets × 250 kcmil | 400 | $208,709 | 521.77 |
| C06 SS-1 F4 → gate house | OH with underground runs | 1 set × 250 kcmil + 1/0 ACSR | 1,967 | $136,175 | 69.23 |
| C07 CUP-1 → W-3 | CEDB, jack-and-bore under the rail spur and the road | 1 set × 250 kcmil | 677 | $197,827 | 292.21 |

**What decides admissibility**
- **Unencased conduit and direct-buried cable** are excluded for all site items by installation standard Rev 3, 4.2.
- **Directional bore as the whole run** is excluded by 4.3, which allows bores only at crossings.
- **Overhead** is permitted only for C04 and C06 (4.1). Those are the only two where a route leaving the congested industrial area makes the overhead span the longest method.
- **C05:** ladder tray is excluded by UFC 3-520-01 Table 3-1. Enclosed tray has no route with the 18 in of ceiling space it needs (A-501 schedule). EMT cannot hold a cable that meets the short-circuit rating without a jam or overfill problem.
- **Cable size:** the 16.5 kA fault for 0.5 s sets a 250 kcmil minimum. Above that, size comes from the manufacturer's tables using the nearest boring's soil resistivity, 25 °C earth and the required load factor.

**Estimate basis**
- **Wages:** CA20260022 Mod 5, which applies under 29 CFR 1.6 because it was published more than 10 days before bid opening.
- **Markups:**
  - Profit is 7.9494 %.
  - The effective bond rate is 1.2395 %. It includes a 3 % premium surcharge for the 3 months beyond 12.
  - The escalation factor is 1.019388.
  - No area cost factor is applied.
- **Equipment:** Region VII rates, with fuel and filters/oil/grease scaled to the invoice prices of $4.38 diesel and $5.12 gasoline.
- **Materials:** the conductor price index factor is 494.096 / 482.612.

**Design choices you should know about**
- **Cover:** 18 in, or 24 in under pavement (UFC 3-550-01 3-11.2.2 and UFGS 33 71 02 3.7.9). I went deeper only where I had to clear existing utilities: 60 in under the telecom ductbank (C02) and 54 in under the gas line (C03).
- **Spare ducts:** at least one-third of each ductbank. No ductbanks are shared between items.
- **Manhole spacing:** up to 600 ft apart and within 200 ft of pad transformers. These are the longer distances allowed when a pulling calculation is submitted.
- **Manhole excavations:** 8 ft deep, sloped 1:1. MH-07-1 is near boring B-7, where groundwater is at 4 ft, so it is sloped 1.5:1 and dewatered.
- **Riser-pole runs:** in the overhead designs, a single underground pull of up to 250 ft runs to the riser pole with no manhole. A reviewer could read UFC 3-550-01 3-11.6 as requiring one within 200 ft of each riser pole. If so, C06 needs another manhole, about $30k.
- **Pulls:** every pull is within the approved submittal limits (600 lb/ft sidewall pressure and the tension limit). I added a manhole on C03 because its single pull exceeded the sidewall limit, which added about $32k.

**Findings reported in the workbook**
- Attachment J-3 is Mod 2, but Mod 5 governs.
- C-101 shows the 12 in water main at 72 in; the utility survey shows 56 in.
- Tree positions on C-101 differ from the arborist survey, and tree T-208 is missing from the drawing.
- Some terminal labels on C-101 are offset from their actual points.
- The quote's price index was rebased to the latest published month.
- The escalation table file is labelled 2025, while the standard cites the 2026 edition.

**Known gaps**
- **Manhole spacing rule:** the 200 ft riser-pole reading above.
- **Prices of the alternatives not recommended:** these are only rough. They reuse the recommended route, or a generic pole line for the inadmissible overhead options.
- **Not checked:**
  - conductor sag and tension against UFC 3-550-01 3-10;
  - the one-line drawing E-001 against the protective settings schedule;
  - pole setting depths.

Files are in `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/`:
- `submission.zip`
- `conveyance_study.xlsx`
- `conveyance_study_report.md`