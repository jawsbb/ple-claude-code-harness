I've written the package to `output/submission.zip`. It holds the five files with no enclosing folder, built from the templates. Installed cost is **USD 329,186 against the USD 395,000 cap**. I checked my results only against my own analysis, since no verifier was available, and parts of it are approximate (see the end).

**Seismic basis (LRFD throughout)**
- **Category and site:** Risk Category III, Ie = 1.25 (SDC-02 §2 and the Owner's Basis of Design §1.4, because of the 911 tenant). Site Class D (GEO-2026-071 §4).
- **Ground motion:** from the USGS file for ASCE 7-22, RC III, Site Class D: S_DS = 0.44, S_D1 = 0.24, which puts the building in Seismic Design Category D.
- **System:** intermediate precast shear walls (UFC 3-301-01 Table 3-1, row A.6, which mirrors ASCE 7-22 Table 12.2-1). R = 4, Cd = 4, and Ω0 = 2.5 − 0.5 = 2.0 because the diaphragm is flexible (footnote b). This system is permitted up to 40 ft in SDC D; the roof is at 28 ft. Ordinary precast walls are not permitted in SDC D. Special precast walls would cost about USD 184k more in detailing premium alone, plus the qualified JC3 connectors.
- **Base shear:** Ta = 0.243 s, Cs = 0.1375, W = 2,171 k, V = 298.5 k. The wall weight delivered to the roof includes the parapet lever: 31²/(2·28) = 17.16 ft of wall height.
- **Diaphragm forces:** E-W loading gives F_px = 192.5 k, or w_px = 1,069 plf over the 180 ft span. N-S loading gives F_px = 220.0 k, or 917 plf over the 240 ft span.

**Analysis**
- I followed the DAP-2 protocol and built my own membrane model of the roof. Design forces are the largest of the flexible, rigid and semi-rigid results for all 12 cases, including the 100/30 cases, the future roof-unit mass and the two erection cases.
- The erection cases use half the seismic load with the deck east of X = 180 ft unfastened (ERC-07).
- The torsion amplification factor came out at 1.0 in every case.
- Calculated deflection is 1.70 in (E-W) and 3.21 in (N-S), within the 4.0 in limit.

**Design**
- **Deck patterns by zone:** Z1 P5; Z4, Z5, Z8, Z9 and Z12 P4; Z2, Z3, Z10 and Z11 P3; Z6 and Z7 P2. The highest zone shear is 982 plf in Z1 against a capacity of 1,101 plf.
- **Chords and collectors:** all 20 candidate lines get C1 (L4x4x3/8). SDC-02 §5 requires every one of them, and the drag struts carry the Ω0 = 2.0 amplification.
- **Panels:** no joint connectors (JC0, isolated panel piers). Every panel gets a BA2 base tie-down; the worst one is at 57.3 k demand against 66 k capacity, on the west wall.
- **Wall anchorage:** WA2 anchors at 10 ft on all four walls, 12.0 k demand against 13.95 k capacity. Anchorage governs on every wall line, at Fp = 858 plf with ka = 2.0.
- **Subdiaphragms:** 48 ft by 24 ft, a ratio of 2.0.
- **Erection bracing:** 12 kip braces at 20 ft maximum spacing.

**Conflicts resolved (recorded in the JSON and the narrative)**
- I used the erected geometry, per RFI-041, the erection log and PR-07: dock opening D-3 is 15.5 ft and D-4 starts at 109.5 ft; louver L-2 is 16 ft starting at 154 ft (shop ticket Rev B); opening EY-1 is 44 ft wide.
- The Risk Category II on the architectural code block is superseded by Risk Category III.
- I did not use the superseded or other-building documents: the 2019 Parcel 4B geotech report and its spectra, the Building A summary, and A-101 Rev 1.
- I used the envelope rather than a flexible-only diaphragm, as PR-07 requires.

**Assumptions and limitations**
- **Stage A wall model:** panels are taken as 10 ft wide, laid out from the start of each wall segment.
- **Redundancy factor:** ρ = 1.3 is applied, conservatively, to the tie-down design.
- **Steel anchorage factor:** anchors are designed for 1.4 × Fp under ASCE 7-22 §12.11.2.2.2.
- **Chord, opening-chord and drag forces:** these come from the flexible beam with extra margin factors, not from the membrane model. The perimeter chords on the south and north edges (CH-S and CH-N) are the tightest: 88.3 k demand against 92.7 k capacity.
- **Reported wall forces:** these do not include ρ.

**Constraint register:** 68 requirement rows, each citing the current document and clause, with no superseded sources.

All five files are in `/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/`, with the zip as `submission.zip`:
- `design_record.json`
- `diaphragm_plan.dxf`
- `seismic_calculations.xlsx`
- `constraint_register.xlsx`
- `design_basis.md`