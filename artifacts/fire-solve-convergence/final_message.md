I've written the disposition note at **/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx** (rev A, dated 10/10/2025, 7 pages when converted to PDF). It's on the project letterhead, carries your signature, a reviewer block for Marguerite Falk (left blank for her to sign), your seal and our stamp boundary wording: "CFD thermal analysis only. Fire-resistance rating certified separately by others."

**Disposition:** Attempt 3 is closed and rejected, and Mulshi should not start a fourth steady attempt. In its place the note authorizes one transient LES run (fireFoam) of case 3.1-B (240°, 8.0 m/s at 6.1 m), with six hold points.

**The residual plateau**
- **What the plume should show:** the firm's puffing correlation (Modeling Standard rev 4 §4) gives f = 1.5·D^-½ with D = 3.0 m, so 0.87 Hz and a period of 1.15 s.
- **What the run showed:** a 1.15 s period (0.87 Hz).
- **How close:** within 0.41 % on both frequency and period.
- **Does a steady solution exist?** No. Section 4 of the standard says no time-invariant flow field exists for this plume. The plateau is the plume's real puffing, not a solver artefact, so all three of Mulshi's remedies are rejected.

**Rest of the delivered setup:** seven items don't conform to our standards:
1. A steady SIMPLE loop instead of a transient solve.
2. RANS k-ε instead of LES; it should be LES with the WALE model.
3. Residual controls that were loosened twice during the run.
4. Steady under-relaxation factors.
5. The time-control block.
6. Radiation set up as 32 rays with a single grey band; Appendix A calls for 2 bands split at 2.5 µm.
7. No coupled solid regions for the wall leaves and ties appear in the log (§6 requires them).

Things that do conform: the solver, combustion model, thermodynamic data, wind-inlet type and revC geometry. Revision D isn't adopted because there is no change order for it.

**Authorized time-control block:** fireFoam; startFrom latestTime; startTime 0 s; stopAt endTime; endTime 31.10 s; deltaT 0.001 s (starting value only); adjustTimeStep yes; maxCo 0.9; maxDeltaT 0.01 s (from the reference dictionary); writeControl adjustableRunTime; writeInterval 0.0461 s; writePrecision 8; everything else as in the reference.
- The write interval is the largest that keeps at least 25 samples per period: 1.1547 s / 25 = 0.046188 s, so 0.0461 s.
- The end time is 8.00 s of start-up plus 20 periods (23.09 s), which is 31.09 s, rounded up to 31.10 s.
- **Nine entries differ from what Mulshi delivered:**
  - startFrom: startTime → latestTime
  - endTime: 2000 iterations → 31.10 s
  - deltaT: 0.01 s fixed → 0.001 s starting value
  - adjustTimeStep: no → yes
  - maxCo: not set → 0.9
  - maxDeltaT: not set → 0.01 s
  - writeControl: timeStep → adjustableRunTime
  - writeInterval: 100 steps → 0.0461 s
  - writePrecision: 6 → 8

**Mesh:** attempt 3 ran on the production mesh (11,214,862 cells, with the wall regions), not the verified study grid (11,196,000 cells, air only).
- **What our verification covers:** only the resolution basis at a 0.5 m cell size, giving D*/dx = 7.52, plus a resolved-turbulence (Pope) fraction of 84 % measured on the study grid.
- **What it doesn't cover:** the production mesh itself, the Pope check on that mesh (still open), the wall, cavity and tie resolution, the averaging window behind the 84 %, the actual cell size in the plume region, or revision D.

**What carries forward:** the mesh, the 64-way partitioning, the solver, combustion and radiation models (radiation re-banded), and the probes. The inlet carries forward with Uref 8.0 m/s, Zref 6.1 m, z0 0.03 m, d 0.0 m and flowDir (cos 240°, sin 240°, 0). That direction needs checking: in an x-east, y-north frame that vector points toward 210°, so it may not represent wind from 240°.

**Cost (solver wall clock only)**
- **The figures:** the only run in physical time is the study fine grid, 40.00 s in 5 h 45 min. Scaled linearly, that gives **4 h 28 min per case** and **26 h 49 min for the 6-case matrix** in the scope of work.
- **Can the firm's basis be met?** Not yet. The rate isn't from the production grid, the core count isn't the same, and the 5 h 45 min may include cloud-burst start-up time. Attempt 3 reached 0.00 s of physical time, so it gives no rate.
- **What the time step and Courant margin imply:** the study grid's maximum Courant number was 0.90 against a 0.90 limit, and its average step was 2.2e-3 s, well under the 0.01 s ceiling. So the step is set by the smallest cells, and the production mesh has smaller fluid cells (0.125 m and 0.0625 m).
- **What the figure is worth:** it's a lower bound only, not to be quoted for pricing or scheduling. A firm-basis number needs case 3.1-B's own rate.
- **What attempt 3 consumed:** 6 h 41 min wall clock on 64 cores, 424.3 CPU-hours and 26.73 node-hours. That is 1.49 times the floor for one case and 25 % of the matrix floor.
- **What's usable downstream:** only the record of the plateau as evidence of the puffing period, the proof that the mesh loads and partitions on 64 cores, and the inlet settings. The solution fields can't be used.

**Things I noticed in the record:**
- The delivered controlDict says endTime 2000, but the run stopped at 800 iterations, so it isn't the dictionary that was run.
- The log has an unexplained gap of about 4,836 s between iterations 775 and 800.
- An archived Mulshi setup was copied from the Dry Wash aerospace case, which §7 of the standard prohibits. Attempt 3 didn't use it, and the note says it shouldn't be revived.

**Assumptions I made:**
- You are Gordon Selby, so the note carries your signature as authorizing engineer.
- The 8.00 s start-up is the value recorded in the study. One hold point requires confirming it during the run and extending the end time if needed.
- The 1.15 s observed period comes from the operator's notes; the log excerpt is too sparse to re-derive it independently.
- The 5 h 45 min study time is solver-only time, which the record doesn't fully establish.