"""16 Oct call follow-ups (call tasks C1016-A11, A22, A23): API fields the page reads."""

from __future__ import annotations

from api.services import analyst_service as an
from api.services import macro_service as msvc


def test_layer_crossings_layer2_confirmed_and_entry_signal():
    ssi = {
        "date": "2026-11-05",
        "layer2_gate_direction": "SHORT_CONFIRMED",
        "layer2_confirmed_count": 4,
        "layer2_gate_total": 5,
        "layer2_gate_label": "L2: 1 long / 4 short of 5 - short confirmed",
        "long_signal_active": False,
        "short_signal_active": True,
        "ssi_level": 0.91,
    }
    crossings = an.ssi_layer_crossings(ssi)
    assert [c["key"] for c in crossings] == ["layer2", "ssi_short"]
    assert crossings[0]["count"] == 4 and crossings[0]["side"] == "short"
    alerts = an._build_layer_crossing_alerts(ssi)
    assert alerts[0]["type"] == "layer_crossings"
    assert alerts[0]["id"] == "ssi-layer-crossings-2026-11-05"


def test_layer_crossings_none_when_nothing_on():
    ssi = {"layer2_gate_direction": "NO_DIRECTION", "long_signal_active": False, "short_signal_active": False}
    assert an.ssi_layer_crossings(ssi) == []
    assert an._build_layer_crossing_alerts(ssi) == []


def test_episode_line_in_description():
    evidence = {
        "status": "PROVISIONAL",
        "primary_horizon": "1W",
        "hit_rate": 0.5652,
        "avg_return": -0.35,
        "n": 46,
        "episode_check": {"hit_rate": 0.5, "n_episodes": 10, "fire_rows": 67, "horizon_label": "1W"},
    }
    text = msvc._description_with_evidence("D", "Desc.", evidence)
    assert "56.5% hit at 1W" in text
    assert "50% hit at 1W, n=10 episodes from 67 fire weeks" in text


def test_analog_table_carries_last_fire_and_history_through(monkeypatch):
    from src.macro_intelligence.engine import analogs

    eps = [{"start": "2024-11-15", "end": "2024-11-29", "fire_rows": 3, "spx_1m": 3.0, "spx_3m": 4.2,
            "spx_6m": -0.4, "spx_9m": 8.5, "spx_12m": 13.1}]
    monkeypatch.setattr(analogs, "combo_episodes", lambda c: eps)
    monkeypatch.setattr(analogs, "_leg_values", lambda d, legs: {})
    monkeypatch.setattr(analogs, "_history_through", lambda: "2026-10-30")
    t = analogs.analog_table("A", "2026-11-05")
    assert t["last_fire"] == "2024-11-29"
    assert t["history_through"] == "2026-10-30"
    assert t["rows"][0]["spx_12m"] == 13.1 and t["rows"][0]["fire_weeks"] == 3
