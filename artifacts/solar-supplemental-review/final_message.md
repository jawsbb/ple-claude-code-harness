I've written the replacement memo for Bramwick Commons. The v1 memo used a figure the procedure doesn't allow, and when the figure is computed correctly the screen passes. That reverses the call: the application should advance without a Study Agreement. The new memo replaces the countersigned v1, as the procedure requires when the recomputed value disagrees with an earlier memo.

The memo is at `/filesystem/Bramwick_Commons_Screen_Memo.docx` (8 pages). It isn't in `/filesystem/exports` because I didn't have write access to that folder.

**The screen result**
- **v1 is not valid.** Its 1.1 MW minimum load is the lowest reading of the whole year: a single overnight 15-minute interval at 03:45 on 03/23/2025. The procedure (SRP-3 Rev 3 §4) says the overnight minimum "shall NOT be used". v1 also used a date range that isn't 12 full calendar months (06/24/2024–06/24/2025) and states 60-minute data. The export is 15-minute data, and its lowest 60-minute value is 2,025 kW, so v1's 1.1 MW can't be reproduced.
- **Correct minimum (§4):** I took the 15-minute load file for 07/01/2024–06/30/2025, the last 12 full months before 07/14/2025. It has 35,040 readings with no gaps. Looking only at intervals starting between 10:00 and 15:45 (8,760 of them), the lowest load is **2,400 kW at 11:30 on 02/12/2025**. I excluded no intervals, because nothing on file records an outage, load transfer or switching on ALN-214.
- **The screen passes:** 1,800 kW requested is at or below 2,400 kW, leaving 600 kW to spare (the request is 75% of the minimum). The result holds under three checks:
  - The 02/12 reading is a one-interval dip; dropping it gives 2,418 kW.
  - Counting intervals that start at 16:00 gives the same minimum.
  - Shifting the window an hour for daylight saving gives the same minimum.
  - Every month's daytime minimum is above 1,800 kW.

**What the memo directs**
- **Replace v1:** mark IS-BRAM-2025-06-25 as superseded and add a note on its cover pointing to the new memo, IS-BRAM-2025-07-14.
- **Disposition:** advance without a Study Agreement. This withdraws v1's recommendation, so the Study Agreement package should not go out, and the failed-screen flag on ALN-214 comes off.
- **Applicant:** when the file goes back, tell them of the corrected result.
- **Filing deadline:** 07/21/2025, five business days after the 07/14/2025 review.

**What still has to happen before approval**
- Passing this screen doesn't approve the project. Protection, telemetry and inverter-certification checks still apply, and the memo makes no finding on them.
- v1 only applied this one screen. The other four supplemental-review screens are not re-run or treated as passed; their results need to be on the file.
- Someone needs to confirm the project's application number before filing.

**Other discrepancies the memo records**
- **No application on the queue:** Bramwick doesn't appear in the 07/14/2025 active or on-hold queue reports. The only other reference is a pre-application discussion noted on the feeder capacity map.
- **Wiki copy of the load data:** the DER Program wiki describes the export as hourly data for 07/14/2024–07/13/2025, with different values (1,676 kW vs 5,628 kW at 00:00 on 07/14/2024). I used the named spreadsheet as the governing source.
- **Standards conflict:** the interconnection standard's class table (DIS-01 Table 3-1) sends 1–5 MW projects to a full system impact study. Its own §4 and SRP-3 §2(b) allow supplemental review for those projects instead, so I applied SRP-3 and noted the conflict for Standards Engineering.

**Assumptions:** the review date is 07/14/2025; 1.8 MW is the filed nameplate, with no claim of a lower controlled output; export timestamps are interval start times in local time. The memo leaves the reviewer signature and Meera Vellanki's countersignature to be added; it becomes the memo of record once both sign.