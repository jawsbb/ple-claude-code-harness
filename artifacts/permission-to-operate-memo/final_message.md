I've written the memo to Lena and opened the OpenProject work package. The answer to her is **no: Permission to Operate cannot issue on 08/04/2025 on the record as it stands at 07/14/2025, so she should hold.**

**Why it can't issue.** The site does not meet the live-telemetry condition (ISA §6.2 and §7.2; TCS-02 §5, which has no interim provision).
- **The fault:** the Company's RTU on the POI pole gets its power from the customer's own equipment, on the far side of the POI recloser. The path runs from the recloser through T-1, the PV switchboard, transformer TX-1 and panel PP-1 to circuit 1 (Equipment Schedule E-101 Rev C). Whenever the recloser is open, the RTU runs on its UPS alone.
- **Why it's dead now:** the ISA (§6.1) keeps the recloser open until permission to operate. It was opened at 15:35 on 07/08/2025 after the witness test. With the stated 5.5 h UPS runtime, the RTU would have lost power at about 21:05 that day. Lena can check this at the SCADA display, where the site's points should show as communications-lost or stale.
- **A wrong entry in the record:** the commissioning checklist (CX-CW-01) shows the RTU points as valid at SCADA and telemetry as live at the SOC, both on 07/08. Both were confirmed during the witness test while the recloser was closed, so they no longer hold.
- **It won't fix itself after start-up:** after permission to operate, any recloser opening longer than the UPS runtime would leave the SOC blind to the site. This conflicts with TCS-02 §3.1, §3.4 and §4.3, ISA §6.3, §8.3 and §8.4, and DPS-07 §6.3.

**What has to happen first, and by whom:**
1. **Corwyn Realty Partners (through their contractor, Brantley Electric):** give the RTU a supply that doesn't depend on the PV system or the recloser. One option is a circuit from the office complex's own service, as their monitoring cabinet already has. They must ask the Company in writing to approve the change (ISA §8.7, §12.2) and get City of Wrenford permit coverage and inspection for the new circuit.
2. **Marcus Deele (SCADA/EMS Engineering):** issue the Company's site-specific drawing for the RTU supply (none is on the record for Corwyn) and confirm the RTU load and battery runtime. Then confirm the RTU points are valid again.
3. **DER Program Office, Contracts:** give the written approval of the change.
4. **S. Rennick (Commissioning):** correct the commissioning checklist.
5. **Lena (SOC):** confirm live telemetry at the moment permission is to issue, and only then issue it.

**Can it be done by 08/04/2025?** There are 15 business days from 07/15 to 08/04/2025. The work is ordinary in scope, so it is possible if Corwyn starts at once. But nothing on the record shows it requested, designed, permitted or scheduled. Permission issues on the first day all five steps are done, which is 08/04/2025 only if they are finished by then.

**Everything else needed for permission is in place on the record:**
- The agreement was executed on 09/12/2024.
- The inverter model is on the current certified equipment list (CEL-2025-Q2, row 18), and its certificate of conformance is on file.
- The witness test on 07/08/2025 passed and is signed by M. Halbrook, P.E.
- The city gave final approval under permit WEP-25-0317 on 07/02/2025.
- The revenue meter was set and tested on 07/08/2025.
- Corwyn does not appear on any hold list, payment ledger or withdrawal log.

The four matters under separate review are left out. The next edition of the equipment list, planned for 07/31/2025, doesn't affect Corwyn because the site was witness-tested rather than granted a waiver.

**Assumptions:**
- The recloser has stayed open since 07/08 as the ISA requires; no later switching order is on the record.
- The RTU supply is as E-101 Rev C shows.
- I found no correspondence about the supply in the files, mail or wiki.

The memo leaves signature, name and date lines blank for the reviewing engineer (P.E.).

**Work package:** #47 in DER Program Backlog Review, assigned to S. Rennick, running 07/14 to 08/04/2025. It records the hold, the reason, each party's actions including Corwyn's, and the out-of-scope items.

Files are in /filesystem:
- Corwyn_PTO_Memo.docx