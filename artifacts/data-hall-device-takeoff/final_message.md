I've written `output/submission.zip` with all five files. The basket total is **$17,996.66**. The biggest risk is how I read Addendum 02 (below); if that reading is wrong, the R1, R2 and R5 counts and the total change.

Internal checks pass: location counts add up to the takeoff, the bill's per-pair rows match the location matrix, and every extended price is quantity × unit price. There is no verifier in the workspace, so nothing has been checked against an answer key.

**Takeoff:**

| Mark | Qty | | Mark | Qty | | Mark | Qty |
|---|---|---|---|---|---|---|---|
| R1 | 55 | | R7 | 6 | | F3 | 3 |
| R2 | 8 | | R8 | 0 | | F4 | 6 |
| R3 | 8 | | J1 | 38 | | F5 | 30 |
| R4 | 6 | | P1 | 7 | | F6 | 0 |
| R5 | 16 | | F1 | 12 | | D1 | 27 |
| R6 | 4 | | F2 | 4 | | | |

**How the counts were built:**
- **Plans:** I counted each device once, from the sheet that draws it in black. Grey copies across the match lines are reference only.
- **Enlarged areas:** the electrical/entry strip and the PDU gallery are drawn empty on the parent plans, so their devices come only from E-231, E-232 and E-233.
- **Keyed notes:** these add devices that aren't drawn:
  - F1: 8, one per column bay on the north and south walls, plus 4, one per exit door (D-01, D-02, D-04, D-05).
  - R5: 16, one per CRAH unit (4 perimeter + 12 in-row, from A-601).
  - R7: 6, one per PDU.
- **Unresolved symbols:** a square containing a diamond, which is not in the legend, appears on E-232 (view 9, bay A4) and E-233 (view 13, bay C4). I carried no quantity for either; both are listed in `basis.md` as needing a question to the engineer.

**Addendum 02 (the main judgement call):** it postdates every sheet's revision, so it governs. On E-201 I deleted the four clouded weather-resistant duplex receptacles (R5) in the west strip. That strip is otherwise drawn empty, so they look like the clouded addition. I added 2 R2 at the two southernmost positions; both fall in the damp entry vestibule. The cloud also covers an ordinary column of R1 receptacles. I kept those because they repeat the R1 layout found in every aisle. If the addendum actually means those R1s, R1, R2 and R5 all change.

**Conditions:**
- **Rule order:** the E-002 schedule's condition first (R4 isolated ground, R6 emergency, R7 and F5 access floor, F4 and D1 ceiling). Then damp areas on A-102. Then the construction of the nearest wall centreline: P1 stud, P2 masonry, P3 two-hour. Keynote devices take the wall the note names, or stud where it names none.
- **D-03 line:** I didn't treat the short line at D-03 on A-102 as a wall; it is the 1800 mm door leaf.
- **Borderline device:** the E-201 pull box sits about 5 mm inside the south-west CRAH damp apron, so it is carried as damp.
- **R1 split:** damp 3, masonry 21, stud 19, two-hour 12. All other splits are in `basis.md`.

**Bill:**
- **Assemblies:** each type/condition pair has one assembly, with the spec clause that allows it.
- **Damp receptacles and R5:** these use the GFCI wet-location receptacle. The extra-duty while-in-use hood they also need has no catalogue line, so it is stated in the basis and not priced.
- **Duct detectors:** carried as installation only, since Division 23 supplies them.
- **Unit prices:** each item is priced at the band its own required quantity falls in.
- **Purchase quantities:** required quantity plus 5% spare, rounded up to whole cartons (for example, 142 boxes required, 150 bought).

**Other assumptions:**
- Each quadraplex (R2) is carried as one receptacle item.
- The 4-inch square boxes use one catalogue box (BOX-4SQ-21) throughout.
- Duct-detector installation also gets a purchase row with spare, because the manual asks for one purchase row per catalogue item.

Files are in `output/submission.zip`:
- `takeoff.csv`
- `locations.csv`
- `bom.csv`
- `register.csv` (one row for each of the 23 clauses)
- `basis.md`