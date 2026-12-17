"""Rohit 11 / 13 Dec 2026 macro email: points 1, 3, 4, 5, 6, 9, 14, 21, 22 in the engine."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
import pytest

from src.macro_intelligence.config import load_config
from src.macro_intelligence.data import hy_release as hr
from src.macro_intelligence.data import ppi_pull as ppi
from src.macro_intelligence.engine import evidence_wording as ew

ROOT = Path(__file__).resolve().parents[1]


# ── point 6: grades ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("hits,n,base,p,label", [
    (15, 27, 0.3227, 0.0105, "Statistically solid"),
    (11, 13, 0.7395, 0.30, "Better than normal, small sample"),
    (14, 55, 0.2371, 0.43, "No better than normal"),
    (8, 9, 0.79, 0.41, "No better than normal"),            # +9.9 points, under the 10-point bar
    (7, 7, 0.754, 0.14, "Few episodes (7), not yet judged"),  # never a pass or a fail
])
def test_grades(hits, n, base, p, label):
    assert ew.grade(n, hits / n, base, p) == label


def test_record_always_names_what_normal_is():
    assert ew.evidence_text(7, 13, 0.366, 0.158, "SPX up at 3M") == (
        "Better than normal, small sample: 7 of 13 (54%) up at 3M vs 37% on a normal day")
    assert ew.evidence_text(7, 7, 0.754, 0.14, "SPX up at 3M") == (
        "7 of 7 (100%) up at 3M vs 75% on a normal day. Few episodes (7), not yet judged")


def test_card_states_in_his_words():
    assert ew.outcome_label("CONFIRMED", "2025-04-04") == "PLAYED OUT 4 Apr 2025"
    assert ew.outcome_label("FAILED") == "DID NOT PLAY OUT"
    assert ew.outcome_label("EXPIRED") == "EXPIRED"
    assert "pausing new structural longs" in ew.card_message("ACTIVE")


# ── points 1, 14, 21, 22, 9: the live cards ──────────────────────────────────
@pytest.fixture(scope="module")
def cards():
    from src.macro_intelligence.engine.combo_cards import build_combo_cards, build_g_signals

    g, params = build_g_signals("2026-12-14", persist=False)
    return g, params, build_combo_cards(g)


def test_g1_is_a_warning_and_g2_uses_7pct_6_months(cards):
    g, params, c = cards
    assert (c["G1"]["hits"], c["G1"]["episodes"], c["G1"]["label"]) == (6, 12, ew.BETTER)
    assert round(c["G1"]["p_value"], 2) == 0.25 and not g["G1"]["context_only"]
    assert (c["G2"]["hits"], c["G2"]["episodes"], c["G2"]["label"]) == (4, 6, "Few episodes (6), not yet judged")
    assert (params["by_variant"]["G2"]["confirm_pct"], params["by_variant"]["G2"]["active_months"]) == (7.0, 6)
    assert (params["by_variant"]["G1"]["confirm_pct"], params["by_variant"]["G1"]["active_months"]) == (5.0, 3)
    assert not g["G1"]["escalated_badge_enabled"] and not g["G2"]["escalated_badge_enabled"]


def test_g1_history_is_the_adopted_decision_time_run(cards):
    assert len(cards[0]["G1"]["history"]) == 12


def test_d_cards_carry_his_text_and_the_record_behind_it(cards):
    res = ROOT / "docs/ssi_validation/rohit_30nov_runic/bed_cards/results"
    for key, name in (("D", "recommended"), ("D_CONF", "confirmed")):
        rows = list(csv.DictReader((res / f"outstanding1_D_{name}_episodes.csv").open()))
        up = sum(float(r["spx_3M"]) > 0 for r in rows)
        assert f"at 3 months SPX was higher in {up} of {len(rows)} episodes" in cards[2][key]["card_text"]
        assert cards[2][key]["label"] == "Statistically solid"


def test_old_words_are_gone_from_reader_text(cards):
    g, _, c = cards
    text = " ".join(str(v) for x in [*c.values(), *g.values()] for k, v in x.items()
                    if isinstance(v, str) and k not in ("state", "outcome"))
    for old in ("Provisional", "provisional (", "CONFIRMED", "FAILED", "crowded fast money", "FOMO Top", "escalated"):
        assert old not in text


# ── point 3: HY known at decision time ───────────────────────────────────────
def test_hy_switch_is_off_except_for_g1():
    assert hr.known_at_close_enabled("G1")
    assert not any(hr.known_at_close_enabled(k) for k in (None, "A", "B", "G2", "A_PLUS"))


def test_no_value_published_after_the_close_is_used():
    s = pd.Series([3.0, 3.1, 3.9], index=pd.to_datetime(["2026-11-10", "2026-12-09", "2026-12-10"]))
    assert hr.public_at_close(s, "2026-12-10").index[-1] == pd.Timestamp("2026-12-09")
    assert hr.change_known_at_close(s, "2026-12-10", 28) == 10.0
    assert hr.observation_date("2026-12-11", '{"source_date": "2026-12-10"}') == pd.Timestamp("2026-12-10")


# ── point 4: PPI ─────────────────────────────────────────────────────────────
def test_ppi_prints_pair_with_their_own_release_after_a_shutdown():
    idx = pd.Series([100, 101, 102, 103, 104, 105], dtype=float,
                    index=pd.to_datetime(["2025-09-01", "2025-10-01", "2025-11-01", "2025-12-01", "2026-01-01", "2026-02-01"]))
    rel = [pd.Timestamp(d) for d in ("2025-11-25", "2026-01-14", "2026-01-30", "2026-02-27", "2026-03-18")]
    got = {r["obs_month"]: r["release_date"] for r in ppi.build_ppi_prints(idx, rel)}
    assert got["2026-02"] == "2026-03-18" and got["2026-01"] == "2026-02-27" and got["2025-12"] == "2026-01-30"


def test_te_ppi_uses_the_consensus_column_only():
    head = "".join(f"<th>{h}</th>" for h in ("Calendar", "GMT", "", "Reference", "Actual", "Previous", "Consensus", "TEForecast"))
    row = lambda *c: "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"  # noqa: E731
    html = (f"<table><tr>{head}</tr>" + row("2026-11-13", "01:30 PM", "PPI MoM", "Oct", "0.3%", "1.4%", "0.4%", "0.3%")
            + row("2026-12-15", "01:30 PM", "PPI MoM", "Nov", "", "0.3%", "", "-0.1%") + "</table>")
    assert ppi.parse_te_ppi(html) == [
        {"release_date": "2026-11-13", "actual": 0.3, "consensus": 0.4},
        {"release_date": "2026-12-15", "actual": None, "consensus": None}]


def test_ppi_without_a_forecast_uses_the_3_month_average(monkeypatch):
    from src.macro_intelligence.engine import combo_c_cancel as cc

    monkeypatch.setattr(cc, "_release_in_window", lambda *_a: None)
    base = {"release_type": "PPI", "release_date": "2026-10-15", "consensus": None, "surprise_pp": None, "prior_3m_avg": 0.1}
    monkeypatch.setattr(cc, "_ppi_actual_only", lambda *_a: {**base, "actual": 0.3})
    ok, info = cc.data_leg_for_check("2026-10-16")
    assert not ok and "PPI m/m +0.3% (no forecast available, so this is the change, not a surprise)" in info["basis"]
    monkeypatch.setattr(cc, "_ppi_actual_only", lambda *_a: {**base, "actual": 0.2})
    assert cc.data_leg_for_check("2026-10-16")[0]


def test_e_flag_wording():
    assert "Fast Money least short in 3 years" in ew.FM_HIGH
    assert load_config()["dominant"]["no_posture"] == ["C", "E", "A_FEARFUL"]
