The submission is complete and I re-read it after writing. One result to flag first: under my model, ANNEX comes out with **negative net savings (−$90,951)** against the EC-01 basic design. Its plant is the only configuration I found that meets all of its limits together: the amended water allocation, the motor control centre (MCC) spare, cell flow and redundancy. The basic design doesn't have to meet those limits.

There was no grader to check against, so every result comes from my own Python re-implementation of the EnergyPlus models. I did not run the shipped EnergyPlus source.

`output/submission.zip` contains, for each plant, `CT_SCHEDULE_P.dxf` and `CT_CALC_P.xlsx`, plus `constraint_register.csv` (77 rows) and `design_basis.md`. The DXFs carry one schedule row per field, one support-frame outline per cell in M-401 Rev C coordinates, and a Rev 0 title block. Each workbook has the five sheets; the off-design table has 180 bins summing to 8,760 h.

## Design conditions (2022–2024 Phoenix airport record, FM-15/FM-16 only)
- **Design wet bulb:** 80.0 °F, from the 1 % wet bulb of 75 °F plus 5 °F (UFC 3-410-01 2-4.2.4).
- **Redundancy wet bulb:** 81.0 °F, from the 0.4 % evaporation wet bulb of 76 °F plus 5 °F (PBS-P100 5.1.3).
- **Freeze protection:** the 99.6 % dry bulb is 41 °F, above 32 °F, so no basin heater or heat-traced makeup.

## Selected plants (all SS-304 casing, DE-2 eliminator at 0.002 %, premium-efficiency 6-pole TEFC motors)

| Plant | Cells × model | Total flow | Design supply (scheduled / achieved) | Reset floor / offset | Cycles | Peak demand / MCC spare | Annual makeup / allocation | Net savings |
|---|---|---|---|---|---|---|---|---|
| CUP | 4 × CTX-0600-S | 1,800 gpm | 85.9 / 85.36 °F | 67 / 11 °F | 4.36 | 513.0 / 528 kW | 8,273 / 10,300 kgal | $260,372 |
| ANNEX | 4 × CTX-0900-S | 2,700 gpm | 84.7 / 84.15 °F | 76 / 10 °F | 4.93 | 582.3 / 590 kW | 12,469 / 12,600 kgal | **−$90,951** |
| LAB | 3 × CTX-0900-H | 2,050 gpm | 86.6 / 86.03 °F | 58 / 9 °F | 4.10 | 636.1 / 641.1 kW | 14,230 / 17,400 kgal | $321,383 |

Each cycles value is just under the allowable limit, which is set by the scaling index (at least 5.60 at the design return water temperature) rather than silica (limit 9.38).

**Governing constraints:**
- CUP: structural capacity, margin 0.0250
- ANNEX: water allocation, margin 0.0104
- LAB: electrical capacity, margin 0.0079

## Conflicts and other resolutions
1. Tower sizing condition: adopted UFC 3-410-01 2-4.2.4; set aside PBS-P100 5.3.1.
2. Water treatment criteria: adopted UFM 3-230-13 (2026); set aside UFC 3-230-13 (2023).
3. Roof plan: adopted M-401 Revision C; set aside Revision B.

I also applied three other corrections from the record:
- The ANNEX allocation is 12,600 kgal, as amended by PW-LTR-019.
- The LAB MCC spare is reduced to 641.13 kW by the three new exhaust fans in RFI-034.
- The water analysis used is the 2022-07-26 one, the most recent complete analysis.

## Assumptions and approximations
- **Evaporation method:** I declared LOSS-FACTOR (1 % of circulating flow per 10 °F of range) for the water balance and the allocation checks. EC-01 ¶6 requires water costs to be priced with the SATURATED-EXIT method, so the cost analysis uses that for both my design and the basic design. That method gives about 40 % more evaporation at this site.
- **Economics:** 3 % real discount rate and a 26-year study period (1 year construction plus 25 years service, the longest-lived option). The electricity factor is UPV(26) − UPV(1) for Mountain-region commercial electricity, 15.335. The water escalation is the authority's 3.5 % restated against 1.5 % inflation.
- **Margins are thin:** LAB electrical and ANNEX water margins are about 1 %. If my model drifts from the grader's recomputation by more than that, those plants could fail those checks.
- **Other choices:**
  - I scheduled each design supply temperature about 0.5 °F above what the cells achieve.
  - Fan input includes a 0.97 drive efficiency.
  - Roof area is measured as the union of the frames plus their clearances.
  - The scaling-index equilibrium pH uses 1.465·log10(alkalinity) + 4.54.