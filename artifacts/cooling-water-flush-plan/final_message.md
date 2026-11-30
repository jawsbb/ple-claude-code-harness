I've built the turnover package and written it to `output/submission.zip`. It holds all seven files, and the same files are alongside it in `output/`. The programme costs **$57,148**. All the checks I could run pass: daily water, sewer cap, power, crew hours per shift, skid use, and the CX-01 milestones. No grader was available, so nothing has been scored. A cheaper re-sequencing I tried broke the daily water limit, so I kept the version that satisfies every check.

**Plan in brief**
- **Circuits (from the P&IDs, using M-PID-103 Rev C):** C1 is lines 1041–1044, C2 is 2011–2013, C3 is 2021–2023, C4 is 4021–4024, C5 is 4031–4034, C6 is 4041–4043, C7 is 5011–5013 and C8 is 6011–6013.
- **Skids:** FS-1200-A runs C1, C2 and C3 (from hour 48, when it is delivered). FS-600-A runs C4 to C8. One FS-600 can't carry C2 or C3, and two in parallel can't carry C1 (108 ft available against 125 ft needed). FS-600-B is never held, so it costs nothing.
- **Flush velocity:** 4.0 ft/s on C2–C6, which serve plate heat exchangers or cold plates. 3.28 ft/s on C1, C7 and C8, which is the UFC 3-230-13 §5-3.7 velocity for keeping debris in suspension. The tightest head margin is C5, at 130.5 ft needed against 134.5 ft available.
- **Hydrostatic tests:** C3, C5, C6 and C7 get a 127.5 psig, 120-minute test. CX-02 lists them as passed, but their pressure charts are not on file, so under 01 91 13 cl.1.3 the results don't count. C1, C2, C4 and C8 have charts on file and are not retested.
- **Treatment programme: polysilicate-azole on every circuit.**
  - Nitrite programmes are ruled out because chloride plus sulfate is 860 ppm, above the 800 ppm limit.
  - It suits the aluminium cold plates on C6, and it avoids molybdate, which the sewer local limit of 0.5 mg/L would force off site by tanker.
  - Passivation is 40–50 ppm SiO₂, with tolyltriazole on the copper circuits (C4–C7) at pH 7.5–7.9.
  - The film-formation hold is 14 days (336 h), from UFC Tables 5-14 and 5-15.
  - Turnover keeps the passivation charge and tops up to 85 ppm SiO₂.
- **Cleaning:** CL-210 on C6 and C8, because aluminium and galvanized steel must stay at or below pH 8.5. CL-100 everywhere else. Each charge carries 5 ppm dispersant and circulates for 24 h.
- **Rinse:** the target is conductivity at or below 676.5 µS/cm (makeup water 615 + 10%) and pH 7.5–7.9. That takes 6 displacements on C1, C2, C3 and C8, and 8 on C4–C7.
- **Cascade:** each circuit passes its last rinse to the next in the chain C1→C5→C3→C4→C8→C2→C6→C7, saving 38,266 gal of water and effluent.
- **Discharge:** sewered effluent is 496,284 gal against the 500,000 gal cap. The 26,466 gal of spent cleaner from the copper circuits (C4–C7) and the galvanized circuit (C8) goes by tanker because it exceeds the copper and zinc limits.
- **Governing constraint:** the sewer discharge cap binds every circuit, with a margin of 0.0074. The next tightest are the rinse endpoint (0.0107 in conductivity on C4, C5 and C7) and daily water (0.0104 on day 5).
- **Milestones:** cleaning finishes by hour 126 (deadline 528), the last hold ends by hour 581 (deadline 1056), and turnover is on days 25–27 (deadline hour 1128).
- **Cost breakdown:**

| Item | Cost |
|---|---|
| Skid rental | $11,840 |
| Crews | $23,780 |
| Water | $5,584 |
| Effluent | $9,111 |
| Chemicals | $6,833 |
| **Total** | **$57,148** |

**Conflicts between documents**
- **Sewer cap:** SW-03 Rev B (500,000 gal) replaces the 540,000 gal in Rev A and RFI-031. I used Rev B, with the Rev A pollutant limits that Rev B keeps.
- **Hold time:** UFC Table 5-11 gives a 10–12 day hold for passivation. The spec says the passivation tables govern, so I used Tables 5-14/5-15 (14 days).
- **Rejected documents:** the cancelled 2005 UFC, M-PID-103 Rev A and 40 CFR 122 are recorded in the MOP and not cited in the constraint register.

**Assumptions you may want to check**
- **Softened water:** makeup hardness is 288 ppm, above UFC's 250 ppm trigger, so turnover top-up water is drawn through the site softener. Its capacity is about 5,225 gal/day, which is why turnover is spread over three days.
- **Rinse effluent:** rinse water goes to the sewer, assuming dilution brings copper and zinc within limits. If any rinse had to be hauled instead, the cost would rise.
- **Protection:** bypass spools stay fitted through rinse and passivation and come out at turnover.
- **Unpriced scope:** the hydro test pump, the holding tank for cascades between locations, and fine filtration for the cold plates are covered in the MOP but carry no price, as the spec requires.
- **Cost:** the programme is valid but probably not the cheapest possible. Crew shifts are the largest cost.

Files are in `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/`:
- submission.zip
- flush_plan.csv
- chemistry_plan.csv
- acceptance_matrix.csv
- schedule.csv
- resources.json
- constraint_register.csv (79 rows)
- MOP.md