I've written the note, and it settles the question against us: Item 4 can't close on the record as it stands. It can close without any new runs if five fixes are made and Marguerite records three decisions. I reopened the file after saving and it reads cleanly.

**Resolution index.** For the fine grid the report rests on, D*/dx is about **30, not the 7.5 that was reported**. Our 5–10 band is not met; the index is about three times the upper limit.
- **Plume length scale (D\*):** 3.74 m with the ambient values on file. The file says 3.76 m, which is an arithmetic slip of about 0.5%.
- **Heat release rate:** 30.1 MW, as filed.
- **Cell size:** the 7.5 was worked on the 0.5 m background cells. The fire zone has two extra refinement levels, so its cells are 0.125 m. The smallest cell volume in the fine-grid mesh check confirms this.
- **Plume over-resolved, not under-resolved:** our standard says values above 10 waste compute rather than lose fidelity. But the band is a "shall", and 7.5 is simply wrong.

**What acceptance rests on.** Our verification standard (rev 3 §5) accepts either test on its own. As the record stands, only the resolved-energy test is met: 84% against the 80% minimum, from a single probe. Three things need Marguerite's written decision:
1. Whether the resolved-energy test alone is enough. §5 expects both tests for life-safety work, and this is a stamped result the client intends to cite publicly. If she requires both, the item can't close without a remesh and rerun.
2. Whether to accept the above-band index as over-resolution under the standard's escalation clause. I recommend yes.
3. Whether D\* uses the site's air or the reference air in the scoping memo she approved. I recommend the site.

**Was the 84% taken inside the region the index describes?** No. The probe sits on the plume axis about 2.8 m above the source, in the 0.125 m fire-zone cells. The reported 7.5 describes the 0.5 m background cells, so the file's "pass on both" pairs figures from different cells. Also, the fine-grid output gives only "t = 40 s" and never states the averaging window the standard requires.

**Do the ambient values represent the site?** No. D\* used 20 °C sea-level air. The site is at about 750 m (from the wind-load memo), with 35–42 °C and 10–25% humidity. Temperature cancels out of D\*, so only the lower air pressure matters: D\* rises about 3.7% to **3.88 m** and the index to about 31. Humidity changes it by less than 0.2%. This doesn't change the verdict.

**What would settle it (no new runs):**
1. Rewrite report §6 so all the resolution values sit in the body: heat release, D\*, the 0.125 m cell size, the index of about 31 marked above band, and 84% with probe location and averaging window.
2. Move the three-grid table to an appendix labelled as a sensitivity study.
3. Confirm from the existing fine-grid output that the 84% is an average over at least 10 puffing cycles. If it's a single snapshot at t = 40 s, neither test is met and the item stays open until a new run is authorised.
4. Have Marguerite record her three decisions on the checklist.
5. Correct the 3.76 m and 7.5 figures wherever they appear: scoping memo, study file, mesh log and report Appendix C.

Item 10 sign-off stays held regardless, because Items 2, 3, 5, 6, 7 and 9 are still open.

The production mesh log (the mesh for the six cases not yet run) contradicts itself on which cells are the "plume core". Either way, its index would be about 15–30, also above band, so the same correction applies before those cases are reported.

I assumed standard-atmosphere pressure at 750 m, and that the result the report rests on is the study's fine grid, since the production runs haven't been done. The note is not dated, because the file server's dates are from 2025 and the session date is 2026-11-30.

Files are in /filesystem:
- CFDME-2025-041_resolution_note_revA.docx