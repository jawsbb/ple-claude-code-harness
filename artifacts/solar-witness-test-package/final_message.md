I've filed the Word package and updated the case. Case #45 is closed after confirming that the three arrays in the package match the three scheduling items on it. No array can be put to the System Operations Center (SOC) for release as at 07/14/2025.

**Deliverable:** `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` in the document store. I downloaded it again after upload and it opens and reads correctly.

**Scope on 07/14/2025:** five arrays are in the batch: Cravenwood High, Darnwick Elementary, Holcott Library, Lockmere Middle and Marden Falls WRF. Tresbay Community Center is out because it withdrew on 07/09/2025. That withdrawal is recorded only on case #45, not in the withdrawal notice log.

**Is the installed inverter on the current Certified Equipment List (CEL-2025-Q2, effective 04/30/2025)?** The rule is the Witness Test & Waiver Procedure, ENG-PRC-014 Rev 3 §3 and §4.1: only the current edition counts, and the equipment actually installed is what's checked.

| Array | Installed inverter | Carried? |
|---|---|---|
| Cravenwood High | Solmery SM-215K-3P | Yes |
| Marden Falls WRF | Solmery SM-245K-3P | Yes |
| Darnwick Elementary | Arvexa PV-750 | **No** – not on any edition |
| Holcott Library | Selvix SV-720 | **No** – only on the superseded CEL-2024-Q4 |
| Lockmere Middle | Selvix SV-720 | **No** – see below |

- **Lockmere:** the checklist shows 4 × Torvane TE-180K. A Standards Engineer's file note on the commissioning wiki says a Selvix SV-720 was swapped in on site after the checklist was submitted. I went by that note.
- **Cravenwood and Marden Falls:** both can be considered for a waiver, but the decision stays with Standards Engineering. If the waiver is signed after CEL-2025-Q3 comes out (planned 07/31/2025), each array has to be checked again against that edition.

**Witness-test package (Darnwick, Holcott, Lockmere):**
- **Tests (ENG-PRC-014 §4.2, IEEE 1547.1):** voltage and frequency trip tests, anti-islanding, and ride-through checks against each site's approved settings sheet. At Lockmere every inverter test has to be repeated, because the earlier results were taken on the TE-180K, which isn't installed.
- **Who:** the customer's commissioning agent performs the tests. An Alleniom witness engineer assigned by Standards Engineering witnesses and signs them. The commissioning coordinator schedules them.
- **On file first:** each checklist corrected to "witness test required", the test plan, instrument calibration certificates, the settings sheet, and the manufacturer's certificate and factory test report.
  - Lockmere also needs a revised checklist showing the SV-720 and an equipment change order under its interconnection agreement.
  - Darnwick also needs protection engineering to confirm the protection requirement is met without a listed inverter.
- **Case items:** I logged WP #47 (Darnwick), #48 (Holcott) and #49 (Lockmere), each linked to case #45, starting 07/14/2025 with a target of 08/15/2025. They are still at "New" because the system wouldn't let me move them to "To be scheduled".

**SOC release list: none.** A release needs both a signed witness-test or waiver disposition (ENG-PRC-014 §4.3) and live telemetry (TCS-02 §5). No array has both.
- **Marden Falls** is next: telemetry is live and its inverter is carried, so the only missing item is Standards Engineering's signed waiver.
- **Cravenwood** also has no telemetry yet.
- **Lockmere** has live telemetry but needs the witness test.
- **Holcott and Darnwick** need both the witness test and telemetry.

**Discrepancies reported in the document:**
- All six checklists carried a "waiver eligible" mark copied forward for the whole batch rather than checked site by site.
- The Marden Falls checklist misstates the waiver date as the commissioning date; the procedure uses the date Standards Engineering signs.
- ENG-PRC-014 §4.2 points to DIS-01 §6 for the ride-through tests, but that section is about monitoring and control. I scoped ride-through to the approved settings sheets instead.
- The Cravenwood wiki page says 850 kW; the checklist says 860 kW.
- The Darnwick and Holcott inverter ratings don't match the nameplates (750 vs 640 kW, 720 vs 510 kW).

**Assumptions:** the witness engineer isn't named anywhere in the record, and I didn't invent test dates. The mailbox was empty.