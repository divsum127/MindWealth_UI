from __future__ import annotations

from copy import copy
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo


OUT = Path(__file__).with_name("macro_runic_open_items_status_2026-09-19.xlsx")


EMAIL_REF = (
    'Gmail — Rohit Malhotra, “Macro Runic page (8514, 16 Sep) – open items”, '
    '18 Sep 2026, message 1a0af598208bf37e.'
)


TASKS = [
    {
        "task": "Restore Rohit’s ability to see the current Macro Runic changes on the webpage.",
        "references": f"{EMAIL_REF} Opening paragraph; Rohit also refers to a WhatsApp message that is not available in the connected sources.",
        "id": "P0",
        "status": "Needs verification",
        "finding": "Both local UI services are active and return HTTP 200 on ports 8514 and 8512. This proves server-side reachability only; it does not reproduce Rohit’s external viewing problem, authentication state, browser cache, or the unavailable WhatsApp context.",
        "environment": "Dev UI 8514; prod UI 8512",
        "blocker": "Rohit’s exact WhatsApp report and an external-browser reproduction are unavailable.",
        "evidence": "systemd: both UI services active; curl 127.0.0.1:8514 and :8512 returned HTTP 200 on 19 Sep 2026.",
    },
    {
        "task": "Make the authoritative Combo C fire and cancel rules consistent across code and reference documents.",
        "references": f"{EMAIL_REF} §1. Fire requires WTI 28-day change >+10%, CPI surprise >=+0.2pp, and WALCL flat/shrinking; cancel requires four consecutive Fridays with WTI <+5% and CPI not hot.",
        "id": "1",
        "status": "Partially completed",
        "finding": "The Python detector and CONFIG use the three-leg fire rule, and the cancel code uses four Fridays with both legs. The Named Combos PDF still incorrectly uses “CPI actual <= consensus = NOT HOT” as a fire condition, and its cancel implementation description includes PPI logic that live code does not implement.",
        "environment": "Dev and prod backend code; source PDFs",
        "blocker": "Document correction and live-state cleanup remain.",
        "evidence": "src/macro_intelligence/engine/combo_detector.py:294-326; macro_intelligence/CONFIG.yaml:209-212, 306-323; Runic Agent Named Combos v2.pdf, Combo C row and page 2 cancel logic.",
    },
    {
        "task": "Correct the Named Combos PDF so “not hot” is used only for cancellation and never for firing Combo C.",
        "references": f"{EMAIL_REF} §1, final paragraph; Runic Agent Named Combos v2.pdf currently says CPI actual <= consensus in the Combo C fire rule.",
        "id": "1-doc",
        "status": "Not started",
        "finding": "The checked PDF remains unchanged and contains the superseded fire rule.",
        "environment": "Reference documentation",
        "blocker": "None found; this is an open documentation edit.",
        "evidence": "testing/macro_report_updates/Runic Agent Named Combos v2.pdf, Combo C row.",
    },
    {
        "task": "Confirm which Combo C fire rule is present in the 8514 and 8512 backend code.",
        "references": f"{EMAIL_REF} §2(a).",
        "id": "2a",
        "status": "Completed",
        "finding": "Both checked backend trees require all three fire legs: WTI >=10%, CPI surprise >=0.2pp, and absolute WALCL four-week change <0.8%. The live-state disagreement is caused by persisted data/state, not by different current fire-rule source code.",
        "environment": "Dev API tree; production API tree",
        "blocker": "None for the audit answer.",
        "evidence": "Dev and /home/ubuntu/uiv2/prod/MindWealth_UI copies of combo_detector.py use the same c_new_entry expression.",
    },
    {
        "task": "Remove the invalid 4 September Combo C fire and stop persistence from keeping that invalid episode active on dev.",
        "references": f"{EMAIL_REF} §2(b), §3(e), §5(j), and MR-002 correction in §6(c). Rohit states that CPI was not hot, so C should not have fired.",
        "id": "2b",
        "status": "Not started",
        "finding": "Dev still reports Combo C ACTIVE, week 3, with episode_start 2026-09-04 even though CPI is -0.10pp and the three-leg entry is false. The detector persists C whenever combo_c_cancel.active remains set. Prod reports C cancelled, so the two environments disagree.",
        "environment": "Dev API 8507 versus prod API 8506",
        "blocker": "Requires a safe correction/replay of dev Combo C state and affected fire rows; no Rohit reply is required for the stated rule.",
        "evidence": "Dev /macro/status: active F,C; dev runic.db C rows on 4, 11 and 18 Sep; prod /macro/status: active F only.",
    },
    {
        "task": "Reconcile the CPI number, print date, source, series, and consensus used by the page and cancel monitor.",
        "references": f"{EMAIL_REF} §2(c). Conflicting values cited: -0.10pp narrative, a future 14 Oct row, and the 11 Sep BLS headline print of 0.4% versus 0.4% consensus.",
        "id": "2c",
        "status": "Not started",
        "finding": "The defect remains. Dev’s cancel API selects a future 2026-10-14 CPI row as the latest print. runic.db also contains repeated pseudo-release rows for ordinary dates after 11 Sep. The schema has no headline/core field, so the live series identity is not auditable from the stored row.",
        "environment": "Dev and prod data/API",
        "blocker": "Requires data-ingestion and schema correction, followed by replay.",
        "evidence": "runic.db pending_releases; dev /macro/combo-c/cancel current_cpi.latest_print = 2026-10-14, 0.5/0.5.",
    },
    {
        "task": "Correct the WALCL narrative and use the signed flat-or-shrinking definition consistently.",
        "references": f"{EMAIL_REF} §2(d). Rohit says -0.29% is flat under the +/-0.8% rule, not “not flat.”",
        "id": "2d",
        "status": "Partially completed",
        "finding": "The detector’s entry rule correctly treats absolute WALCL change below 0.8% as flat. The historical narrative called the same value not flat, and no correction/replay of that narrative is recorded. The 18 Sep snapshot now shows a different WALCL reading (+1.26%), so the original 16 Sep wording cannot be validated by looking only at the latest output.",
        "environment": "Backend rule correct; generated narrative/history unresolved",
        "blocker": "Needs narrative correction and point-in-time replay using the 16 Sep data vintage.",
        "evidence": "combo_detector.py c_new_entry; Rohit’s quoted 16 Sep page state; 18 Sep runic_output.json uses WALCL +1.26% in narrative.",
    },
    {
        "task": "Confirm the Combo C cancellation threshold for “CPI not hot.”",
        "references": f"{EMAIL_REF} §3(a).",
        "id": "3a",
        "status": "Completed",
        "finding": "The live configuration and cancel code define not hot as actual <= consensus (zero or negative surprise), not as surprise below +0.2pp.",
        "environment": "Dev and prod backend code",
        "blocker": "None for the threshold answer.",
        "evidence": "macro_intelligence/CONFIG.yaml cpi.not_hot_rule; combo_c_cancel.py cpi_leg_passes().",
    },
    {
        "task": "Choose and store the precise CPI series used by Combo C cancellation: headline or core, month-on-month.",
        "references": f"{EMAIL_REF} §3(b). Rohit notes that 11 Sep is not hot on headline but hot on core.",
        "id": "3b",
        "status": "Not started",
        "finding": "The fetcher can parse headline and core pages, but pending_releases stores both under one release_type/date key and has no series column. The cancellation query therefore cannot prove which series governs.",
        "environment": "CPI ingestion and runic.db schema",
        "blocker": "A product rule is needed only if Rohit has not already fixed headline/core elsewhere; the email requests a proposal/answer.",
        "evidence": "investing_cpi_consensus.py fetches headline and core; runic.db pending_releases schema lacks series identity.",
    },
    {
        "task": "Confirm and document the CPI consensus-source hierarchy.",
        "references": f"{EMAIL_REF} §3(c) and §4 pre-run questions.",
        "id": "3c",
        "status": "Completed",
        "finding": "Configuration says TradingEconomics is primary, Investing.com is used only when an explicit proxy is configured, and CSV is emergency fallback. The currently stored rows nevertheless mix sources and include malformed daily rows, so source policy is answered but data quality is not closed.",
        "environment": "Backend configuration",
        "blocker": "No blocker for the policy answer; ingestion repair remains under task 2c.",
        "evidence": "CONFIG.yaml cpi.consensus_source; investing_cpi_consensus.py module and source tags.",
    },
    {
        "task": "Define how a CPI release that occurs on Friday pairs with the Friday cancellation check.",
        "references": f"{EMAIL_REF} §3(d); Named Combos PDF page 2 only specifies Mon-Thu and post-Friday cases.",
        "id": "3d",
        "status": "Not started",
        "finding": "The live code simply uses the most recent CPI row on or before the check date and does not implement the PDF’s week-aware CPI/PPI steps. A Friday release therefore happens to pair with the same Friday, but this is implicit and the malformed release table makes the result unreliable.",
        "environment": "Combo C cancel engine",
        "blocker": "Rohit asked for a proposed explicit rule; no later reply was found.",
        "evidence": "combo_c_cancel.py _governing_cpi_print() and cpi_leg_passes().",
    },
    {
        "task": "Correct the Combo C cancel counter and suppress it when there was no valid fire.",
        "references": f"{EMAIL_REF} §3(e). With WTI around +19%, a valid active episode would be at 0 of 4; without a valid fire there is nothing to cancel.",
        "id": "3e",
        "status": "Partially completed",
        "finding": "Dev now shows 0 of 4 because WTI is above +5%, which is numerically correct. The monitor still exists because dev’s invalid C episode remains active. Prod shows an unrelated completed cancellation dated 3 Jul. The prerequisite-state defect is not fixed.",
        "environment": "Dev and prod runtime state",
        "blocker": "Depends on removing/replaying the invalid C episode.",
        "evidence": "Dev cancel API: 0/4, active=true; prod cancel API: 4/4, cancelled 2026-07-03.",
    },
    {
        "task": "Replace the independent-leg product with a conditional Combo C cancellation probability and verify the result is recomputed on schedule.",
        "references": f"{EMAIL_REF} §3(f). Rohit explicitly changes the prior multiplication instruction because oil and CPI are dependent.",
        "id": "3f",
        "status": "Not started",
        "finding": "Dev still multiplies the leg probabilities: 9.7% x 62.5% = 6.0625%. This is not a conditional probability. The displayed value changed from the old 2.2%, but the requested methodology change is absent.",
        "environment": "Cancel-probability engine and UI",
        "blocker": "Requires method design, backtest/calibration, and tests; Rohit’s desired conditional approach is clear enough to begin.",
        "evidence": "Dev /macro/combo-c/cancel probability_model on 19 Sep 2026.",
    },
    {
        "task": "Provide the four historical Combo C fire dates and the direction flag used for each.",
        "references": f"{EMAIL_REF} §4, first paragraph.",
        "id": "4a",
        "status": "Not started",
        "finding": "No four-date answer was found. The database currently contains 16 distinct C dates, including seeded 2008/2022/2025 rows and invalid 2026 persistence rows, so its current list cannot serve as the requested validated answer.",
        "environment": "Historical analysis",
        "blocker": "Requires the corrected replay first.",
        "evidence": "runic.db combo_fires count: C has 18 rows across 16 dates.",
    },
    {
        "task": "Replay Combo C from December 2002 using all three fire conditions and list WTI, CPI print/surprise, and WALCL for every fire.",
        "references": f"{EMAIL_REF} §4. The requested checks include Jun 2008, early Mar/Jun 2022, Apr 2025, and 2021 as a negative control.",
        "id": "4b",
        "status": "Blocked — dependency",
        "finding": "No corrected replay artifact was found. The local CPI-consensus history starts in January 2024, so an honest 2002 replay cannot be completed from current data without selecting and acquiring a pre-2024 consensus source.",
        "environment": "Historical analysis and data sourcing",
        "blocker": "Pre-2024 CPI consensus source is unresolved; existing C history is contaminated by seeded and invalid rows.",
        "evidence": "runic.db daily_readings CPI starts 2024-01-12; pending_releases usable CPI starts 2024-01-10.",
    },
    {
        "task": "Decide and document the pre-2024 CPI consensus source for the Combo C replay.",
        "references": f"{EMAIL_REF} §4, “Before you run it.”",
        "id": "4c",
        "status": "Blocked — dependency",
        "finding": "No decision or source acquisition was found. The current database cannot support the requested 2002-2023 surprise series.",
        "environment": "Historical data sourcing",
        "blocker": "Requires a source decision and data licence/availability check.",
        "evidence": "Database coverage audit on 19 Sep 2026.",
    },
    {
        "task": "Define safe behavior when CPI consensus is missing: skip the day, fail the CPI leg, or use another explicit state.",
        "references": f"{EMAIL_REF} §4, missing-consensus question.",
        "id": "4d",
        "status": "Not started",
        "finding": "For a missing CPI reading, the fire detector substitutes zero and therefore fails the +0.2pp fire threshold. The cancel engine does the opposite: if no governing CPI row exists, it returns True and passes the CPI cancel leg. This asymmetry is implemented but not documented as a signed policy.",
        "environment": "Fire and cancel engines",
        "blocker": "Rohit asked for an explicit answer; no later answer was found.",
        "evidence": "combo_detector.py cpi_surprise default 0; combo_c_cancel.py cpi_leg_passes() returns (True, None) if no print.",
    },
    {
        "task": "Replay the latest released hot CPI print across every day until the next release, rather than testing only print dates.",
        "references": f"{EMAIL_REF} §4, latest-released-print instruction.",
        "id": "4e",
        "status": "Partially completed",
        "finding": "The daily CPI reading is forward-filled between releases, which is directionally consistent with this requirement. However, the ingestion currently creates pseudo-release rows on ordinary dates, so the governing print provenance is not reliable and the historical replay has not been run.",
        "environment": "CPI daily readings and historical replay",
        "blocker": "Depends on fixing the release-date table.",
        "evidence": "daily_readings CPI repeats surprise values across days; pending_releases incorrectly stores many of those days as releases.",
    },
    {
        "task": "Update Combo C episode counts, remove the 83% figure everywhere, and correct the Analog Tables after the replay.",
        "references": f"{EMAIL_REF} §4, final paragraph; Cheat Sheet and Named Combos PDF still publish approximately 83% and the disputed dates.",
        "id": "4f",
        "status": "Not started",
        "finding": "Both PDFs retain the 83% figure and disputed examples. The database and page still use row counts as if they were independent episodes, and the analog output is not a corrected C replay.",
        "environment": "Documents, database statistics, API/UI",
        "blocker": "Depends on the corrected history replay.",
        "evidence": "Cheat Sheet v2.2 Combo C row; Named Combos v2 Combo C row; combo_metadata.py/raw_hit_rate().",
    },
    {
        "task": "Remove the stale cancellation note that says F becomes dominant at week 8 and that D+F tension remains.",
        "references": f"{EMAIL_REF} §5(a). Rohit notes that F is around week 24/25 and D is not active.",
        "id": "5a",
        "status": "Not started",
        "finding": "The dev API still returns the exact stale note: “If C cancels -> F becomes dominant (wk 8/26). D+F tension remains.”",
        "environment": "Dev and prod API/UI",
        "blocker": "None found.",
        "evidence": "api/services/macro_service.py if_cancelled.note; live dev and prod cancel endpoints.",
    },
    {
        "task": "Rename or hide the OVX sigma field so it is described as WTI implied volatility in annualised percent.",
        "references": f"{EMAIL_REF} §5(b).",
        "id": "5b",
        "status": "In progress — dev only",
        "finding": "The dev backend now exposes “OVX WTI option-implied volatility,” units, and a 52% display value. The Nuxt component still visibly labels the line “Sigma,” and production lacks the richer backend response.",
        "environment": "Dev backend complete; frontend/prod incomplete",
        "blocker": "Frontend wording change, commit, deploy, and prod verification remain.",
        "evidence": "Dev /macro/combo-c/cancel; RunicTrackerPanel.vue lines 75-78; prod endpoint exposes only the old three probabilities.",
    },
    {
        "task": "Confirm Combo E is live as a three-of-three rule and display CFTC as failing, not pending.",
        "references": f"{EMAIL_REF} §5(c), Combo E paragraph.",
        "id": "5c",
        "status": "In progress — dev only",
        "finding": "The three-of-three detector is live in both backend codebases. Dev’s new overview response correctly says WATCH 2/3 and CFTC not met at the 37.82nd percentile. The current frontend still maps the field as pending, and prod’s older overview reduces the same WATCH state to INACTIVE.",
        "environment": "Backend rule live; dev API improved; frontend/prod stale",
        "blocker": "Frontend contract update and prod deployment remain.",
        "evidence": "CONFIG.yaml Combo E; dev overview API combo_e; prod overview API cape.combo_e_status; runic-mappers.ts pending field.",
    },
    {
        "task": "Update Combo D documentation and resolve whether the correct 1-week bearish hit rate is 56.5% (n=46) or the page’s approximately 40%.",
        "references": f"{EMAIL_REF} §5(c), Combo D bullet. Target rule: VXTS >=1.18, CFTC >=95th, VIX <=13, two of three; show 1W and 2W.",
        "id": "5d",
        "status": "Partially completed",
        "finding": "The code/config uses the requested thresholds and horizons. The Cheat Sheet and Named Combos PDFs remain stale, and the 18 Sep page still shows approximately 40.1% at 5D because raw_hit_rate counts weekly fire rows rather than collapsed episodes. The 56.5% versus 40.1% discrepancy is unresolved.",
        "environment": "Code correct; statistics/docs/page unresolved",
        "blocker": "Requires episode-level reconstruction and document/page update.",
        "evidence": "CONFIG.yaml Combo D and combo_hit_rates.D; 18 Sep runic briefing; both PDFs.",
    },
    {
        "task": "Update Combo E documentation and show its hit rate as pending until MR-004 is resolved.",
        "references": f"{EMAIL_REF} §5(c), Combo E bullet. Target: CAPE >=32, NFCI <=-0.15, CFTC >=85th, three of three, +5 points over four weeks escalation alert, 12M primary.",
        "id": "5e / MR-004 dependency",
        "status": "Partially completed",
        "finding": "The code/config and dev master document use the requested three-leg thresholds, escalation alert, and 12M/6M horizons. Both source PDFs remain stale, and the live page still reports an 18.3% 12M hit rate instead of pending.",
        "environment": "Dev source partly corrected; source PDFs and live output open",
        "blocker": "MR-004 task definition is unavailable with the missing audit workbook; hit-rate publication should remain held.",
        "evidence": "CONFIG.yaml Combo E; docs/MACRO_INTELLIGENCE_MASTER.md dev diff; 18 Sep briefing; PDFs.",
    },
    {
        "task": "Update Combo B documentation and reconcile the validated 3-month figures with the page’s 71.5% and +4.1%.",
        "references": f"{EMAIL_REF} §5(c), Combo B bullet. Validated figures supplied by Rohit: 74.8% overall, 65.3% CUTTING_LATE, 77.8% HIKING_LATE, 91.7% QE, n=274.",
        "id": "5f",
        "status": "Not started",
        "finding": "Both PDFs retain the older 87-91% wording, and the 18 Sep page still reports 71.5% / +4.1%. No reconciliation or document update was found.",
        "environment": "Statistics, documents, API/UI",
        "blocker": "Requires validation against the intended episode dataset and replacement of stale outputs.",
        "evidence": "Cheat Sheet and Named Combos PDF Combo B rows; 18 Sep runic briefing.",
    },
    {
        "task": "Correct the Fed-cycle state after the 16 September rate hike and document the data source and update timing.",
        "references": f"{EMAIL_REF} §5(d).",
        "id": "5g",
        "status": "Not started",
        "finding": "Dev and prod still show PAUSING with source FRED_DFF on 18 Sep. No task-specific fix or explanation of the 16 Sep hike lag was found.",
        "environment": "Dev and prod runtime data",
        "blocker": "Requires checking the fed-cycle classifier and DFF publication/update cadence.",
        "evidence": "Both runic_output.json files and live regime/status data.",
    },
    {
        "task": "Replace the legacy GLOBAL_EASY liquidity label with the v2 liquidity label, expected as EASY_FLAT for the cited 16 September state.",
        "references": f"{EMAIL_REF} §5(e).",
        "id": "5h",
        "status": "Not started",
        "finding": "Dev and prod still publish regime.liquidity = GLOBAL_EASY with source NFCI. Although macro_regime_log_v2 exists, the Runic output has not switched to the v2 label.",
        "environment": "Regime output/API/UI",
        "blocker": "Source-of-truth wiring remains unresolved.",
        "evidence": "Both 18 Sep runic_output.json files; regime_v2_enrich.py shows v2 fields exist separately.",
    },
    {
        "task": "Explain SSI 1.00x PARTIAL versus CONTESTED and display the actual directional vote breakdown.",
        "references": f"{EMAIL_REF} §5(f); Cheat Sheet vocabulary is CONFIRMED / PARTIAL / UNCONFIRMED.",
        "id": "5i",
        "status": "In progress — dev only",
        "finding": "The dev backend now maps the legacy stored status PARTIAL to display status CONTESTED and exposes 2 long, 2 short, 2 neutral votes with multiplier 1.00x. The current Nuxt UI still reads the legacy ssi_layer2_status field and does not consume the new structured block; production also lacks it.",
        "environment": "Dev backend complete; frontend/prod incomplete",
        "blocker": "Frontend contract update and deploy remain.",
        "evidence": "Dev overview API ssi_layer2; macro_service.py build_ssi_layer2_display(); RunicBriefPanel.vue uses ssi_layer2_status.",
    },
    {
        "task": "Calculate and display Combo F mark-to-market return from its fire date.",
        "references": f"{EMAIL_REF} §5(g).",
        "id": "5j",
        "status": "Not started",
        "finding": "Both dev and prod F-window APIs return mtm_pct = null. The frontend falls back to an average return or zero, which can display a misleading +0% rather than the true episode MTM.",
        "environment": "Backend API and frontend mapper",
        "blocker": "Requires an actual fire-date price-to-current-price calculation and removal of the zero fallback.",
        "evidence": "Live /macro/combo-f/window responses; runic-mappers.ts MTM fallbacks.",
    },
    {
        "task": "Replace Combo F’s 666/704 weekly observations with independent episode counts and quote the intended 16 episodes where validated.",
        "references": f"{EMAIL_REF} §5(h); Named Combos PDF says Combo F has 16 instances since 1932.",
        "id": "5k",
        "status": "Not started",
        "finding": "The statistics code counts every weekly combo_fires row joined to forward_returns, not independent episodes. Dev currently reports 666-678 style observations and prod about 704; this is not comparable to Combo C episodes.",
        "environment": "Historical statistics and narrative",
        "blocker": "Requires episode collapsing and likely longer historical source data than the current database’s 2010 start for F.",
        "evidence": "hit_rates.py raw_hit_rate(); combo_metadata.py; runic.db F first date 2010-06-18; PDFs.",
    },
    {
        "task": "Define “recently resolved” with an explicit time window and lifecycle rule.",
        "references": f"{EMAIL_REF} §5(i).",
        "id": "5l",
        "status": "Not started",
        "finding": "The frontend labels a card “Recently Resolved” but merely filters statuses equal to CANCELLED or RESOLVED and takes the first two rows. It applies no time-based recency test and excludes EXPIRED.",
        "environment": "Nuxt frontend",
        "blocker": "Requires a product definition from Rohit if no prior signed window exists.",
        "evidence": "RunicOverviewPanel.vue resolvedCombos computed property.",
    },
    {
        "task": "Make Combo F expire cleanly after week 26 and ensure the house posture cannot fall through to an invalid Combo C episode.",
        "references": f"{EMAIL_REF} §5(j). F started 3 Apr and expires around 2 Oct.",
        "id": "5m",
        "status": "In progress — dev only",
        "finding": "Uncommitted dev backend work now keeps F active through week 26, marks week 27+ EXPIRED, and prevents immediate re-arming without a new below/above-50WMA cycle. It is not in prod and the UI does not consume lifecycle_status/window_message. The invalid dev Combo C episode is still active, so Rohit’s safety concern remains.",
        "environment": "Dev backend only",
        "blocker": "Fix invalid C state, update frontend, commit, merge, deploy, and run post-expiry smoke tests.",
        "evidence": "combo_detector.py evaluate_combo_f_window(); test_macro_overview_issue_regressions.py; dev/prod F-window APIs.",
    },
    {
        "task": "Correct Combo C duration wording so week 2 or week 3 is SHORT, without calling SHORT a 16-week bucket.",
        "references": f"{EMAIL_REF} §5(k). Spec: SHORT <6 weeks, MEDIUM 6-16, LONG >16.",
        "id": "5n",
        "status": "Not started",
        "finding": "The 18 Sep output still renders “Week 3 of 16 (SHORT),” mixing the medium-window ceiling with the SHORT bucket. The detector’s bucket thresholds are correct; the display phrasing is not.",
        "environment": "Briefing/API/UI copy",
        "blocker": "None found.",
        "evidence": "18 Sep runic briefing; combo_detector.py _duration_bucket(); CONFIG.yaml briefing.combo_max_weeks.C = 16.",
    },
    {
        "task": "Classify every MR-001 through MR-080 audit-workbook item as done on dev, done on prod, or open.",
        "references": f"{EMAIL_REF} §6(a); source is attached Macro_Runic_Audit_Log_v2.xlsx, tab 01_ACTION_LIST.",
        "id": "6a",
        "status": "Blocked — source unavailable",
        "finding": "The email body does not contain the 80 task definitions. The Gmail connector does not expose attachments, the workbook is absent from both project repositories and the historical chat archives, and the current Google Sheet does not contain MR labels. A separate register sheet records all MR numbers and every recoverable item.",
        "environment": "Source reconciliation",
        "blocker": "The attached Macro_Runic_Audit_Log_v2.xlsx must be supplied or made accessible.",
        "evidence": "Filesystem and archive search found no workbook; Google Sheet search found no MR-001/MR-002 strings.",
    },
    {
        "task": "Add the 78 missing audit-workbook items to Tasks_Mindwealth v2_TODOs from row 156 onward, preserving the MR number in column A.",
        "references": f"{EMAIL_REF} §6(b).",
        "id": "6b",
        "status": "Blocked — source unavailable",
        "finding": "The current sheet ends at row 142, row 156 is not populated, and no MR labels exist. The 78 source rows cannot be copied without the attached workbook.",
        "environment": "Google Sheet v2_TODOs",
        "blocker": "Missing audit-workbook attachment. No write was attempted because the source rows are unavailable.",
        "evidence": "Current Google Sheet read/search on 19 Sep 2026.",
    },
    {
        "task": "Correct MR-002 so the Combo C fire rule requires hot CPI; remove the invalid 3 August fire based on a -0.422pp surprise.",
        "references": f"{EMAIL_REF} §6(c), MR-002; also tab 02 row 3 and tab 05 Combo C row.",
        "id": "6c / MR-002",
        "status": "Partially completed",
        "finding": "The current detector code requires hot CPI, but the audit workbook could not be corrected and dev still contains invalid C state/history. The current Google Sheet row 91 is blank rather than a traceable MR-002 row.",
        "environment": "Code, data, audit workbook, Google Sheet",
        "blocker": "Workbook unavailable; data replay still required.",
        "evidence": "combo_detector.py; runic.db C rows; Google Sheet A91:J91 is blank.",
    },
    {
        "task": "Correct MR-009 to state that both WTI and CPI legs remain required for cancellation.",
        "references": f"{EMAIL_REF} §6(c), MR-009.",
        "id": "6c / MR-009",
        "status": "Blocked — source unavailable",
        "finding": "Live cancel code requires both legs, but the workbook correction cannot be verified or applied because the workbook is unavailable.",
        "environment": "Audit workbook; backend code",
        "blocker": "Missing workbook attachment.",
        "evidence": "combo_c_cancel.py requires wti_ok and cpi_ok.",
    },
    {
        "task": "Correct MR-029’s claim that the market rose against Combo C every time and reconcile the self-contradictory row referenced by MR-039.",
        "references": f"{EMAIL_REF} §6(c), MR-029 and MR-039.",
        "id": "6c / MR-029, MR-039",
        "status": "Blocked — source unavailable",
        "finding": "The cited workbook rows and report row are unavailable, so the exact contradiction and status cannot be independently verified. No corrected replay exists.",
        "environment": "Audit workbook and historical analysis",
        "blocker": "Missing workbook and corrected Combo C replay.",
        "evidence": "Only Rohit’s correction text is available in the 18 Sep email.",
    },
    {
        "task": "Remove April 2025 as a valid Combo C example in MR-036, tab 06 point 8, and tab 10 item 10.",
        "references": f"{EMAIL_REF} §6(c), MR-036.",
        "id": "6c / MR-036",
        "status": "Not started",
        "finding": "The source PDFs and database still carry April 2025 as a Combo C example/seed. The audit workbook cannot be edited because it is unavailable.",
        "environment": "Documents, database seed rows, audit workbook",
        "blocker": "Corrected replay should precede replacement of the example.",
        "evidence": "Named Combos PDF and Cheat Sheet Combo C examples; runic.db seeded 2025-04-14 row.",
    },
    {
        "task": "Correct MR-037 and tab 06 to say WALCL history starts in December 2002, and investigate whether extra fires were caused by WTI-only firing.",
        "references": f"{EMAIL_REF} §6(c), MR-037.",
        "id": "6c / MR-037",
        "status": "Not started",
        "finding": "No workbook correction or validated replay was found. The present config still sets the WALCL percentile start to 2008, while Rohit’s replay instruction says the raw series begins in December 2002.",
        "environment": "Audit workbook, configuration, historical replay",
        "blocker": "Missing workbook and need to distinguish raw-series start from percentile-window start.",
        "evidence": "CONFIG.yaml WALCL pctile_start = 2008-01-01; Rohit’s email says raw history starts Dec 2002.",
    },
    {
        "task": "Correct MR-062 and tab 12 so the Jun 2008, Jun 2022, and Apr 2025 stub dates are identified as the Combo C list, not Combo B.",
        "references": f"{EMAIL_REF} §6(c), MR-062.",
        "id": "6c / MR-062",
        "status": "Blocked — source unavailable",
        "finding": "The workbook and tab are unavailable. The dates do appear as seeded Combo C rows in runic.db, corroborating Rohit’s correction, but their validity as C episodes is itself disputed.",
        "environment": "Audit workbook and database",
        "blocker": "Missing workbook; corrected replay required before retaining any dates.",
        "evidence": "runic.db seeded C rows dated 2008-06-16, 2022-06-09, 2025-04-14.",
    },
    {
        "task": "Fix the cross-references: MR-074 should point to MR-001, and MR-076 should point to MR-078.",
        "references": f"{EMAIL_REF} §6(c), MR-074 and MR-076.",
        "id": "6c / MR-074, MR-076",
        "status": "Blocked — source unavailable",
        "finding": "No correction could be applied or verified because the workbook is unavailable.",
        "environment": "Audit workbook",
        "blocker": "Missing workbook attachment.",
        "evidence": "Correction wording is available only in the 18 Sep email.",
    },
    {
        "task": "Correct tab 11 row 7 to state that Combo C cancellation is checked on Fridays, not daily.",
        "references": f"{EMAIL_REF} §6(c), final bullet.",
        "id": "6c / tab 11 row 7",
        "status": "Blocked — source unavailable",
        "finding": "Live code checks the counter only on Fridays, but the unavailable workbook could not be corrected.",
        "environment": "Audit workbook; backend code",
        "blocker": "Missing workbook attachment.",
        "evidence": "combo_c_cancel.py _is_friday() guard.",
    },
    {
        "task": "Connect the Macro Runic page to live data instead of relying on hardcoded or fallback values.",
        "references": f"{EMAIL_REF} §7, first bullet; Rohit refers to an August statement that the page was mostly hardcoded.",
        "id": "7a",
        "status": "Partially completed",
        "finding": "Major panels now call backend endpoints, but hardcoded/fallback behavior remains: stale cancellation copy, mock Runic data, frontend defaults such as pending CFTC, zero/average-return MTM fallbacks, and legacy regime labels. The live dev/prod disagreement confirms that the wiring is not closed end-to-end.",
        "environment": "Backend APIs and Nuxt frontend",
        "blocker": "Requires contract cleanup and removal of misleading fallbacks.",
        "evidence": "Nuxt useRunicMacro and runic-mappers.ts; server/utils/runic-mock-data.ts; live dev/prod API comparison.",
    },
    {
        "task": "Verify every Macro Runic field is wired correctly from source data through API to the page.",
        "references": f"{EMAIL_REF} §7, second bullet.",
        "id": "7b",
        "status": "In progress — dev only",
        "finding": "A 15-test dev regression set and a 1,028-test backend suite passed on 15 Sep for selected overview semantics. The current frontend does not consume several new fields, no full source-to-page field audit exists, and prod smoke checks for these changes remain pending.",
        "environment": "Dev backend test suite; frontend/prod incomplete",
        "blocker": "Frontend implementation and end-to-end visual/API verification remain.",
        "evidence": "Job status 15 Sep; dev_to_prod_migration_todos.md Macro Runic block.",
    },
    {
        "task": "Merge the completed Macro Runic dev work to production in one controlled deployment.",
        "references": f"{EMAIL_REF} §7, third bullet.",
        "id": "7c",
        "status": "Awaiting deployment",
        "finding": "No merge has occurred. Dev API is at chatbot-dev 4310dda plus a large dirty worktree; prod API is chatbot-prod 59e351294 from 20 Aug. Dev UI is ui-dev a9b94a6; prod UI is presentation-prod ba2bcfd from 20 Jul.",
        "environment": "API and frontend repositories",
        "blocker": "Open defects, uncommitted dev work, missing frontend changes, and required release verification.",
        "evidence": "git branch/status/log inspection on 19 Sep 2026.",
    },
    {
        "task": "Notify Parth only after the backend/data changes are connected and ready for a single frontend deployment.",
        "references": f"{EMAIL_REF} §7, fourth bullet.",
        "id": "7d",
        "status": "Blocked — dependency",
        "finding": "No evidence of a post-completion handoff was found, and the prerequisite backend/data work is not complete.",
        "environment": "Team handoff",
        "blocker": "Depends on tasks 7a-7c.",
        "evidence": "No completion or Parth handoff record in Gmail, sheet, memory hub, or job log.",
    },
    {
        "task": "Add a model-policy guard so geo, nightly report, Claude-shortlisted, and OpenAI paths cannot select Fable 5 or an expensive ChatGPT model.",
        "references": f"{EMAIL_REF} §8(a), carried forward from 6 Aug.",
        "id": "8a",
        "status": "Partially completed",
        "finding": "Macro, geo, conviction, and Claude-shortlisted paths are currently pinned to Claude Sonnet 4.5-class model IDs or SELECTED_MODEL=claude. There is no shared allowlist/denylist guard, and the chatbot’s OpenAI extractor default is gpt-5.2, so the requested cost-control guarantee does not exist across all paths.",
        "environment": "MindWealth core and MindWealth_UI",
        "blocker": "Requires a central model policy, explicit approved model list, and tests; “Fable 5” also needs terminology confirmation if it is a typo/vendor alias.",
        "evidence": "MindWealth/constant.py; MindWealth/claudeapi.py; chatbot/config.py; macro CONFIG.yaml; conviction agent_dims.py.",
    },
    {
        "task": "Send a point-by-point reply to Rohit’s 6 August “Re: regime doubts” email.",
        "references": f"{EMAIL_REF} §8(b); Gmail thread 19fd667fd4b1b9d8, 6 Aug 2026.",
        "id": "8b",
        "status": "Not started",
        "finding": "The latest email explicitly says this reply is still open. No sent reply or completed point-by-point response was found in the available sources.",
        "environment": "Communication",
        "blocker": "The 6 Aug email is extensive and several underlying tasks remain unresolved; a truthful reply must separate answered, in-progress, and still-open points.",
        "evidence": "Rohit’s 18 Sep §8(b) and full 6 Aug Gmail body.",
    },
    {
        "task": "Confirm whether ports 8514 and 8512 run the same build, and align them only through the normal dev-to-prod release path.",
        "references": f"{EMAIL_REF} §8(c), also asked in the 6 Aug regime email.",
        "id": "8c",
        "status": "Completed",
        "finding": "They are not the same build. 8514 uses the dev UI/API trees and 8512 uses separate production UI/API trees. The current APIs also disagree materially: dev says Combo C active, prod says cancelled; dev exposes structured Combo E/SSI/F lifecycle fields that prod lacks.",
        "environment": "Dev 8514/8507; prod 8512/8506",
        "blocker": "None for the audit answer; alignment requires the still-pending release tasks.",
        "evidence": "systemd WorkingDirectory and NUXT_API_BASE_URL; git heads; live endpoint comparison on 19 Sep 2026.",
    },
]


KNOWN_MR = {
    "MR-001": {
        "task": "Ensure VIX bypass can be active only when Combo B is active, and show the full A6 banner.",
        "context": "Rohit maps this to Google Sheet row 90. Current sheet C90 contains the VIX-bypass defect but does not carry the MR label.",
        "status": "Completed",
        "finding": "The backend guard is present and current dev/prod snapshots both show vix_bypass=false while Combo B is inactive. The sheet’s own status remains stale/misspelled as waiting for input.",
    },
    "MR-002": {
        "task": "Correct Combo C fire logic and remove invalid fires caused by treating CPI “not hot” as a fire condition.",
        "context": "Rohit maps this to Google Sheet row 91, but A91:J91 is currently blank. The email also cites audit tabs 02 and 05.",
        "status": "Partially completed",
        "finding": "Code requires hot CPI, but invalid dev state/history persists and the workbook/sheet row is not corrected.",
    },
    "MR-004": {
        "task": "Resolve the Combo E hit-rate issue before publishing a validated hit rate.",
        "context": "Only this dependency is recoverable from §5(c); the full task definition is in the missing workbook.",
        "status": "Blocked — source unavailable",
        "finding": "The page still publishes an 18.3% 12M figure; Rohit says the display should remain pending until MR-004 is resolved.",
    },
    "MR-009": {
        "task": "Correct the audit note that says the CPI leg was removed from Combo C cancellation.",
        "context": "Rohit says both WTI and CPI legs are required.",
        "status": "Blocked — source unavailable",
        "finding": "Live code requires both legs; the workbook note cannot be edited without the attachment.",
    },
    "MR-029": {
        "task": "Correct the claim that the market rose against Combo C every time.",
        "context": "Rohit says the quoted report row is self-contradictory and points to MR-039.",
        "status": "Blocked — source unavailable",
        "finding": "The cited rows are not available and no corrected replay exists.",
    },
    "MR-036": {
        "task": "Remove April 2025 as a valid Combo C example.",
        "context": "Also affects audit tab 06 point 8 and tab 10 item 10.",
        "status": "Not started",
        "finding": "The PDFs and database still carry April 2025 as a C example/seed.",
    },
    "MR-037": {
        "task": "Correct the WALCL history start to December 2002 and investigate WTI-only false fires.",
        "context": "Also affects audit tab 06.",
        "status": "Not started",
        "finding": "No corrected replay or workbook edit was found.",
    },
    "MR-039": {
        "task": "Resolve the self-contradictory Combo C report row referenced by MR-029.",
        "context": "The full row text is in the missing audit workbook.",
        "status": "Blocked — source unavailable",
        "finding": "Only the cross-reference is available from Rohit’s email.",
    },
    "MR-062": {
        "task": "Identify the Jun 2008, Jun 2022, and Apr 2025 stub list as Combo C rather than Combo B.",
        "context": "Also affects audit tab 12; the dates are still disputed as valid C fires.",
        "status": "Blocked — source unavailable",
        "finding": "The database stores the three dates as seeded C rows, but the workbook is unavailable and the replay is not corrected.",
    },
    "MR-074": {
        "task": "Change the MR-074 cross-reference from MR-002 to MR-001.",
        "context": "Exact correction supplied in Rohit’s email.",
        "status": "Blocked — source unavailable",
        "finding": "Workbook unavailable.",
    },
    "MR-076": {
        "task": "Change the MR-076 cross-reference from MR-080 to MR-078.",
        "context": "Exact correction supplied in Rohit’s email.",
        "status": "Blocked — source unavailable",
        "finding": "Workbook unavailable.",
    },
    "MR-078": {
        "task": "Task definition unavailable; MR-076 should reference this item.",
        "context": "The email provides only the corrected cross-reference, not MR-078’s task text.",
        "status": "Blocked — source unavailable",
        "finding": "Workbook unavailable.",
    },
    "MR-080": {
        "task": "Task definition unavailable; the existing MR-076 reference to this item is wrong.",
        "context": "The email provides only the cross-reference correction.",
        "status": "Blocked — source unavailable",
        "finding": "Workbook unavailable.",
    },
}


STATUS_COLORS = {
    "Completed": "C6EFCE",
    "Partially completed": "FFF2CC",
    "In progress — dev only": "DDEBF7",
    "Not started": "F4CCCC",
    "Blocked — source unavailable": "EADCF8",
    "Blocked — dependency": "FCE4D6",
    "Needs verification": "D9EAD3",
    "Awaiting deployment": "F9CB9C",
}


def style_sheet(ws, widths: dict[str, float], freeze: str = "A2") -> None:
    ws.freeze_panes = freeze
    ws.sheet_view.showGridLines = False
    ws.auto_filter.ref = ws.dimensions
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    thin = Side(style="thin", color="D9E1F2")
    for row in ws.iter_rows():
        for cell in row:
            cell.font = Font(name="Arial", size=10, color="1F2937")
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(bottom=thin)
    for cell in ws[1]:
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 32
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.oddFooter.center.text = "Page &P of &N"


def add_table(ws, name: str) -> None:
    tab = Table(displayName=name, ref=ws.dimensions)
    tab.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tab)


def build() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Open Tasks"
    headers = [
        "Task",
        "References / Additional Context",
        "Source ID",
        "Current Status",
        "Current Finding",
        "Environment / Scope",
        "Blocker or Next Requirement",
        "Evidence Checked",
        "Verified On",
    ]
    ws.append(headers)
    for item in TASKS:
        ws.append([
            item["task"], item["references"], item["id"], item["status"],
            item["finding"], item["environment"], item["blocker"], item["evidence"],
            "2026-09-19 UTC",
        ])
    style_sheet(
        ws,
        {"A": 44, "B": 55, "C": 18, "D": 25, "E": 66, "F": 28, "G": 48, "H": 54, "I": 18},
    )
    for row in range(2, ws.max_row + 1):
        status = ws.cell(row, 4).value
        ws.cell(row, 4).fill = PatternFill("solid", fgColor=STATUS_COLORS.get(status, "FFFFFF"))
        ws.row_dimensions[row].height = 88
    add_table(ws, "OpenTasksTable")

    mr = wb.create_sheet("MR-001 to MR-080")
    mr.append([
        "Task",
        "References / Additional Context",
        "MR ID",
        "Current Status",
        "Current Finding",
        "Source Availability",
        "Verified On",
    ])
    for number in range(1, 81):
        mr_id = f"MR-{number:03d}"
        known = KNOWN_MR.get(mr_id)
        if known:
            task = known["task"]
            context = f"{EMAIL_REF} §6 and related sections. {known['context']}"
            status = known["status"]
            finding = known["finding"]
            availability = "Partially recoverable from the email and current code/data."
        else:
            task = f"Review and classify {mr_id}; the task definition is in the unavailable audit workbook."
            context = (
                f"{EMAIL_REF} §6(a). The complete wording is in Macro_Runic_Audit_Log_v2.xlsx, "
                "tab 01_ACTION_LIST, which is not exposed by the Gmail connector and is absent locally."
            )
            status = "Blocked — source unavailable"
            finding = "The task text and references cannot be recovered without the workbook attachment; no evidence-based implementation status can be assigned."
            availability = "Unavailable: attachment not exposed; no local/archive copy; no MR-labelled Google Sheet row."
        mr.append([task, context, mr_id, status, finding, availability, "2026-09-19 UTC"])
    style_sheet(mr, {"A": 49, "B": 58, "C": 13, "D": 25, "E": 60, "F": 46, "G": 18})
    for row in range(2, mr.max_row + 1):
        status = mr.cell(row, 4).value
        mr.cell(row, 4).fill = PatternFill("solid", fgColor=STATUS_COLORS.get(status, "FFFFFF"))
        mr.row_dimensions[row].height = 70
    add_table(mr, "MRAuditRegister")

    summary = wb.create_sheet("Status Summary", 0)
    summary.sheet_view.showGridLines = False
    summary["A1"] = "Macro Runic Open-Items Status Audit"
    summary["A1"].font = Font(name="Arial", size=18, bold=True, color="FFFFFF")
    summary["A1"].fill = PatternFill("solid", fgColor="17365D")
    summary.merge_cells("A1:D1")
    summary["A2"] = "Source email"
    summary["B2"] = EMAIL_REF
    summary.merge_cells("B2:D2")
    summary["A3"] = "Audit date"
    summary["B3"] = "2026-09-19 UTC"
    summary["A4"] = "Outcome"
    summary["B4"] = (
        "Email-level tasks are fully enumerated and evidence-checked. The MR-001–MR-080 source workbook is unavailable, "
        "so unknown MR rows are explicitly blocked rather than guessed."
    )
    summary.merge_cells("B4:D4")
    summary["A6"] = "Status"
    summary["B6"] = "Email-level tasks"
    summary["C6"] = "MR register"
    summary["D6"] = "Interpretation"
    statuses = list(STATUS_COLORS)
    interpretations = {
        "Completed": "The requested answer or implementation is verified at the stated scope.",
        "Partially completed": "Some layers are correct, but data, documents, frontend, or runtime state remains open.",
        "In progress — dev only": "A dev backend change exists; commit/frontend/prod work remains.",
        "Not started": "No task-specific implementation or correction was found.",
        "Blocked — source unavailable": "The audit attachment or cited row is not accessible; guessing is prohibited.",
        "Blocked — dependency": "A prerequisite data/method/implementation task must finish first.",
        "Needs verification": "Local checks pass, but the reported user-facing issue was not reproduced externally.",
        "Awaiting deployment": "Work has not been promoted through the production release path.",
    }
    for index, status in enumerate(statuses, start=7):
        summary.cell(index, 1, status)
        summary.cell(index, 2, f'=COUNTIF(\'Open Tasks\'!$D:$D,A{index})')
        summary.cell(index, 3, f'=COUNTIF(\'MR-001 to MR-080\'!$D:$D,A{index})')
        summary.cell(index, 4, interpretations[status])
        summary.cell(index, 1).fill = PatternFill("solid", fgColor=STATUS_COLORS[status])
    total_row = 7 + len(statuses)
    summary.cell(total_row, 1, "Total")
    summary.cell(total_row, 2, f"=SUM(B7:B{total_row-1})")
    summary.cell(total_row, 3, f"=SUM(C7:C{total_row-1})")
    for cell in summary[total_row]:
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")

    summary["A17"] = "Critical verified facts"
    summary["A17"].font = Font(name="Arial", size=12, bold=True, color="FFFFFF")
    summary["A17"].fill = PatternFill("solid", fgColor="1F4E78")
    summary.merge_cells("A17:D17")
    facts = [
        "8514 and 8512 are not the same build: they use separate UI and API trees and currently return different Combo C states.",
        "Dev reports Combo C active from 4 Sep despite a negative CPI surprise; prod reports Combo C cancelled.",
        "Dev’s latest CPI monitor incorrectly selects a future 14 Oct row and the database contains pseudo-release rows on ordinary dates.",
        "The conditional cancel-probability request is not implemented; dev still multiplies 9.7% by 62.5%.",
        "The 15 Sep Combo E/F/SSI fixes are uncommitted dev backend work; the Nuxt frontend and prod do not consume them.",
        "The current Google Sheet has no MR labels, row 91 is blank, and row 156 onward is not populated.",
    ]
    for offset, fact in enumerate(facts, start=18):
        summary.cell(offset, 1, f"{offset-17}.")
        summary.cell(offset, 2, fact)
        summary.merge_cells(start_row=offset, start_column=2, end_row=offset, end_column=4)

    for row in summary.iter_rows():
        for cell in row:
            font = copy(cell.font)
            font.name = "Arial"
            cell.font = font
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for cell in summary[6]:
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    summary.column_dimensions["A"].width = 30
    summary.column_dimensions["B"].width = 28
    summary.column_dimensions["C"].width = 20
    summary.column_dimensions["D"].width = 68
    summary.freeze_panes = "A6"
    summary.page_setup.orientation = summary.ORIENTATION_LANDSCAPE
    summary.page_setup.paperSize = summary.PAPERSIZE_A4
    summary.page_setup.fitToWidth = 1
    summary.page_setup.fitToHeight = 1
    summary.sheet_properties.pageSetUpPr.fitToPage = True
    summary.print_options.horizontalCentered = True
    summary.oddFooter.center.text = "Page &P of &N"
    summary.row_dimensions[1].height = 30
    summary.row_dimensions[4].height = 46
    for row in range(18, 24):
        summary.row_dimensions[row].height = 34
    summary.conditional_formatting.add(
        f"B7:C{total_row-1}",
        FormulaRule(formula=["B7>0"], fill=PatternFill("solid", fgColor="EAF2F8")),
    )

    sources = wb.create_sheet("Sources and Scope")
    sources.append(["Source", "What Was Checked", "Result / Limitation"])
    source_rows = [
        [EMAIL_REF, "Full email body and every numbered section.", "Primary task source."],
        ["Gmail — 6 Aug 2026 ‘Re: regime doubts’ (message 19fd667fd4b1b9d8)", "Full email body.", "Used for §8(b) context and original Runic audit concerns."],
        ["Google Sheet Tasks_Mindwealth / v2_TODOs", "Rows A1:J180 and targeted searches for MR IDs, Combo C, and VIX bypass.", "No MR labels; C90 contains VIX-bypass task; row 91 blank; current data ends at row 142."],
        ["Macro_Runic_Audit_Log_v2.xlsx", "Filesystem, repo, and historical-chat searches.", "Unavailable. Gmail connector does not expose attachments."],
        ["Runic Agent Combo Cheat Sheet v2.2", "Extracted PDF text.", "Combo B/D/E statistics and thresholds are stale; Combo C fire rule is correct there."],
        ["Runic Agent Named Combos v2.pdf", "Extracted PDF text including cancel logic.", "Combo C fire rule is wrong; B/D/E are stale; Friday release case is undefined."],
        ["Dev and prod backend repositories", "Git heads/status, source code, SQLite runtime stores, generated 18 Sep output.", "Dev contains uncommitted 15 Sep work; prod is older and runtime states differ."],
        ["Dev and prod Nuxt repositories", "Git heads, systemd service configuration, Runic components/mappers.", "Separate builds; frontend does not consume several new dev backend fields."],
        ["Live local endpoints", "8514, 8512, 8507 and 8506 health/status/overview/cancel/F-window endpoints.", "UI services return HTTP 200; authenticated API comparisons support the recorded findings."],
        ["Project memory and job logs", "Macro hub, asset map, job status/details, dev-to-prod queue.", "15 Sep backend work is tested but pending prod and frontend verification."],
    ]
    for row in source_rows:
        sources.append(row)
    style_sheet(sources, {"A": 48, "B": 62, "C": 70})
    for row in range(2, sources.max_row + 1):
        sources.row_dimensions[row].height = 54
    add_table(sources, "SourcesScopeTable")

    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"
    wb.save(OUT)

    # Structural verification before handing off.
    check = load_workbook(OUT, data_only=False)
    assert check.sheetnames == ["Status Summary", "Open Tasks", "MR-001 to MR-080", "Sources and Scope"]
    assert check["Open Tasks"].max_row == len(TASKS) + 1
    assert check["MR-001 to MR-080"].max_row == 81
    assert check["Status Summary"]["B7"].value.startswith("=COUNTIF")
    check.close()


if __name__ == "__main__":
    build()
