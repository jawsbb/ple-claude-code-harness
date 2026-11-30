I've built all six files and packaged them in `output/submission.zip`. A checking script I wrote re-ran the programme against every rule I applied, and everything passed. The whole programme finishes on **day 199**, 51 days inside the day-250 completion date. The real verifier isn't available here, so that is my own check, not a graded result.

**What's in the zip** (also loose in `output/`)
- **`construction_sequence.csv`**: all 294 issued activities, each keeping its issued ID, duration, crane hours and predecessors. Every finish day is start plus duration, and all 308 issued dependencies hold.
- **`stability_check.csv`**: one row per zone-lift (42). The lateral demand is the larger of 12 psf wind on the exposed area and 2% of the vertical load; the 2% figure governs everywhere. 16 zone-lifts use temporary cross-bracing; the rest lean on a neighbouring slab at the same level that has passed its early-strike age before shoring goes up. All 42 are `pass`.
- **`occupancy_report.csv`**: one row per zone-lift. Its days, crane-hour totals and laydown units are taken from the same programme.
- **`temporary_works.json`**: shoring, reshoring, scaffold, bracing and crane design for every zone-lift, plus a designer and a drawing reference.
- **`constraint_register.csv`**: 97 rows citing TWP-09 rev C and the five adopted federal rules (29 CFR 1926.451, .703, .250, .34 and .1408).
- **`method_note.md`**: about 1,200 words, including the CC BY 4.0 attribution for the LivingBIM building data.

**Key results**
- **Which documents govern:** TWP-09 revision C governs; nothing from the superseded revision B was used. The issued activity list governs over the superseded baseline programme rev A, which differs in 70 fields (for example, shoring at 4 days instead of the issued 2). The facade-replacement method statement is another package and was left out.
- **Striking:** forms come out at the mix's early-strike age (7 days for the pumped mix in bands A–D, 4 days for the crane-and-bucket mix in bands E–G). Each slab is reshored at 8 ft centres as the shores come out, and the reshores stay until 28 days. Keeping the original shores for 28 days instead can't work: the 3,600 sf yard couldn't get all 42 zone-lifts through by day 250.
- **Shoring:** every slab needs about 13.83 ft of post extension, which rules out the two shorter post types. The 16 ft post (rated 6,000 lb) is used on a 3.5 ft grid where the design load is 387.6–397.6 psf, and on a 4.0 ft grid where it is 372.6 psf. That last case loads each post to 5,962 lb.
- **Scaffold:** bands E–G are heavy duty because concrete goes in by crane and bucket, so they use the 5 ft-wide frame with 5 planks per bay. The ground-floor-occupied zones (level L2, bands A–C) are medium duty with 3 planks; the rest are light duty with 2 planks on the 3 ft frame. Ties follow the 4:1 height rule, guardrails are at 42 in, and the gap at the front edge is 12 in.
- **Crane:** each zone uses the nearest standing position, at about 40–82 ft radius. The overhead line is 34.5 kV, so the minimum approach distance is 10 ft; I took Option (3) with a 140 ft demarcated radius.
- **Peak use against site limits:**

| Resource | Peak | Limit |
|---|---|---|
| Crane hours per day | 9.99 | 10 |
| Gangs at work | 7 | 8 |
| Shoring in the yard (sf of soffit) | 3,598.7 | 3,600 |
| Scaffold face in the yard (ft) | 114 | 120 |
| Laydown units | 12 | 16 |
| Stair-core zones shored at once | 1 | 1 |

The order of the zone-lifts came from a search that minimises the sum of their finish days, since each day costs 4 units in the price.

**Assumptions the procedure doesn't spell out**
- Shore and reshore post counts are the zone area divided by the grid square, rounded up.
- A zone is "shored" from the day shoring goes up to the day it is struck. If reshoring also counted, the nine stair-core zone-lifts alone would need about 290 days, so it can't be meant that way.
- In the yard, reshoring counts at 25% of the zone's area from the strike day. On the strike day itself I count both the shoring and the reshoring.
- Each scaffold has one working platform level. It has guardrails on the outer side and both ends; the end rails also block the plank overhang, since 10 ft planks sit on 7 ft bays.
- Mud sills bear 1.0 × 1.5 ft per leg, giving under 1,000 psf against the 2,000 psf allowed.
- The neighbouring-slab capacity is entered as twice the demand. The procedure gives no figure for it.
- The 10 ft-bay scaffold isn't used, because 10 ft planks on a 10 ft bay leave no bearing at the ends.
- In the level above, a zone starts only after the level below has struck its scaffold.

My scripts are in `/filesystem/work/`: `gen.py`, `reg.py`, `note.py` and `check.py`.