"""One episode rule for every combo statistic (macro_tasks 3a.1 / 3a.2 / 3a.3).

Rohit's 4 Aug rule: consecutive qualifying weeks are one episode, dated at the first fire, and both
week and episode counts are reported. On the 16 Oct call (T366-T368) and in his 20 Oct mail he
asked that repeats sitting close together stop being counted as separate events, and left the
method to our testing.

Tested 0, 4 and 13 weeks of tolerance on the stored fires (``scripts/combo_episode_gap_sensitivity.py``,
``docs/ssi_validation/rohit_15oct_runic/episode_gap_sensitivity.md``). Chosen: **4 weeks** -- a
re-fire within 4 weeks of the last qualifying week joins the episode. 0 weeks leaves leg flicker
as separate events (D 30 episodes from 81 weeks); 13 weeks merges events months apart (F 3,
B 2). Combo F also keeps one episode per 26-week window: a re-fire inside the window is the same
episode (3a.3).

Only firing states count; WATCH rows are not fires (the old raw hit rate counted them). The three
hand-seeded Combo C 'documented_analog' rows (2008-06-16, 2022-06-09, 2025-04-14) are not detector
fires and are excluded until the 2f three-leg replay replaces them.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

GAP_WEEKS = 4
FIRING_STATES = ("ACTIVE", "CONFIRMED", "CONFIRMED_3_OF_3", "ESCALATION_ALERT")
F_WINDOW_WEEKS = 26
# Rohit WhatsApp 7 Nov 2026 00:42 replaces the 15 Oct 3a ">= 8": fewer than 8 never fails a combo or
# level; 3 is enough, shown with its episode (analog) list and a low-n flag below LOW_N_EPISODES.
VALIDATED_MIN_EPISODES = 3
LOW_N_EPISODES = 8
SHOW_MIN_EPISODES = 5       # D6: at least 5 matured episodes before any number is shown

RULE_TEXT = (
    "Episodes: fires within 4 weeks of the previous qualifying week are one episode, dated at the "
    "first fire (Rohit 4 Aug rule; 4-week tolerance chosen from a 0/4/13-week test); a Combo F re-fire "
    "inside its 26-week window is the same episode; WATCH rows are not fires."
)


def collapse(dates: list[pd.Timestamp], gap_weeks: int = GAP_WEEKS, window_weeks: int | None = None) -> list[list[pd.Timestamp]]:
    """Group sorted fire dates into episodes. Weekly rows are at most 10 days apart when consecutive."""
    limit = gap_weeks * 7 + 10
    out: list[list[pd.Timestamp]] = []
    for t in sorted(pd.Timestamp(d) for d in dates):
        if out:
            last, start = out[-1][-1], out[-1][0]
            same = (t - last).days <= limit
            if window_weeks is not None and (t - start).days < window_weeks * 7:
                same = True
            if same:
                out[-1].append(t)
                continue
        out.append([t])
    return out


def combo_fire_rows(letter: str) -> pd.DataFrame:
    from src.macro_intelligence.db.connection import get_connection

    states = ",".join(f"'{s}'" for s in FIRING_STATES)
    with get_connection() as conn:
        rows = conn.execute(
            f"""SELECT cf.date, fr.spx_1w, fr.spx_2w, fr.spx_1m, fr.spx_3m, fr.spx_6m, fr.spx_9m, fr.spx_12m
                FROM combo_fires cf LEFT JOIN forward_returns fr ON cf.combo_id = fr.combo_id
                WHERE cf.runic_combo = ? AND cf.status IN ({states})
                  AND COALESCE(cf.macro_regime, '') NOT LIKE '%documented_analog%'
                ORDER BY cf.date""",
            (letter,),
        ).fetchall()
    df = pd.DataFrame([dict(r) for r in rows])
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df = df.drop_duplicates("date")
    return df


def combo_episodes(letter: str, gap_weeks: int = GAP_WEEKS) -> list[dict[str, Any]]:
    """Dated episode list: first fire, last fire, weeks, and first-fire forward returns."""
    df = combo_fire_rows(letter)
    if df.empty:
        return []
    window = F_WINDOW_WEEKS if letter == "F" else None
    by_date = df.set_index("date")
    eps = []
    for grp in collapse(list(df["date"]), gap_weeks, window):
        first = by_date.loc[grp[0]]
        rec = {"start": grp[0].strftime("%Y-%m-%d"), "end": grp[-1].strftime("%Y-%m-%d"), "fire_rows": len(grp)}
        for h in ("spx_1w", "spx_2w", "spx_1m", "spx_3m", "spx_6m", "spx_9m", "spx_12m"):
            v = first.get(h)
            rec[h] = None if v is None or pd.isna(v) else round(float(v), 2)
        eps.append(rec)
    return eps


def episode_hit_rate(letter: str, horizon: str, bullish: bool, gap_weeks: int = GAP_WEEKS) -> dict[str, Any]:
    """Hit rate on episode first fires with a matured return at ``horizon``."""
    eps = combo_episodes(letter, gap_weeks)
    vals = [e[horizon] for e in eps if e.get(horizon) is not None]
    out: dict[str, Any] = {"n_episodes": len(eps), "n_obs": len(vals), "fire_rows": sum(e["fire_rows"] for e in eps)}
    if vals:
        hits = [v > 0 if bullish else v < 0 for v in vals]
        out.update(hit_rate=sum(hits) / len(vals), avg_return=sum(vals) / len(vals),
                   median_return=float(pd.Series(vals).median()))
    else:
        out.update(hit_rate=None, avg_return=None, median_return=None)
    out["period"] = [eps[0]["start"], eps[-1]["start"]] if eps else None
    return out
