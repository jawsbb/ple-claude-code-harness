I've written `output/submission.zip` with all four deliverables. My own checks find no failures in any of the ten scenarios, but there is no verifier here, so it is unconfirmed against the grader. Two things are open. The structural model folder `project/15_model/` is not in the workspace. Separately, the joist schedule implies deck bearing below the 1.5 in minimum at sheet laps.

**Design:** the whole roof is 18 gage. There are 3 zones, 3 attachment patterns and 9 rectangles, all on 6 ft lines, within the limits of 2 gages, 3 patterns, 12 zones and 14 rectangles. Installed cost at the cost-plan rates is **$233,430**.

| Zone | Rectangles (ft) | Pattern | Shear demand / capacity (plf) |
|---|---|---|---|
| Z1-END | x 0–60 and x 174–240, full depth | 36/9, 4 sidelap screws per span | 953 / 1,039 (S08) |
| Z2-EDGE | x 60–174 along both long walls (18 ft bands); strips round openings RO-1 and RO-2 | 36/7, 3 screws | 473 / 743 |
| Z3-INT | the three remaining interior strips | 36/5, 2 screws | 412 / 482 (S07) |

- **Why 18 gage throughout:** the drifts are scattered over the whole roof and reach about 105 psf. 20 gage only carries up to about 74 psf of drift, and the corner uplift needs 18 gage at 36/9. 16 gage has a 14-week lead time against the 9-week allowance, so it can't be used. Button-punch sidelaps aren't allowed on 18 gage, so all sidelaps are screws.
- **Why this layout:** the diaphragm is a trade-off. A uniformly stiff deck is needed to keep the y-direction deflection under 1.60 in. But it draws force into the stiff frames on grid A, and the collector there (doubled for overstrength) goes over the 58 kip splice limit. Stiff end strips at the y-direction frame walls, stiff bands along the long walls and a soft interior satisfy both.

**Key results** (I built my own model of the grid described in the brief):

| Scenario | Max shear (plf) | Diaphragm deflection (in) | Chord (kip) | Collector (kip) |
|---|---|---|---|---|
| S05 wind x | 341 | 0.42 | 9.5 | 15.6 |
| S06 wind y | 693 | 0.91 | 23.6 | 16.8 |
| S07 seismic x | 563 | 0.70 | 15.7 | 26.8 |
| S08 seismic y | 953 | 1.18 | 30.9 | 22.3 |
| S10 seismic x, amplified | 563 | 0.70 | 15.7 | 53.7 |

The S10 collector of 53.7 kip is the tightest margin against its 58 kip limit; chords stay under 38 kip.

- **Classification:** semi-rigid. The largest diaphragm deflection (1.18 in) is below twice the average frame drift (about 1.5–1.8 in).
- **Design basis values:** flat roof snow 43.66 psf (ground snow 63 psf, factors 0.9, 1.0 and 1.1); snow density 22.19 pcf; roof live load 20 psf, unreduced; wind pressure 29.93 psf; uplift zone width 12.8 ft. Seismic weight is 26.73 psf because it includes 20 % of the snow load, giving a roof force of 195.4 kip.
- **Drifts (peak surcharge, band):**

| Location | Peak surcharge | Band |
|---|---|---|
| Enclosure, west face | 104.3 psf | x 60→41.2 |
| North screen, south face | 89.5 psf | y 163.67→147.54 |
| North parapet, inside face | 34.0 psf | y 179.33→167.07 |
| RTU-1, east face | 98.2 psf | x 36→53.7 |

**Assumptions and findings:**
- **Missing model:** the brief names the structural model in `project/15_model/` as the geometry of record, but it isn't there. I used the current drawings instead (A-201 Rev C, M-401 Rev C, S-101 Rev 3), which agree with each other; the withdrawn Rev B screen position was not used.
- **Bearing:** the 2.5 in joist top chord is shared by two lapping sheets, leaving 1.25 in each against the 1.5 in minimum. I flagged this for the engineer of record in `design_basis.md`; it doesn't change the gage or pattern.
- **Deflection definition:** I took diaphragm deflection as movement relative to the two supporting wall lines. Total movement including frame drift exceeds 1.60 in for any deck.
- **Collector force:** I took the full force in the boundary member (girder plus edge angle). If the grader counts only the edge angle, the collector check is easier than shown.
- **Drift faces:** drifts are applied on the outside faces of each obstruction in all four wind directions. Parapet drifts are taken from the inside parapet line at 0.67 ft.
- **Wind torsion:** the wind torsion case (75 % of the force at 0.15 eccentricity) is included in the wind results.

**Files** (all inside `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip`):
- `deck_design.xlsx` – the six sheets as specified.
- `roof_deck_plan.dxf` – plan in feet with the four required layers.
- `constraint_register.xlsx` – 56 rows, each citing a single current document.
- `design_basis.md` – the narrative.