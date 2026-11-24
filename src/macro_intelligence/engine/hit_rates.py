"""Hit rate SQL helpers — raw and regime-adjusted."""

from __future__ import annotations

from typing import Any

from src.macro_intelligence.db.connection import get_connection


def raw_hit_rate(
    runic_combo: str,
    horizon: str = "spx_3m",
    bullish: bool = True,
) -> dict[str, Any]:
    col = horizon
    cmp = ">" if bullish else "<"
    sql = f"""
        SELECT
            CAST(SUM(CASE WHEN fr.{col} {cmp} 0 THEN 1 ELSE 0 END) AS FLOAT) / COUNT(*) AS hit_rate,
            COUNT(*) AS n_obs,
            AVG(fr.{col}) AS avg_return
        FROM combo_fires cf
        JOIN forward_returns fr ON cf.combo_id = fr.combo_id
        WHERE cf.runic_combo = ?
          AND fr.{col} IS NOT NULL
    """
    with get_connection() as conn:
        row = conn.execute(sql, (runic_combo,)).fetchone()
    if not row or row["n_obs"] == 0:
        return {"hit_rate": None, "n_obs": 0, "avg_return": None}
    return {"hit_rate": row["hit_rate"], "n_obs": row["n_obs"], "avg_return": row["avg_return"]}


def regime_adjusted_hit_rate(
    runic_combo: str,
    fed_cycle_like: str = "CUT%",
    horizon: str = "spx_3m",
    bullish: bool = True,
) -> dict[str, Any]:
    col = horizon
    cmp = ">" if bullish else "<"
    sql = f"""
        SELECT
            CAST(SUM(CASE WHEN fr.{col} {cmp} 0 THEN 1 ELSE 0 END) AS FLOAT) / COUNT(*) AS hit_rate,
            COUNT(*) AS n_obs,
            AVG(fr.{col}) AS avg_return
        FROM combo_fires cf
        JOIN forward_returns fr ON cf.combo_id = fr.combo_id
        WHERE cf.runic_combo = ?
          AND fr.{col} IS NOT NULL
          AND json_extract(cf.macro_regime, '$.fed_cycle') LIKE ?
    """
    with get_connection() as conn:
        row = conn.execute(sql, (runic_combo, fed_cycle_like)).fetchone()
    if not row or row["n_obs"] == 0:
        return {"hit_rate": None, "n_obs": 0, "avg_return": None}
    return {"hit_rate": row["hit_rate"], "n_obs": row["n_obs"], "avg_return": row["avg_return"]}


def generic_hit_rate(
    var_ids: tuple[str, ...] | list[str],
    horizon: str = "spx_3m",
    bullish: bool = True,
) -> dict[str, Any]:
    """Hit rate for unnamed combos with matching var set (order-independent)."""
    ids = sorted(set(var_ids))
    col = horizon
    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT cf.var1_id, cf.var2_id, cf.var3_id, fr.{col} AS ret
            FROM combo_fires cf
            JOIN forward_returns fr ON cf.combo_id = fr.combo_id
            WHERE cf.runic_combo IS NULL AND fr.{col} IS NOT NULL
            """
        ).fetchall()
    rets: list[float] = []
    for r in rows:
        present = sorted(x for x in (r["var1_id"], r["var2_id"], r["var3_id"]) if x)
        if present == ids:
            rets.append(float(r["ret"]))
    if not rets:
        return {"hit_rate": None, "n_obs": 0, "avg_return": None}
    hr = sum(1 for x in rets if (x > 0 if bullish else x < 0)) / len(rets)
    return {"hit_rate": hr, "n_obs": len(rets), "avg_return": sum(rets) / len(rets)}


# Weekly steps per horizon column (Friday grid). Months use 13/26/39/52 weeks.
_HORIZON_WEEKS = {
    "spx_1w": 1, "spx_2w": 2, "spx_1m": 4, "spx_3m": 13,
    "spx_6m": 26, "spx_9m": 39, "spx_12m": 52,
}


def combo_fire_window(runic_combo: str, horizon: str) -> tuple[str | None, str | None]:
    """First and last fire dates of a combo that have a matured return at this horizon."""
    col = horizon
    with get_connection() as conn:
        row = conn.execute(
            f"""SELECT MIN(cf.date) AS d0, MAX(cf.date) AS d1
                FROM combo_fires cf JOIN forward_returns fr ON cf.combo_id = fr.combo_id
                WHERE cf.runic_combo = ? AND fr.{col} IS NOT NULL""",
            (runic_combo,),
        ).fetchone()
    return (row["d0"], row["d1"]) if row else (None, None)


def spx_base_rate(
    spx_weekly_close: Any,
    horizon: str,
    bullish: bool,
    start: str | None = None,
    end: str | None = None,
) -> dict[str, Any]:
    """Unconditional base rate for a combo hit rate (MR-033, Rohit 15 Oct item 3b).

    Share of all Fridays in [start, end] on which SPX was higher (bullish) or lower (bearish)
    after the horizon, plus the average move, so every hit rate can show its edge.
    """
    import pandas as pd

    weeks = _HORIZON_WEEKS.get(horizon)
    s = pd.Series(spx_weekly_close).dropna().sort_index()
    if weeks is None or s.empty:
        return {"base_rate": None, "base_avg_return": None, "base_n": 0}
    fwd = (s.shift(-weeks) / s - 1.0) * 100.0
    if start:
        fwd = fwd.loc[pd.Timestamp(start):]
    if end:
        fwd = fwd.loc[: pd.Timestamp(end)]
    fwd = fwd.dropna()
    if fwd.empty:
        return {"base_rate": None, "base_avg_return": None, "base_n": 0}
    hit = (fwd > 0) if bullish else (fwd < 0)
    return {
        "base_rate": round(float(hit.mean()), 4),
        "base_avg_return": round(float(fwd.mean()), 2),
        "base_n": int(len(fwd)),
        "base_start": fwd.index.min().strftime("%Y-%m-%d"),
        "base_end": fwd.index.max().strftime("%Y-%m-%d"),
        "base_direction": "up" if bullish else "down",
    }
