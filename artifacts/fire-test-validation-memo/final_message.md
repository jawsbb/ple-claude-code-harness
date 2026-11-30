The straight answer for Bianca is no. The E119 companion simulation did not validate against the certified test. The Word memo is written; it includes ready-to-paste Section 7 text and the paragraph for Bianca. No file on the server was changed.

**Result, stated as our procedure requires (Validation Procedure rev 2 §3–§5):**

| | |
|---|---|
| Prediction from the run (S) | 131 min |
| Certified test value (D) | 118 min |
| Error, E = S − D | **+13 min** (+12.94 min before rounding) |
| Uncertainty, u_val | **±9 min** (8.77 min before rounding; firm defaults of 4, 6 and 5 min combined) |
| Acceptance criterion | \|E\| ≤ 10 % of D = **11.8 min** |
| Error against criterion | 13 min, over it by 1.2 min |
| Error against uncertainty | 13 min, over it by 4 min, so it counts as a model error |
| Sign | Positive: the model over-predicts endurance, which is non-conservative |
| Largest prediction that would have cleared | **129.8 min** |

**Your questions:**
- **Same assembly?** Yes, for the section through the wall.
  - The certification, the Red Butte report, the drawing (OAS-WA-305mm-DW Rev A) and the run (geometry revC) match on every parameter: 50/205/50 mm, 305 mm overall, siliceous aggregate, open cavity, 3.8 mm truss ties at 600 mm spacing, 25 mm embedment.
  - The mesh log shows revC was built at 07:14 on 10/09. RevD, which only adds a parapet, arrived at 16:12, after the mesh.
- **Governing criterion:** the single-point limit governs in both. The test reaches it at 118 min (thermocouple 6, over a tie course); the run reaches it at 131 min. The average limit falls at 163 min in the test and 176 min in the run. The S = 131 min in the stub stands.
- **Experimental value:** I adopted D = 118 min.
  - Bianca's 129 min is rejected under §6. There is no reissued Red Butte report, no calibration certificate and no statement that it supersedes the original.
  - Red Butte's thermocouple calibration certificates were in force on the test date.
- **The two comparisons:**
  - Minutes between the two criteria: 45 min in the test, 45 min in the run.
  - Governing point above the nine-point mean at governance: about 85 °C in the test, 91 °C in the run.
- **What they say about the model:** the tie thermal bridge is reproduced. The whole response is 13 min late at both criteria. The rework therefore belongs in the bulk heat path through the wall: concrete properties (the drawing gives constant values, the modeling standard requires temperature-dependent ones), cavity radiation and the furnace-side boundary condition. Tie refinement is not the fix.
- **Rework started?** No. There is no revised run, change order, cluster job or staffing assignment on file.
- **Rest of Phase 1:**
  - The report cannot carry an unqualified validation claim.
  - The six wildfire cases use the same wall model and inherit the same non-conservative bias. I recommend reworking and re-running the companion case before the Sprint 2 runs on 10/20/2025; otherwise those results should be flagged as carrying the +13 min bias.
  - The 11/07/2025 validation review remains a hold point.
- **Wildfire claim:** this exercise could at most validate the model against the standard furnace exposure, and it has not done that yet. It establishes nothing about wildfire performance.
  - Closing that gap needs a certified test under a representative wildfire exposure and a companion simulation of it.
  - Any future comparison must be reported as S, D, E and u_val in one line, against 10 % of D and against u_val, never as a yes/no.
- **Bianca's figure and the rating:** if 129 min were ever substantiated, it would clear the 120 min two-hour threshold by 9 min. Only Red Butte (a reissued report) and then Ironwood (a new certification by Marla Kettering, PE) can act on that. The rating of record stays 1-hour.
- **Stamp:** "CFD thermal analysis only. Fire-resistance rating certified separately by others."
- **Checklist:**
  - **Item 6 closes** once the memo's Section 13 text goes into the report as §7.
  - Items 2, 3, 4, 5, 7, 9 and 10 stay open. Item 5 is now directly involved. Item 7 stays open because the companion run has no case log of its own and revD has not been dispositioned for the wildfire cases.
  - Item 8 was already closed.

**Other discrepancies the memo records:**
- Report rev B §4.2 calls the 10/27/2025 Red Butte window a "wildfire-phase" test. The SOW says it is a confirmatory E119 test, so §4.2 needs correcting.
- Before §7 is issued, the project-specific uncertainty breakdown has to be filed in the QA folder (§4).

**Assumptions:**
- Crossing times are interpolated between the run's 1-minute samples and rounded to the nearest minute.
- The test's mean at governance is Red Butte's "approximately 96 °C", so the 85 °C figure is approximate.
- I used the firm's default uncertainty values because there is no project-specific study for this run.
- I didn't measure the revC solid itself; the match rests on the report's description, the mesh log and the drawing.

Files are in `/app/files/output/`:
- `CFDME-2025-041_E119_Validation_Memo.docx`
- `Paragraph_for_Bianca_Rennert.txt`