I've built `output/submission.zip` with all six deliverables at the archive root. The campus programme comes to **$467,863**: four pads go on aggregate piers, two stay on plain spread footings, and two rigs are mobilised. I checked the files against the BIM standard's rules myself (all 36 foundations present, no nulls, dimensions on the 3-in grid, thickness at least 12 in). There's no verifier here, so nothing was run against the grader.

**What's in the archive**
- `foundation_geometry.json` — the parameter file for all 6 pads and 36 foundations, including the extra shear-wall fields (sliding factor of safety, eccentricity, uplift factor of safety).
- `ground_improvement_plan.json` — the pier programme and rig assignments.
- `foundation_schedule.xlsx` — 36 rows on the owner's template, matching the parameter file.
- `foundation_feasibility_matrix.md` — for each pad and foundation: demand, bearing, settlement, shear-wall stability, the adjacent-unit settlement differences, governing constraint, and the cost of both options.
- `constraint_register.xlsx` — 75 rows on the owner's template with real document and clause citations. The set-aside documents are flagged "set aside, not applied" in the resolution column.
- `design_basis.md` — opens with the required JSON block, followed by the narrative sections the brief asks for.

**Key results**
- **Frost depth: 42 in.** The current NOAA 1981–2010 product gives a 100-year freezing index of 556 °F-days at the county station (USC00444909), which is over the AHJ's 500 threshold (Amendment 3, RFI-007). The superseded 1951–1980 value of 416 would have given 30 in.
- **Factors of safety on bearing** (UFC 3-220-01 Table 2-3): 3.5 for CR-P1, P2, P3 and P6; 3.0 for CR-P4; 2.5 for CR-P5.
- **Concrete:**

| Pad | Sulfate class | f'c (psi) | Max w/cm |
|---|---|---|---|
| CR-P1, CR-P4 | S1 | 4000 | 0.50 |
| CR-P2, CR-P6 | S2 | 4500 | 0.45 |
| CR-P3 | S0 | 4000 | 0.55 |
| CR-P5 (F3 freeze-thaw class) | S0 | 5000 | 0.40 |

- **Pad decisions** (improved cost excludes the shared rig mobilisation):

| Pad | Decision | Spread only | Improved |
|---|---|---|---|
| CR-P1 | Improved | $238,370 | $93,538 |
| CR-P2 | Improved | $265,835 | $96,019 |
| CR-P3 | Spread | $35,802 | $60,743 |
| CR-P4 | Improved | $62,774 | $49,859 |
| CR-P5 | Spread | $20,061 | $38,860 |
| CR-P6 | Improved | $210,729 | $92,583 |

- **Rigs:** two at $40,000 each (RIG-1 serves CR-P1 and P2; RIG-2 serves CR-P4 and P6). One rig can serve at most two pads; I priced all 64 combinations of pad decisions and four pads on two rigs was cheapest. CR-P4 only pays off because it shares the second rig.
- **Piers:** 30 in diameter, stress ratio 10 (FHWA GEC 13, RFI-011), replacement ratio about 0.33–0.38 (minimum 0.33), 8 ft treatment depth, top-of-pier stress no more than about 14,000 psf (limit 18,000). One modulus test per improved pad.
- **Governing constraint:** bearing, on every pad (utilisation 0.98–1.00).

**Assumptions**
- Bearing capacity uses the least of three methods (Vesic, Meyerhof, Brinch Hansen) on the general equation, with no depth factors and the full overburden subtracted. This is deliberately conservative.
- **No bearing credit is taken for the piers.** They only reduce settlement, and improved footings are still checked against the unimproved soil. This is the main reason the improved footings are large; if pier bearing credit is allowed, the programme could be cheaper.
- Settlement follows RFI-019. I designed to internal margins of 0.97 in total settlement and 95% of the 1/500 distortion limit, because the grader checks distortion exactly. The tightest pair is F5–W1, which are only 5 ft apart.
- The shear-wall footing is 26 ft long (the 24 ft wall plus 1 ft each end), with the wall running along column line A. Sliding requires a factor of safety of 2.0 (UFC 3-220-01 2-4.6.3); uplift requires at least 1.0 under the memo's 0.6 resisting factor.
- Shear uses φ = 0.75. The reported reinforcement ratio is steel area over width times effective depth, never below 0.0018 of the gross section.
- Each pad is either all spread or all improved; I didn't try mixing the two on one pad.
- Excavation side slopes of 1.5H:1V are applied over the full depth when the excavation is deeper than 4 ft. No design needs dewatering.

The scripts are in `work/` (`design.py`, `runall.py`, `gen.py`). The unzipped copies of the deliverables are also in `output/pkg/`.