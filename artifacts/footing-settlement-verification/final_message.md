I've issued the Item 051 memo. My finding is that the item is **NOT VERIFIED** and must stay Open: the Block C settlement calculation (CB-GEO-007 Rev.0) never computed the long-term settlement of the clay. Using the project's own parameters, that settlement comes to about 5 in, against a 1.0 in allowable.

The memo is saved as `/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx` (6 pages). I couldn't save it in `/filesystem/exports` because that folder is read-only. It uses the template's five sections, is from Rahul Nimkar to Adrian Vance with a Cc line for Rachel Marlbeck, and has a filled signature block. I converted it to PDF and checked every page.

**Findings**
1. **The clay settlement was never calculated.** CB-GEO-007's consolidation sheet (Sheet 4) is blank and reads "Not computed". The pass result rests only on the short-term settlement check (0.9 in total, 0.2 in differential). The geotechnical report (KGI-2024-0417 Rev.2, §8.1 and §9.1) requires the clay settlement to be computed and checked against the tolerances.
2. **The predicted settlement is far over the limit.** The tolerance is 1.0 in total and 0.5 in differential over 30 ft (Spec 31 20 00 Rev.3, Article 3.6.A, which the Design Basis Memorandum §7.3 points to). With the report's parameters and the calculation's 900 psf stress increase:
   - Clay settlement is about 5.12 in (5.42 in by the report's own simplified formula).
   - Adding the 0.9 in short-term figure gives about 6.0 in total.
   - A stress increase of only about 140 psf would use up the whole 1.0 in.
3. **The 900 psf figure and the footing sizes don't hold up.**
   - My stress check gives about 1,100–1,200 psf directly under the governing footing and about 330 psf at the point between footings the calculation used. Neither reproduces 900 psf.
   - The calculation assumes 10.5 ft footings bearing at El. 740.5. The current drawing (Detail 3 on S-201 Rev.4) shows 7′-6″ footings at El. 746.0. Even those smaller footings give about 2.3–2.7 in, so the item fails either way.
4. **The monitoring shows settlement still speeding up.**
   - The worst point (MP-7) reads 0.61 in on 06/26/2026.
   - The rate has gone from 0.03 in to 0.07 in per two weeks, about 2.3 times faster.
   - The largest difference between neighbouring footings is already 0.30 in, more than the 0.20 in the calculation predicts.
   - At the current rate MP-7 reaches 1.0 in around 09/12/2026, and most of the clay settlement is still years away (about 4.5 years to 90%).
5. **The spec's stop-loading rule now applies.** Article 3.6.B says the engineer of record must be told in writing and no more load may go on the foundations until they issue a written decision. Nothing on the record shows that notice or decision. The memo is written to serve as the notice.

**What must be produced before the item can close**
- **Gregory Nash, PE (engineer of record):** a sealed CB-GEO-007 Rev.1 that computes the clay settlement under each governing footing using the as-built footing sizes, checks it against Article 3.6, and gives a corrective design if it exceeds. He must also issue the written decision Article 3.6.B requires.
- **Kelbrook Geotechnical (Alden Roscombe, PE):** written confirmation that Rev.1 applies the report's parameters correctly.
- **Rowan Bay (Kendrow, Whitfield, surveyor Halloran):** as-built Block C footing records, weekly settlement readings, immediate reports when a trigger is reached, and no further load on Block C in the meantime.
- **Adrian Vance:** forward the memo to the engineer of record as the notice and record Item 051 as NOT VERIFIED in the 07/20/2026 status to the Owner.

**Effect on the 07/22/2026 Level-3 pour:** the register's schedule ties the Block A/B pour to Items 052, 053 and 057, not 051. So Item 051 doesn't on its own stop that pour. However, no part of the pour that adds load to Block C can go ahead until the engineer of record's decision is issued. Releasing the hold-point stays Adrian's call.

**Assumptions:**
- The memo is dated 07/20/2026, the register due date, and uses only the record as it stood then.
- I took the calculation's 900 psf and 0.9 in figures as stated for comparison. My own checks show the conclusion holds with any reasonable alternative.
- The grid spacing (24 ft × 26 ft) for the differential checks comes from CB-GEO-007.
- The projections assume the latest rate continues, which understates things if it keeps rising.

The memo also notes a few smaller discrepancies (clay test values and the footing level relative to the water table), none of which changes the result.