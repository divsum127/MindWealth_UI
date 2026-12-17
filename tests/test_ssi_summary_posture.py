"""/macro/ssi/summary posture must follow the engine's long/short rule (level OR percentile).

Rohit 24 Nov 2026: the Runic SSI panel read NEUTRAL while the SSI long leg was active on the
5y percentile (20 Nov: 14.4th pct, level -0.42), because the summary used the level alone.
"""

from __future__ import annotations

from api.services.macro_service import _ssi_posture, _ssi_signal_flags


def test_stored_engine_signals_win() -> None:
    payload = {"signals": {"long": {"active": True}, "short": {"active": False}}}
    assert _ssi_signal_flags(payload, -0.42, 14.4) == (True, False)
    assert _ssi_posture(True, False) == "RISK_ON"


def test_percentile_rule_fallback_when_payload_has_no_signals() -> None:
    # level above -0.6 but percentile under 20 -> long, not NEUTRAL
    assert _ssi_signal_flags({}, -0.42, 14.4) == (True, False)
    assert _ssi_signal_flags({}, 0.40, 88.0) == (False, True)
    assert _ssi_signal_flags({}, -0.10, 50.0) == (False, False)
    assert _ssi_posture(False, False) == "NEUTRAL"
