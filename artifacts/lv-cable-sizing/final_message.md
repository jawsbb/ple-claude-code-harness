I've built all five deliverables and packed them in `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`. A separate checking script I wrote recomputed every circuit's ampacity, voltage drop, cumulative drop and the size-count limit from the CSV, and found no violations. The ledger total matches material plus labour, and the json block in the design basis parses. With no grader available, those checks are the only verification.

**What's in the zip**
- `wire_schedule.csv` – the 32 circuits, with the exact 27 columns asked for.
- `E-621_wire_schedule.dxf` – title block with P-4210 / E-621, one text line per circuit in the CSV column order, and the abbreviation list and notes.
- `calc_book.xlsx` – the `front_sheet`, `duct_assignment` and `cost_ledger` sheets.
- `design_basis.md` – opens with the json block, then the narrative.
- `constraint_register.xlsx` – 93 rows, one requirement each.

**Key results**
- **Codes of record:** NFPA 70 2023 and IBC 2024, both adopted by UFC 1-200-01 (Change 4). Where documents disagree, the most restrictive requirement governs (EDS-26 Rev 4 §1.1 and G-001). EDS-26 Rev 2, E-601 Rev A and the Meridian datasheet were not used.
- **Environment:**
  - Outdoor 42 °C and roof 46 °C, from the highest daily normal maximum in the NOAA station record.
  - Earth 27.45 °C, the annual mean of the daily averages plus 3 K.
  - Soil resistivity 0.60 K·m/W for the thermal backfill around both duct banks; the native-soil value of 0.95 is listed as rejected.
- **Voltage drop:**
  - Counted from the T-1 secondary lugs (the point of government ownership), and it does not restart at either low-voltage transformer.
  - Feeder chains spend between 1.04 % (the service alone) and 2.81 % (up to panel LP-1), against a 3 % limit.
  - The worst total at a load is 4.93 % (B-17), against 5 %.
  - The fire pump is at 1.34 % running and 2.71 % at locked rotor, against 5 % and 15 %.
  - All 18 branch circuits B-01 to B-18 inherit the drop spent upstream of their panel; nine are upsized for voltage drop.
- **Service entrance:** SE-1 is sized for the 2000 A main bus, not the 1600 A breaker. It is 6 sets of 500 kcmil copper with a 4/0 copper ground in each duct, rated 377.8 A per set (2267 A total).
- **Duct banks:**
  - DB-1 has 10 of 12 ducts available, since D11 and D12 are reserved. SE-1 is in D2, D3, D4, D5, D8 and D10, and F-10 is in D1 and D9; D6 and D7 stay empty.
  - Heating from neighbouring ducts raises conductor temperature by up to 25.66 K in DB-1, which drives F-10 to 2 sets of 350 kcmil copper.
  - F-05 is in DB-2 ducts E1, E2 and E3 (E4 is reserved for communications), with a 1.54 K rise; its size is set by voltage drop.
- **Standardisation:** the cheapest unrestricted design used seven sizes above #1. I searched all 462 five-size combinations; the cheapest compliant set is 4/0, 300, 350, 500 and 600 kcmil.
- **Roof tray:** 18 current-carrying conductors; cable diameters sum to 12.21 in against a 16.2 in limit.
- **Cost:** installed total $154,304.31, made up of $100,687.58 material and $53,616.73 labour. By part: conductor $96,759.15, terminations $9,451.56 and conduit $48,093.60. Total conductor length is 41,032 ft, so the 6 % campus quantity break applies.

**Assumptions I made**
- Feeder design current is the larger of 125 % of the connected load and the breaker rating. I did not add the 15 % spare capacity on top for feeders. For the service, 2000 A is above both 1.15 × and 1.25 × the 1732 A load, so it is covered either way.
- The service voltage drop is calculated at the 1600 A breaker rating; EDS-26 §2.3 accepts either reading.
- Voltage drop is taken at the end of each line, which is conservative for lighting and hard-wired circuits that could use point-to-point.
- Neutrals are not scheduled: only phase conductors and grounds are priced.
- Terminations are priced per set per end at the phase-conductor size.
- Ground (EGC) cables are counted in the tray fill.
- Where a phase conductor is larger than ampacity alone requires, the ground is scaled from the smallest size that would carry the current without the five-size limit. This gives a ground equal to or larger than the stricter reading of EDS-26 §5.7.
- In the CSV, `design_current_a` is the circuit total, while `corrected_ampacity_a` is per parallel set.