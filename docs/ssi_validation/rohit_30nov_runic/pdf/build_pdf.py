"""Builds MindWealth_Macro_Runic_30Nov_results.html and .pdf from the study results (weasyprint)."""
import csv, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
def rd(p):
    with open(os.path.join(R, p)) as f: return list(csv.DictReader(f))
def tbl(head, rows, cls=""):
    h = "".join(f"<th>{html.escape(str(c))}</th>" for c in head)
    b = ""
    for r in rows:
        b += "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'
def f1(x, sign=True):
    if x in ("", None): return ""
    v = float(x); return f"{v:+.1f}" if sign else f"{v:.1f}"
def yn(x): return {"True":"yes","False":"no"}.get(x, x)

def g_table(sig):
    rows = []
    legcol = "first_fire_HY 4w bps" if sig == "G1" else "first_fire_HY 13w bps"
    for i, r in enumerate([r for r in rd("g/results/g_episodes.csv") if r["signal"] == sig], 1):
        live = r["matured_12m"] != "True" and r["first_fire"] >= "2026"
        mf = r["max_fall_12m"]
        f5 = yn(r["fell5_before_up5"]); f10 = yn(r["fell10_before_up5"])
        if live: f10 = "pending"
        rows.append([i, r["first_fire"], r["last_fire"], f'{float(r["first_fire_VXTS"]):.3f}',
            f'{float(r[legcol]):+.0f}', f'{float(r["first_fire_VIX"]):.2f}']
            + [f1(r[f"spx_{m}m"]) for m in range(1, 13)]
            + [f1(mf) + (" so far" if live else ""), f5, f10, yn(r["refired"]) if True else ""])
    hy = "HY 4w" if sig == "G1" else "HY 13w"
    head = ["#", "First fire", "Last fire", "VXTS", hy.replace("HY","HY")+" bp", "VIX"] + [f"{m}M" for m in range(1, 13)] + ["Max fall 12M", "Fell 5% first", "Fell 10% first", "Re-fired"]
    return tbl(head, rows, "wide")

def d_table(path, recommended):
    rows = []
    for i, r in enumerate(rd(path), 1):
        if recommended:
            rows.append([i, r["first_fire"], r["last_fire"], r["fire_days"], r["legs_met"], r["vxts"], r["vix"], r["cftc_pct_3y"],
                f1(r["spx_1W"]), f1(r["spx_2W"]), f1(r["spx_1M"]), f1(r["spx_3M"]), "yes" if r["other_active_on_first"]=="True" else ("yes, inside (%s days)" % r["other_fire_days_inside"] if r["other_fire_days_inside"] not in ("0","") else "no")])
        else:
            rows.append([i, r["first_fire"], r["last_fire"], r["fire_days"], r["vxts"], r["vix"], r["cftc_pct_3y"],
                f1(r["spx_1W"]), f1(r["spx_2W"]), f1(r["spx_1M"]), f1(r["spx_3M"]),
                "yes" if r["other_active_on_first"]=="True" else "no", r["other_fire_days_inside"]])
    if recommended:
        head = ["#", "First fire", "Last fire", "Fire days", "Legs on first fire", "VXTS", "VIX", "CFTC rank", "SPX 1W %", "2W %", "1M %", "3M %", "D-confirmed active?"]
    else:
        head = ["#", "First fire", "Last fire", "Fire days", "VXTS", "VIX", "CFTC rank", "SPX 1W %", "2W %", "1M %", "3M %", "Recommended D active on first day?", "D fire days inside"]
    return tbl(head, rows, "wide")

def d_rec_overlap():
    # recommended-D "D-confirmed inside" column from README: episodes 8,11,14,19 contain D-confirmed days
    return ""

CSS = """
@page { size: A4 landscape; margin: 12mm 11mm 14mm 11mm; @bottom-center { content: "MindWealth Macro Runic - results for Rohit's 30 Nov 2026 email - page " counter(page) " of " counter(pages); font-size: 8pt; color:#666; } }
body { font-family: 'DejaVu Sans', 'Liberation Sans', sans-serif; font-size: 9.5pt; color:#1b1b1b; line-height:1.3; }
h1 { font-size: 20pt; margin: 0 0 2mm; color:#12355b; }
h2 { font-size: 14pt; color:#12355b; border-bottom: 1.5px solid #12355b; padding-bottom:1mm; margin: 0 0 3mm; break-after: avoid; }
h3 { font-size: 10.5pt; margin: 4mm 0 1.5mm; color:#12355b; break-after: avoid; }
p { margin: 1.5mm 0; }
.sec { break-before: page; }
table { border-collapse: collapse; width:100%; margin: 1.5mm 0 3mm; font-size: 9pt; }
th { background:#12355b; color:#fff; font-weight:600; text-align:left; padding: 1.2mm 1.5mm; vertical-align: bottom; }
td { border-bottom: 0.5px solid #c8cfd8; padding: 1mm 1.5mm; vertical-align: top; }
tbody tr:nth-child(even) td { background:#f3f6fa; }
table.wide { font-size: 9pt; table-layout: auto; } table.wide th, table.wide td { padding: 0.8mm 0.5mm; text-align:right; white-space: nowrap; } table.wide th { white-space: normal; }
table.wide th:nth-child(-n+3), table.wide td:nth-child(-n+3) { text-align:left; }
tr { break-inside: avoid; }
.ok { color:#0a6b2d; font-weight:700; } .no { color:#9a2a2a; font-weight:700; } .warn { color:#8a5a00; font-weight:700; }
.box { border-left: 4px solid #d98e04; background:#fff7e6; padding: 2mm 3mm; margin: 2mm 0; }
.note { color:#444; font-size: 9pt; }
.title { margin-bottom: 4mm; }
.sub { color:#555; font-size:10pt; margin-bottom:4mm; }
"""

H = []
H.append(f"<html><head><meta charset='utf-8'><title>MindWealth Macro Runic - results, 30 Nov 2026 email</title><style>{CSS}</style></head><body>")

# ---------- 1 summary
H.append("<div class='title'><h1>Macro Runic: results for your 30 Nov 2026 email</h1><div class='sub'>Data to the 2 Dec 2026 close (G, B, D, E, VXTS) and the 24 Nov CFTC report. Everything adopted here is live on 8514; section 10 lists each item.</div></div>")
H.append("<h2>1. Summary: tests 1 to 6</h2>")
H.append(tbl(["Test", "Result", "Rule outcome"], [
 ["1. G1 / G2 episodes", "G1: 4 of 10 episodes fell 5% before rising 5% (40%) vs 36.6% base, +3.4 pts, p 0.53. G2: 7 of 13 (54%), +17.2 pts, p 0.16, plus 1 live episode. Re-fired beats one-off: G1 +58 pts, G2 +5.6 pts.", "<span class='no'>G1: 'context only, no edge shown'</span>. <span class='ok'>G2: kept, 'provisional'</span>. 'Escalated' badge: <span class='ok'>G1 yes</span>, <span class='no'>G2 no</span>."],
 ["2. G card states", "G1: 8 cards, 3 confirmed (38%). G2: 11 cards, 5 confirmed (50%). Median days lit 63 (G1), 101 (G2). Best other setting for G2: 3%/3m (64%) by the 30 Nov bar, 7%/6m (83%) by the 7 Nov bar.", "<span class='warn'>Default 5% / 3 months / 4 weeks kept</span>. The two readings disagree, so we need your choice."],
 ["3. 2 Nov G2 fire", "Live rule on 2 Nov was the old G only. On official closes VIX was 21.15 on 2 Nov, so G2 did not fire that day; the G2 episode is 16 Oct to 9 Nov. G2 is CONFIRMED today.", "Your reading <span class='ok'>confirmed</span>, with one correction (1 PM reading vs close)."],
 ["4. CFTC in B", "Your B definition: without CFTC, 11 episodes, 3M up rate +6.4 pts over base. The live detector's B differs from your email (VIX 25 vs 28, HY AND vs OR); on that version it passes (8 episodes, +12.1 pts).", "<span class='no'>Your B: fails, B kept as is</span>. Live-detector B: would pass. Definition needs your answer."],
 ["5. CFTC in E", "2017-26: CFTC leg lowers the 12M average by 13.1 pts. 2007-16: E never fires with or without CFTC (CAPE was never 32 or more).", "<span class='warn'>Rule cannot be met in both periods: CFTC stays a flag only</span>."],
 ["6. VXTS gates", "Inverted: only 0.85 or lower clears the bar, on 'SPX down at 1M' (8 episodes, 50% vs 35%). No steep level (85th: 1.206, 95th: 1.254) clears it.", "<span class='ok'>Inverted gates unchanged 0.95 / 0.85</span>; steep gates unchanged 1.10 / 1.20, 'context, no edge'."],
], "sum"))
H.append("<h3>Your 10 decisions: what the numbers say</h3>")
H.append(tbl(["Item", "Finding"], [
 ["Decision 6 (F, COT public at the close)", "Re-derived: F gains the 3 Apr 2026 episode, loses none. F is 8 of 9 (89%) vs 79% base, p 0.41. 159 stored CFTC readings used a report not yet public."],
 ["Decisions 9 and 10 (cards)", "Every card now has episodes, hit rate and its own base (section 7). D and D-confirmed are the only cards with p below 0.05."],
 ["CFTC 26 Nov reading", "94.87 rounded to 95 on the card; tier is RARE until 95.00. Next report (95.51) is EXTREME from 30 Nov. Real positioning, not a data issue."],
 ["Today (4 Dec close, latest nightly)", "G1 not lit (context only). G2 CONFIRMED since 19 Nov: lit since 16 Oct, re-fired 9 Nov, SPX -4.7% vs the trigger close, largest fall -9.8%, stays lit until 9 Feb 2027. E lit with the crowded fast money flag (CFTC 3y rank 92.4, RARE). A, B, C, D, D-confirmed and F not firing."],
], "sum"))

# ---------- 2 test 1
H.append("<div class='sec'></div><h2>2. Test 1: G1 and G2 episode tables</h2>")
H.append("<p>Checked daily at the close from 3 Jan 2007 to 2 Dec 2026. Fire days less than 4 weeks apart are one episode, dated at the first fire. SPX columns are % change from the first-fire close (21 trading days per month). 'Fell 5% first' means SPX fell 5% before it rose 5% within 12 months. 'Re-fired' means it fired again within 8 weeks of the first fire. <b>Base:</b> on every trading day with a complete 12-month window (4,758 days, 2007 to Nov 2025) SPX fell 5% before rising 5% on <b>36.6%</b> of days, and fell 10% first on 22.5%.</p>")
H.append("<h3>G1 fast credit jump: VXTS &lt; 1.00, HY 4-week change at least +30 bps, VIX at most 20</h3>")
H.append(g_table("G1"))
H.append("<div class='sec'></div><h3>G2 slow credit deterioration: VXTS &lt; 1.05, HY 13-week change at least +40 bps, VIX at most 20</h3>")
H.append(g_table("G2"))
H.append("<p class='note'>Episode 14 (16 Oct 2026) is live: its 12-month window is not complete, so it is shown but not scored. It has already fallen 5% before rising 5%.</p>")
H.append("<div class='sec'></div><h3>Test 1 rules applied</h3>")
H.append(tbl(["", "G1 fast credit jump", "G2 slow credit deterioration"], [
 ["Fire days / episodes", "22 / 10", "55 / 14"],
 ["Fell 5% before rising 5% (complete windows)", "4 of 10 (40%)", "7 of 13 (54%), plus the live episode (not scored)"],
 ["Base", "36.6%", "36.6%"],
 ["Edge over base", "+3.4 pts", "+17.2 pts"],
 ["p-value (chance of this many hits on an ordinary day)", "0.53", "0.16"],
 ["Fell 10% before rising 5%", "4 of 10 (40%) vs 22.5% base, p 0.17", "6 of 13 (46%) vs 22.5% base, p 0.051"],
 ["Rule: 10 pts or more over base?", "<span class='no'>No</span>", "<span class='ok'>Yes</span>"],
 ["Label", "<b>Context only, no edge shown</b> (grey, no site-wide banner)", "<b>Provisional</b> (kept as a warning)"],
 ["Re-fired vs one-off (fell 5% first)", "3 of 4 (75%) vs 1 of 6 (17%): +58 pts", "5 of 9 (56%) vs 2 of 4 (50%): +5.6 pts"],
 ["Rule: re-fired beats one-off by 10 pts or more?", "<span class='ok'>Yes: 'escalated' badge on re-fire</span> (only 4 re-fired episodes)", "<span class='no'>No: no badge</span> (+10.0 pts if the live episode were counted)"],
], "sum"))
H.append("<p class='note'>Caveats. G1's label is borderline on data timing: if the HY spread is lagged one day (FRED posts it the next morning), G1 has 12 episodes, 6 hits (50%), +13.4 pts and would be 'provisional'; G2 does not change. G1 does beat the base on the 10% measure (40% vs 22.5%) but your rule is set on the 5% measure. If the live G2 episode were counted, G2 would be 8 of 14 (57%), +20.5 pts, p 0.096; the label is the same.</p>")

# ---------- 3 test 2
H.append("<div class='sec'></div><h2>3. Test 2: G card states</h2>")
H.append("<p>The lifecycle was run day by day as written: ACTIVE on the trigger day; CONFIRMED when SPX closes 5% below the trigger close before 5% above; FAILED when it closes 5% above first; ACTIVE and CONFIRMED end 3 months after the last fire; Recently Resolved for 4 weeks. A fire while a card is lit joins that card, so there are fewer cards than episodes.</p>")
H.append(tbl(["", "G1", "G2"], [
 ["Cards (finished)", "8 (8)", "11 (10, plus 1 still lit)"],
 ["CONFIRMED", "3 (38%)", "5 (50%)"],
 ["FAILED", "5 (62%)", "4 (40%)"],
 ["Expired after 3 months with no 5% move", "0", "1 (10%)"],
 ["Days lit: median / average / longest", "63 / 68 / 147", "101 / 105 / 187"],
 ["Days from trigger to CONFIRMED (median)", "51", "23"],
 ["Share of trading days since 2007: ACTIVE / CONFIRMED / Recently Resolved / off", "4.4% / 3.2% / 3.2% / 89.2%", "7.5% / 7.7% / 3.8% / 81.0%"],
 ["Re-fires while lit (total)", "8", "21"],
], "sum"))
H.append("<div class='box'><b>Conflict for you to decide.</b> Your rule: switch only if another setting raises the CONFIRMED share by 10 pts or more with <b>at least 8 episodes</b> (30 Nov). Your 7 Nov rule says fewer than 8 is not a fail and 3 is enough. For G1 nothing passes under either. For G2 the two readings pick different settings:<br>"
 "Under 30 Nov (at least 8): <b>3% / 3 months</b> (64%, +13.6 pts, 11 cards); also 3%/2m and 5%/6m.<br>"
 "Under 7 Nov (at least 3): <b>7% / 6 months</b> (83%, +33.3 pts, 6 cards, low-n).<br>"
 "We change a setting only when both readings agree, so <b>the default 5% / 3 months / 4 weeks is kept pending your choice</b>. A wider window lifts the confirmed share on every day, not only G days: a card started on every trading day confirms 32% of the time at 5%/3m.</div>")
H.append("<h3>Lifecycle grid (CONFIRMED share of finished cards; default 5% / 3 months)</h3>")
grid = rd("g/results/g_lifecycle_grid.csv")
H.append("@@GRID@@")

# ---------- 4 test 3
H.append("<div class='sec'></div><h2>4. Test 3: the 2 Nov G2 fire</h2>")
H.append(tbl(["Check", "Finding"], [
 ["Live rule on 2 Nov", "Old G only (VXTS &lt; 1.0, HY 4w +30 bps, VIX at most 20). The 2 Nov nightly shows one G row, INACTIVE. <b>Your understanding is confirmed.</b>"],
 ["VXTS that day", "1.046 in the 2 Nov nightly, as you said, so the old G's VXTS leg failed. HY 4w +32 and VIX 19.96 met."],
 ["Would G2 have fired on those numbers?", "Yes: VXTS 1.046 below 1.05, HY 13w +59, VIX 19.96."],
 ["26 Nov nightly", "Only the old G row (INACTIVE: VXTS 0.929, HY 4w +58, VIX 28.29). No G1/G2 fields. <b>Confirmed.</b> The 2 Dec file is the same."],
 ["<b>Correction</b>", "Until 27 Nov the nightly ran at 18:01 UTC, which is 1:01 PM New York, so its '2 Nov' values were mid-session. The official 2 Nov close is <b>VIX 21.15</b>, VXTS 1.021. <b>On official closes G2 did not fire on 2 Nov</b> (VIX above 20). Since 30 Nov the run is 4:31 PM ET and uses closes."],
 ["G2 episode on closes", "First fire <b>16 Oct 2026</b> (VXTS 1.026, HY 13w +50, VIX 19.99), last fire <b>9 Nov 2026</b> (VXTS 1.047, HY 13w +64, VIX 19.92): one episode, 16 Oct to 9 Nov, covering 2 Nov. 16 Oct is before the first saved nightly (26 Oct). The 9 Nov nightly also missed it (mid-session VIX 20.30)."],
 ["Proposed for G2 history", "First fire 16 Oct 2026, last fire 9 Nov 2026, note: '2 Nov also met G2 on the 1 PM reading (VIX 19.96); the close was 21.15.'"],
], "sum"))
H.append("<h3>G1 and G2 today (2 Dec close)</h3>")
H.append(tbl(["", "State", "Detail"], [
 ["G1", "<b>Not lit</b>", "VXTS 1.102 (needs below 1.00), HY 4w +11 bps (needs +30), VIX 18.38 (met). Last G1 card was Jan to May 2020."],
 ["G2", "<b>CONFIRMED</b>", "Lit since 16 Oct 2026, trigger close 7,659.44; re-fired 9 Nov (clock reset). Confirmed 19 Nov when SPX closed below 7,276.47 (-5%). Largest fall so far -9.8% (6,910.39 on 20 Nov). SPX now 7,401.26, -3.4% vs trigger. Stays lit until <b>9 Feb 2027</b> unless it fires again. Legs today: VXTS 1.102 (not met), HY 13w +85 bps (met), VIX 18.38 (met). If the trigger were taken as 2 Nov (close 7,541.40) it would still be CONFIRMED."],
], "sum"))

# ---------- 5 tests 4,5,6
H.append("<div class='sec'></div><h2>5. Tests 4, 5 and 6</h2>")
H.append("<h3>Test 4: CFTC in B</h3>")
H.append("<p><b>Definition mismatch.</b> Your email and the live detector describe different B rules:</p>")
H.append(tbl(["Leg", "Your 30 Nov text", "Live detector today"], [
 ["VIX", "28 or more, and 80th percentile or more", "<b>25</b> or more, and 80th percentile or more"],
 ["HY", "400 bps <b>OR</b> 80th percentile or more", "400 bps <b>AND</b> 80th percentile or more"],
 ["CFTC", "15th percentile or less", "15th percentile or less (net/OI, 3-year rank)"],
], "sum"))
H.append("<p>Sample 12 Jun 2009 to 2 Dec 2026 (CFTC 3-year rank starts then). Base = SPX up at 3M on every trading day = 75.4%.</p>")
H.append(tbl(["Variant", "Fire days", "Episodes (matured)", "SPX up at 3M", "Edge vs base", "p"], [
 ["Your B, with CFTC (as is)", "65", "7", "7 of 7 (100%)", "+24.6 pts", "0.14"],
 ["<b>Your B, without CFTC</b>", "206", "12 (11)", "9 of 11 (82%)", "<b>+6.4 pts</b>", "0.47"],
 ["Live-detector B, with CFTC", "62", "4", "4 of 4 (100%)", "+24.6 pts", "0.32"],
 ["<b>Live-detector B, without CFTC</b>", "178", "8", "7 of 8 (87.5%)", "<b>+12.1 pts</b>", "0.38"],
 ["Context, 1997 on: your B without CFTC", "", "26", "69.2% vs 68.2%", "+1.0 pts", "0.55"],
 ["Context, 1997 on: live B without CFTC", "", "20", "60.0% vs 68.2%", "-8.2 pts", "0.85"],
], "sum"))
H.append("<div class='box'><b>Rule outcome.</b> Your definition: only +6.4 pts, fails the 10-point bar under both the 8-episode and the 3-episode readings, so <b>B is kept as is</b> (CFTC stays a gate). The live-detector definition passes (8 episodes, +12.1 pts) and would drop CFTC to a side flag. The answer depends on which B you mean: <b>please say which</b>; we kept B as is meanwhile.</div>")
H.append("<h3>Episodes the CFTC leg adds and removes (your definition, B without CFTC)</h3>")
H.append(tbl(["No-CFTC first fire", "Last fire", "VIX", "HY bps", "CFTC rank on first day", "SPX 3M", "CFTC leg effect", "With-CFTC first fire (SPX 3M)"], [
 ["2010-05-07","2010-06-07","41.0","647","5.7","+1.0%","kept, same date","2010-05-07 (+1.0%)"],
 ["2011-08-08","2011-11-09","48.0","684","50.3","+12.0%","later entry","2011-09-09 (+6.9%)"],
 ["2015-08-21","2015-09-01","28.0","586","42.0","+5.6%","<b>removed</b>",""],
 ["2016-02-11","2016-02-11","28.1","887","21.7","+12.9%","<b>removed</b>",""],
 ["2018-12-20","2018-12-28","28.4","511","99.4","+13.4%","<b>removed</b>",""],
 ["2020-02-27","2020-07-16","39.2","462","24.8","+1.7%","later entry","2020-05-22 (+15.0%)"],
 ["2020-09-03","2020-11-04","33.6","504","3.8","+6.1%","kept; plus a second episode","2020-09-03 (+6.1%); 2020-10-19 (+12.4%)"],
 ["2022-03-07","2022-03-15","36.5","401","91.1","-1.9%","<b>removed</b>",""],
 ["2022-05-02","2022-06-30","32.3","405","91.1","-1.5%","later entry","2022-06-13 (+4.9%)"],
 ["2022-09-23","2022-10-24","29.9","512","6.4","+3.5%","kept, same date","2022-09-23 (+3.5%)"],
 ["2025-04-03","2025-04-21","30.0","401","84.1","+15.4%","<b>removed</b>",""],
 ["2026-11-05","2026-11-25","28.2","348","19.7","not matured","<b>removed</b>",""],
], "sum"))
H.append("<p class='note'>The CFTC leg removes 5 of 11 matured episodes; 4 of those 5 were up at 3M (+5.6%, +12.9%, +13.4%, +15.4%), only Mar 2022 was down (-1.9%). It can only remove fire days, so its 'adds' are later entries. Under your wording, B without CFTC fired on 5 Nov 2026 and on 19 to 25 Nov; with CFTC it did not (leg read 19.7, 66.9, 94.9). The live-detector B did not fire (HY below 400 bps).</p>")

H.append("<div class='sec'></div><h3>Test 5: CFTC in E (CAPE 32 or more, NFCI not tight, CFTC 85th or more; graded SPX down at 12M)</h3>")
H.append(tbl(["Variant", "Sample", "Episodes (12M matured)", "SPX down at 12M", "Base", "Average 12M return", "Base average"], [
 ["E with CFTC 85 or more", "2009-06 on", "7 (5)", "2 of 5 (40%)", "12.9%", "+2.8%", "+13.0%"],
 ["E without CFTC", "2007 on", "4 (4)", "0 of 4 (0%)", "20.5%", "+15.8%", "+10.2%"],
 ["E without CFTC", "1997 on", "7 (7)", "0 of 7 (0%)", "22.4%", "+17.8%", "+9.0%"],
], "sum"))
H.append(tbl(["Period (average 12M SPX return from first fire)", "With CFTC", "Without CFTC", "With minus without"], [
 ["2007-16", "no episodes", "no episodes", "cannot be measured"],
 ["2017-26", "+2.8% (5 matured of 7)", "+15.8% (4 of 4)", "<b>-13.1 pts</b>"],
], "sum"))
H.append("<div class='box'><b>Rule outcome.</b> The CFTC leg lowers the 2017-26 average by 13.1 pts, but in 2007-16 E never fires with or without CFTC (CAPE was never 32 or more; the highest was 27.9). The 'both periods' condition cannot be met, so read literally the rule gives <b>flag only</b>, which we applied. Please note the rule probably did not foresee an empty half. Without the CFTC gate, E (CAPE + NFCI) has been on for 711 of the 733 trading days since January 2024 as one continuous episode, so it would be lit almost all the time; the CFTC gate is what makes E dated episodes. With the gate, E has been firing since 20 Nov 2026 (CFTC 94.9th, CAPE 38.2, NFCI 50th percentile, 4-week change +0.05).</div>")
H.append("<h3>What the CFTC leg adds and removes in E</h3>")
H.append(tbl(["E without CFTC: first fire", "Last fire", "Days on", "CFTC rank on first day", "With-CFTC episodes inside it", "SPX 12M from no-CFTC start"], [
 ["2017-12-01","2018-03-01","61","93.6","2017-12-01 (same)","+5.6%"],
 ["2018-08-03","2018-10-04","44","89.2","2018-08-03 (same)","+1.5%"],
 ["2020-11-06","2022-05-05","351","37.6","<b>2021-09-17</b> (12M -12.0%), <b>2022-04-29</b> (-0.3%)","+34.0%"],
 ["2024-02-02","2026-12-02 (still on)","711","20.4","<b>2025-03-14</b> (+19.1%), <b>2026-04-06</b> (not matured; +17.6% at 6M), <b>2026-11-20</b> (live now)","+22.2%"],
], "sum"))
H.append("<p class='note'>The CFTC leg removes no no-CFTC episode; it replaces the two long runs with later entries. The two graded episodes that rose are 2025-03-14 (+19.1%) and 2017-12-01 (+5.6%).</p>")

H.append("<div class='sec'></div><h3>Test 6: VXTS card gates (VIX3M / VIX, 3 Jan 2007 to 2 Dec 2026, 5,011 days)</h3>")
H.append("<p>Episodes use the 4-week rule, graded from the first day; 1M = 21 trading days, 3M = 63. Base: SPX down at 1M on 34.7% of days, up at 3M on 71.6%, down at 3M on 28.4%. Full-history percentiles: 85th = <b>1.206</b>, 95th = <b>1.254</b> (median 1.116, 15th 1.016, 5th 0.956).</p>")
H.append(tbl(["Gate", "Episodes", "SPX down at 1M", "SPX up at 3M (inverted) / down at 3M (steep)", "Passes (8+ episodes, 10+ pts)?"], [
 ["1.00 or lower","46","24% vs 35% (-10.2 pts)","69% vs 72% (-2.7 pts)","no"],
 ["0.95 or lower","29","29% vs 35% (-6.1 pts)","71% vs 72% (-0.1 pts)","no"],
 ["0.90 or lower","18","24% vs 35% (-11.2 pts)","65% vs 72% (-6.9 pts)","no"],
 ["<b>0.85 or lower</b>","<b>8</b>","<b>50% vs 35% (+15.3 pts, p 0.29)</b>","75% vs 72% (+3.4 pts)","<span class='ok'>yes, on 1M down</span>"],
 ["1.206 or higher (85th)","34","44% vs 35% (+9.4 pts, p 0.16)","32% vs 28% (+3.9 pts)","no"],
 ["1.254 or higher (95th)","25","32% vs 35% (-2.7 pts)","36% vs 28% (+7.6 pts)","no"],
 ["Reference 1.10 or higher","15","27% vs 35%","27% vs 28%","no"],
 ["Reference 1.20 or higher","35","46% vs 35% (+11.0 pts, p 0.12)","29% vs 28%","yes, but not a tested level"],
], "sum"))
H.append("<p>The 8 episodes at 0.85 or lower: Sep 2008, May 2010, Aug 2011, Aug 2015, Feb 2018, Dec 2018, Feb 2020, Apr 2025. The results are the same under the 8-episode and the 3-episode readings.</p>")
H.append(tbl(["Gate", "Outcome", "Card wording"], [
 ["Inverted 0.95 (RARE)", "Kept", "'context, no edge'"],
 ["Inverted 0.85 (EXTREME)", "Kept", "'short-term pain, no 3M rebound edge. Provisional (8 episodes, 50% vs 35% base)'. Your example '3M rebound' is not supported at any level."],
 ["Steep 1.10 (RARE) / 1.20 (EXTREME)", "Kept, colour only", "'context, no edge' (neither the 85th nor the 95th percentile passes)"],
], "sum"))
H.append("<p class='note'>Fragile: the 0.85 pass rests on exactly 8 episodes with p 0.29; at 0.81 to 0.83 the edge is +2.8 pts and at 0.87 it is +5.3 pts. The 1.20 reference clears by 1 pt while the 85th percentile (1.206) misses by 0.6 pts; 1.21 gives +8.6 and 1.22 gives -10.7.</p>")

# ---------- 6 D lists
H.append("<div class='sec'></div><h2>6. D lists (outstanding item 1)</h2>")
H.append("<p><b>Recommended D:</b> 2 of 3 from {VXTS 1.18 or more, CFTC 95 or more, VIX 15 or less}, plus SPX within 2% of its 52-week high. <b>D-confirmed:</b> all 3 of {VXTS 1.10 or more, CFTC 95 or more, VIX 18 or less}. CFTC is the 3-year net/OI rank, public at the week's close. Sample from 12 Jun 2009; returns from first fire; graded on SPX down at 1M.</p>")
H.append("<h3>D-confirmed: 11 episodes (98 fire days), SPX down at 1M in 7 of 11 (64%) vs 32% base, p 0.032</h3>")
H.append(d_table("bed_cards/results/outstanding1_D_confirmed_episodes.csv", False))
H.append("<p>Recommended D was active on the first day of <b>7 of 11</b> D-confirmed episodes, and on at least one day inside <b>8 of 11</b> (6 of 11 on 16 Nov; the change comes from the CFTC measure). The 4 'no' cases: Dec 2015, Mar 2018 and Mar 2025 are second-leg fires with SPX already more than 2% off its high (all down at 1M); Dec 2014 fired at the highs but only the CFTC leg met D's stricter cuts (VIX 16.5 above 15, VXTS 1.12 below 1.18).</p>")
H.append("<div class='sec'></div><h3>Recommended D: 27 episodes (684 fire days), SPX down at 1M in 15 of 27 (56%) vs 32% base, p 0.011</h3>")
H.append("<p>CFTC is a leg on the first fire in only 1 of 27 episodes (Dec 2021); in practice D is 'steep curve + low VIX at the highs'. <b>Today (2 Dec):</b> VXTS 1.10, VIX 18.4, CFTC 95.5, SPX 2.6% below its 52-week high. Neither card fires: D-confirmed misses only on VIX (18.4 vs 18 or less); recommended D needs SPX within 2% of its high and either VXTS 1.18 or more or VIX 15 or less.</p>")
H.append(d_table("bed_cards/results/outstanding1_D_recommended_episodes.csv", True))

# ---------- 7 per-card
H.append("<div class='sec'></div><h2>7. Per-card statistics (decisions 9 and 10)</h2>")
H.append("<p>Each card is graded on its own horizon, and its base is the same measure on every trading day of its own sample. Only matured episodes are counted. p is the chance of at least this many hits if the card were no better than an ordinary day (one-sided binomial).</p>")
H.append(tbl(["Card", "Measure", "Sample from", "Episodes", "Hits", "Hit rate", "Own base", "p", "Low-n (under 8)", "Card text"], [
 ["A BRAVE","SPX up at 6M","2007-01-05","13","11","85%","74%","0.30","","Provisional (13 episodes, 85% vs 74% base)"],
 ["A FEARFUL","SPX down at 6M","2007-01-05","15","4","27%","26%","0.58","","Provisional (15 episodes, 27% vs 26% base)"],
 ["B (as is, your definition)","SPX up at 3M","2009-06-12","7","7","100%","75%","0.14","yes","Provisional (7 episodes, 100% vs 75% base)"],
 ["C (2 of 3 legs)","SPX down at 6M","2003-01-31","55","14","25%","24%","0.43","","Provisional (55 episodes, 25% vs 24% base)"],
 ["<b>D</b>","SPX down at 1M","2009-06-12","27","15","56%","32%","<b>0.011</b>","","Provisional (27 episodes, 56% vs 32% base)"],
 ["<b>D-confirmed</b>","SPX down at 1M","2009-06-12","11","7","64%","32%","<b>0.032</b>","","Provisional (11 episodes, 64% vs 32% base)"],
 ["E (CFTC as flag: CAPE + NFCI)","SPX down at 12M","1997-01-02","7","0","0%","22%","1.00","yes","Provisional (7 episodes, 0% vs 22% base)"],
 ["<i>E with CFTC gate (reference)</i>","SPX down at 12M","2009-06-12","5","2","40%","13%","0.13","yes","Provisional (5 episodes, 40% vs 13% base)"],
 ["F (public-at-close rule)","SPX up at 6M","2009","9","8","89%","79%","0.41","","Provisional (9 episodes, 89% vs 79% base)"],
 ["<b>G1</b>","Fell 5% before up 5% within 12M","2007-01-03","10","4","40%","36.6%","0.53","","Context only, no edge shown (4 of 10, 40% vs 36.6% base)"],
 ["<b>G2</b>","same","2007-01-03","13 (+1 live)","7","54%","36.6%","0.16","","Provisional (7 of 13, 54% vs 36.6% base; +1 live episode)"],
], "sum"))
H.append("<p class='note'>G1 and G2 use the final figures from the G study (base 36.6%, 13 complete G2 episodes); the card-stats table in the cards study gave G1 40% vs 38% (p 0.58) and G2 8 of 14 (57%) vs 38% (p 0.12) because it counted the live episode; the G study is authoritative. F is from the vxts/COT study; the cards study agrees (9 episodes, 89% vs 79%, p 0.42).</p>")
H.append("<ul><li><b>D and D-confirmed</b> are the only cards whose edge is unlikely to be luck (p below 0.05). Your 16 Nov wording is reproduced exactly.</li><li><b>A BRAVE, B and F</b> are bullish cards in a market that rises most of the time: they beat base by 10 to 25 pts, none significant on its own.</li><li><b>A FEARFUL and C</b> show no edge. C is graded on 2 of 3 legs only: the CPI-surprise consensus exists for just 12 prints (from 2024).</li><li><b>E</b> depends on test 5: as CAPE + NFCI it has never been followed by a lower SPX 12M later (0 of 7); with the CFTC gate 2 of 5 against a 13% base.</li></ul>")

# ---------- 8 COT
H.append("<div class='sec'></div><h2>8. COT public at the close (decision 6)</h2>")
H.append("<p><b>Now live.</b> Before this change every CFTC reading used the report by its Tuesday position date, with no release-date filter. The nightly picked the right report on normal Fridays, but went wrong on market-holiday Fridays on which CFTC still publishes (for example Good Friday 3 Apr 2026) and in every backfill or replay. All stored readings and past fires are now rebuilt on the public-at-close rule.</p>")
H.append(tbl(["Item", "Finding"], [
 ["Stored readings affected", "<b>159</b> CFTC rows used a report not yet public: 77 Fridays in holiday-delayed weeks and 82 midweek rows."],
 ["Release model", "CFTC publishes Friday 15:30 ET, before the 16:00 close, so a Friday release counts as public at that week's close. A federal holiday on Wednesday, Thursday or Friday of the release week moves it to the next business day. The model reproduces all 52 published 2026 release dates with 0 mismatches. Not modelled: shutdown catch-up dates (2013, 2018-19, 2025); no F reclaim week falls in those windows."],
 ["F episodes tested", "17 reclaim weeks (SPX back above its 50-week average with a weekly gain of 3% or more)."],
 ["<b>Added by the rule</b>", "<b>3 Apr 2026.</b> That week's last close was Thu 2 Apr (Good Friday). The 31 Mar report was released after the close, so the public one is 24 Mar, 3-year rank 30.1, under the 50 ceiling, so F fires. SPX +13.7% at 3M and +17.3% at 6M. April 2026 comes back as an episode with 26 weekly ACTIVE rows to 25 Sep 2026."],
 ["Removed by the rule", "None."],
 ["Changes that do not change a decision", "12 Nov 2012: rank 76.4 becomes 89.7, no fire either way. 3 Jul 2020: 1.3 becomes 0.6, fires either way. 27 Nov 2026: 95.5 becomes 94.9, no fire either way: <b>F is not firing now</b>."],
 ["Separate gap (not caused by the rule)", "The stored F history starts 23 Jul 2010 and misses the 17 Jul 2009 episode (stored rank 47.1, which passes). It should be added in the replay."],
], "sum"))
H.append(tbl(["F, SPX up at 6M", "Episodes", "Hit rate", "Base", "Edge", "p"], [
 ["Old stored table", "7", "6 of 7 = 86%", "79%", "+7.2 pts", "0.54"],
 ["<b>Public-at-close rule (2009-2026)</b>", "<b>9</b>", "<b>8 of 9 = 89%</b>", "<b>79%</b>", "<b>+9.9 pts</b>", "<b>0.41</b>"],
 ["Public rule, from 2010 (stored span)", "8", "7 of 8 = 88%", "80%", "+7.5 pts", "0.50"],
], "sum"))
H.append("<p>At 3M under the rule: 8 of 9 = 89% vs 75% base (+13.7 pts); the only miss is 20 Nov 2015. Suggested card text: <i>Provisional (9 episodes, 89% vs 79% base)</i>.</p>")

# ---------- 9 checks
H.append("<div class='sec'></div><h2>9. Checks</h2>")
H.append("<h3>A. CFTC reading on 26 Nov (-225,274)</h3>")
H.append("<p><b>Answer.</b> The '95th' next to -225,274 is the 3-year rank of net/OI, <b>94.87 rounded to 95</b>. The tier uses the unrounded number, so it was <b>RARE</b> (EXTREME needs 95.00). The next report (24 Nov, released Fri 27 Nov) ranked <b>95.51</b> and the tier became <b>EXTREME on 30 Nov</b>. The move from 27 Oct to 17 Nov is <b>real positioning, not a unit or data issue</b>: net short shrank 44% in three weeks (-399,879 to -225,274) while open interest rose 7.6% (1.979M to 2.130M); a contract redefinition would scale both together. The raw-net rank agrees (95.5). All series use restated E-mini-equivalent units, so there is no seam.</p>")
H.append(tbl(["Report (Tue)", "Public (Fri)", "Fast Money net", "Open interest", "Net/OI", "3y rank of net/OI (decides)", "Full-history rank (context)", "3y rank, raw net"], [
 ["6 Oct","9 Oct","-415,910","1,949,777","-21.33%","10.2","2.5","19.1"],
 ["13 Oct","16 Oct","-410,518","1,948,056","-21.07%","12.1","2.8","22.3"],
 ["20 Oct","23 Oct","-372,870","1,954,969","-19.07%","26.8","6.0","35.0"],
 ["27 Oct","<b>30 Oct</b>","-399,879","1,978,590","-20.21%","19.7","4.5","26.8"],
 ["3 Nov","6 Nov","-366,870","2,013,852","-18.22%","34.4","8.0","38.2"],
 ["10 Nov","13 Nov","-294,691","2,048,000","-14.39%","66.9","19.9","75.2"],
 ["<b>17 Nov</b>","<b>20 Nov</b>","<b>-225,274</b>","2,129,804","<b>-10.58%</b>","<b>94.90</b> (stored 94.87)","44.8","95.54"],
 ["24 Nov","27 Nov","-216,622","2,213,110","-9.79%","<b>95.54</b> (stored 95.51)","50.7","95.54"],
], "sum"))
H.append("<p class='note'>Rank = share of readings at or below the current one, 0 to 100; 3-year window = 157 weekly readings. 95th percentile means 'less net short than 95% of the last 3 years' (about -10.4%); every reading in the window is net short, so this is not a net-long reading. Full-history rank is only 45 to 51, which is why it is context only. Recomputed ranks differ from the stored ones in the second decimal (window edge); same conclusion. One open-interest outlier on 15 Sep (2.48M, roll week) is outside the Oct to Nov window.</p>")
H.append("<div class='box'><b>Found while checking.</b> 62 of 151 stored CFTC rows from 16 Jun to 30 Oct 2026 show a net/OI from a report not yet public. This is why you saw -399,879 at the 20th percentile on 27 Oct: that report was public only on 30 Oct (the public report on 27 Oct was 20 Oct, -372,870). From 2 Nov the rows are consistent. This is your decision 6.</div>")
H.append("<h3>B. CAPE percentile</h3>")
H.append("<p><b>Window used: full history</b> (since 1881). The stored 26 Nov value of 97.7 is the full-history rank (the 3-year rank is 64.9). Only the alert label said '3yr'; it was hard-coded and now reads the window from the config.</p>")
H.append(tbl(["Distribution CAPE is ranked on (Jan 1881 to 23 Nov 2026, 1,752 monthly points)", "Value"], [
 ["Mean", "17.83"],["Standard deviation (sample)", "7.67"],["50th percentile (median)", "16.63"],["2nd percentile", "6.36"],
 ["5th / 95th percentile", "7.96 / 33.18"],["Current CAPE (23 Nov, multpl)", "38.21"],["Current percentile, full history", "<b>97.7th</b>"],["Same value on a 3-year window", "64.9th"],
], "sum"))
H.append("<h3>C. CAPE Excel (sent as a separate attachment)</h3>")
H.append("<p>The workbook has one sheet side by side (month, multpl CAPE, Shiller CAPE, gap, gap %) and a summary sheet. Overlap Jan 1881 to Nov 2026, 1,751 months: mean gap -0.0002, mean absolute gap 0.005, largest 0.48 (Oct 2026), correlation 0.999996; no month differs by 1 point. The Oct and Nov 2026 gaps (+0.48, +0.45) come from multpl using a newer price than Shiller's file (a 12 Nov price). <b>Wording point:</b> we hold no true daily multpl history, only one value per month plus a live estimate, so the comparison is monthly; the one intra-month point is 23 Nov = 38.21 vs Shiller Nov 39.37. The Shiller file is from shillerdata.com (the older Yale link ends Sep 2023).</p>")
H.append("<h3>D. WTI FRED spot</h3>")
H.append(tbl(["Item", "Finding"], [
 ["Live on 8514", "From the nightly of <b>4 Nov 2026</b>: first stored row with source 'FRED: DCOILWTICO (WTI spot, Cushing)' is 4 Nov (3 Nov was the last futures row)."],
 ["Caveat", "FRED publishes with a lag (the 2 Dec row uses the 1 Dec print); it falls back if FRED is stale for more than 7 days."],
], "sum"))
H.append("<h3>E. Report timing</h3>")
H.append(tbl(["Job (server clock UTC; IST = UTC + 5:30)", "Cron (UTC)", "ET (winter)", "IST"], [
 ["Nightly macro report, emails PDF + tier alerts", "21:30 Mon to Fri", "16:30", "03:00 next morning"],
 ["Emission vectors", "21:45", "16:45", "03:15"],
 ["Claude and signals emails chain (core)", "22:00 every day", "17:00", "03:30 start"],
], "sum"))
H.append(tbl(["Trading day", "Macro report (UTC / IST)", "Claude and signals emails done (UTC / IST)", "Gap"], [
 ["24 Nov","18:01 / 23:31","25 Nov 01:53 / 07:23","7.9 h"],
 ["25 Nov","18:02 / 23:32","25 Nov 23:27 / 04:57 (26 Nov)","5.4 h"],
 ["26 Nov","18:01 / 23:31","27 Nov 02:54 / 08:24","8.9 h"],
 ["27 Nov","18:01 / 23:31","28 Nov 02:51 / 08:21","8.8 h"],
 ["30 Nov","21:31 / 03:01","1 Dec 06:36 / 12:06 (regenerated by hand)","9.1 h"],
 ["1 Dec","21:31 / 03:01","2 Dec 02:31 / 08:01","5.0 h"],
 ["2 Dec","21:31 / 03:01","3 Dec 02:27 / 07:57","4.9 h"],
], "sum"))
H.append("<ul><li><b>Expect the nightly macro report at about 03:00 to 03:05 IST</b> (21:31 UTC), three of three runs since 30 Nov. 16:30 ET holds only in winter.</li><li><b>Why the Claude report is later:</b> it is the last stage of a separate chain that starts 22:00 UTC (03:30 IST): it builds and sends the All Signals, New Signals, Outstanding and Portfolio Risk emails, then calls Claude (about 8 to 10 minutes), then sends. The chain takes about 4.5 to 5 hours normally, landing around 07:30 to 08:30 IST. The 9-hour gap was real before the move; with the macro at 03:01 IST the normal gap is now about 5 hours. Stage timings are not logged, so the split is an estimate.</li><li><b>Reliability:</b> macro is reliable (on the minute except 4 and 5 Nov, manual re-runs). The Claude chain is not reliable to the hour: finish time ranged 23:27 to 06:36 UTC over 7 nights, one night needed a manual regeneration (30 Nov), and one earlier night logged a Claude API error and sent no Claude report.</li><li><b>Daylight saving:</b> the cron is in UTC, so IST stays 03:00 but ET drifts: from 14 Mar 2027 21:30 UTC is 17:30 ET. To keep 16:30 ET in summer the cron must move to 20:30 UTC (02:00 IST).</li></ul>")
H.append("<h3>F. PPI</h3>")
H.append("<p><b>Now added.</b> PPI final demand (PPIFIS) is ingested from FRED with its release dates (201 monthly prints). The Friday C step now runs the PPI check on the actual month-on-month change and says 'PPI actual only, no consensus'. Two recent release dates (13 and 15 Nov) are estimated until FRED's calendar confirms them. Without a consensus the step can only use the sign of the month-on-month change, not the surprise; a consensus source is the one open point.</p>")

# ---------- 10 what is live (check 2)
H.append("<div class='sec'></div><h2>10. What is live on 8514 (check 2)</h2>")
H.append("<p>Everything adopted from your email is live on 8514. The tables below list each item and its state.</p>")
H.append(tbl(["Your item", "On 8514"], [
 ["Decision 1: NFCI file-09 tiers, A's NFCI vote, E's 'not tight' leg", "<span class='ok'>Live</span>"],
 ["Decision 2: CFTC Fast Money net/OI, 3y rank decides, full-history rank beside it; card shows net, OI, net/OI %, both ranks", "<span class='ok'>Live</span>. Tier uses the unrounded rank; display one decimal (e.g. 92.4th)"],
 ["Decision 3: WTI FRED spot", "<span class='ok'>Live</span>"],
 ["Decision 4: Recommended D and D-confirmed, two provisional cards with your 16 Nov wording", "<span class='ok'>Live</span>"],
 ["Decision 5: G1 and G2, checked daily, both shown if both fire", "<span class='ok'>Live</span>. G1 grey 'context only, no edge shown' (test 1); G2 provisional"],
 ["Decision 6: F on the COT report public at the week's close, past fires re-derived", "<span class='ok'>Live</span> (159 stored readings rebuilt; F gains 3 Apr 2026)"],
 ["Decision 7: B leads when it fires", "<span class='ok'>Live</span>"],
 ["Decision 8: A+ early-warning card", "<span class='ok'>Live</span> (card and brief only, never in ranking or sizing)"],
 ["Decisions 9 and 10: every card shows episodes, hit rate, its own base and horizon, with the p-value", "<span class='ok'>Live</span>"],
 ["Check 1: HIGH / LOW labels (INVERTED / STEEP for VXTS) instead of UP / DOWN", "<span class='ok'>Live</span> on the page, alerts and nightly report text"],
 ["Check 1: CAPE on full history", "<span class='ok'>Was already full history</span>; only the alert label said 3yr, fixed"],
 ["VIX and VXTS: last close and intraday side by side with times, more extreme highlighted", "<span class='ok'>Live</span> on the macro page"],
 ["Intraday flash (VIX &gt; 25 or VXTS &lt; 0.95): banner on the macro page", "<span class='ok'>Live</span> (shows when the page reads intraday past a gate)"],
 ["Intraday flash: alert email", "<span class='warn'>Built</span>; the 15-minute scan that sends it is being switched on next"],
], "sum"))
H.append("<h3>G1 / G2 lifecycle and where it shows</h3>")
H.append(tbl(["Surface", "On 8514"], [
 ["States ACTIVE / CONFIRMED / FAILED / Recently Resolved, 5% / 3 months / 4 weeks, re-fire resets the clock and counts", "<span class='ok'>Live</span>, stored nightly; history graded to 12 months"],
 ["Macro page: G1/G2 chip on Overview while live; Combo Tracker card (state, trigger date and days, SPX vs trigger, distance to +5% / -5%, legs vs gates, re-fire count, provisional text, episode table)", "<span class='ok'>Live</span>"],
 ["Site-wide banner, only on a fire, re-fire, state change or expiry day, one line to the macro page; never for a 'context only' card", "<span class='ok'>Live</span>"],
 ["Nightly report: one line per ACTIVE or CONFIRMED G in the active-items section", "<span class='ok'>Live</span>"],
 ["Alert email on fire, re-fire, state change and expiry", "<span class='ok'>Live</span>"],
 ["Claude, New Signals, Outstanding and Portfolio Risk emails carry a macro watch block (what is on watch, live, and until when)", "<span class=\'warn\'>Built and tested</span>; goes into these four emails next"],
 ["Chatbot, reactive: is G1/G2 live, since when, state; SPX since the trigger; past episodes", "<span class='ok'>Live</span>"],
 ["Chatbot, proactive: pop-up advisory in the AI Analyst on a G event", "<span class='ok'>Live</span> (no G event since, so not seen firing yet)"],
 ["runic_output JSON: state, variant, first and last trigger, SPX at trigger, SPX vs trigger %, re-fire count, expiry", "<span class='ok'>Live</span>. How the C++ model reads them is not yet agreed with Ahil"],
], "sum"))
H.append("<h3>Your understanding of the gates: confirmed, with one difference (B)</h3>")
H.append(tbl(["Where", "Your gate", "Live on 8514", "Same?"], [
 ["CFTC card", "RARE &le; 15th or &ge; 85th; EXTREME &le; 5th or &ge; 95th (3y rank of net/OI)", "Same", "<span class='ok'>yes</span>"],
 ["B", "CFTC &le; 15th", "CFTC &le; 15th, but VIX &ge; 25 and HY &ge; 400 bps (both needed), not VIX &ge; 28 and the 80th percentile with OR", "<span class='warn'>CFTC yes; VIX/HY legs differ (see email)</span>"],
 ["E", "CFTC &ge; 85th", "&ge; 85th, now a side flag, not a gate (test 5)", "<span class='ok'>yes, as a flag</span>"],
 ["D and D-confirmed", "CFTC &ge; 95th", "Same", "<span class='ok'>yes</span>"],
 ["F", "CFTC &le; 50th (a ceiling)", "Same", "<span class='ok'>yes</span>"],
 ["VXTS card", "RARE &le; 0.95 or &ge; 1.10; EXTREME &le; 0.85 or &ge; 1.20", "Same (test 6 kept them; 0.85 card reads 'short-term pain, no 3M rebound edge'; steep side colour only)", "<span class='ok'>yes</span>"],
 ["G1 / G2", "VXTS &lt; 1.00 / &lt; 1.05", "Same", "<span class='ok'>yes</span>"],
 ["Recommended D / D-confirmed", "VXTS &ge; 1.18 / &ge; 1.10", "Same", "<span class='ok'>yes</span>"],
], "sum"))
H.append("</body></html>")
out = "\n".join(H)

# grid table
gh = ["Signal","Move %","Months","Finished cards","Confirmed","Failed","Expired","CONFIRMED share","Change vs default (pts)","Median days lit","Passes (8+ cards)","Passes (3+ cards, 7 Nov)"]
yy=lambda x: "yes" if x=="True" else "no"
gr = [[r["signal"], r["pct"], r["months"], r["cards_finished"], r["confirmed"], r["failed"], r["expired"], f'{float(r["confirmed_share"])*100:.0f}%', r["confirmed_share_change_pp"], f'{float(r["lit_days_median"]):.0f}', yy(r["passes_8_episode_reading"]), yy(r["passes_3_episode_low_n_reading"])] for r in grid]
out = out.replace("@@GRID@@", tbl(gh, gr, "sum"))
open(os.path.join(HERE, "MindWealth_Macro_Runic_30Nov_results.html"), "w").write(out)
from weasyprint import HTML
HTML(string=out, base_url=HERE).write_pdf(os.path.join(HERE, "MindWealth_Macro_Runic_30Nov_results.pdf"))
