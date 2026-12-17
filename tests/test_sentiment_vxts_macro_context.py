"""Sentiment layers carry the Macro card's VXTS wording (Rohit 30 Nov email, check 1 + gates)."""
from unittest.mock import patch


def test_vxts_macro_context_passes_the_macro_row_through():
    from api.services import reports_service as R

    runic = {
        "variables_dashboard": [
            {"variable": "VIX", "current": 21.7},
            {
                "variable": "VXTS",
                "current": 1.04,
                "tier": "NORMAL",
                "tier_basis": "absolute gate (ratio): ...; percentile is context only",
                "edge_text": "Steep 1.10 / 1.20: colour only, context, no edge.",
                "pctile_3yr": 16.8,
                "direction_label": None,
                "source_date": "2026-12-04",
                "history": [1, 2, 3],
            },
        ]
    }
    with patch("api.services.macro_service._load_runic", return_value=runic):
        ctx = R._vxts_macro_context()
    assert ctx["tier"] == "NORMAL"
    assert ctx["edge_text"].endswith("context, no edge.")
    assert ctx["pctile_3yr"] == 16.8
    assert "history" not in ctx


def test_vxts_macro_context_is_none_when_runic_is_unavailable():
    from api.services import reports_service as R

    with patch("api.services.macro_service._load_runic", side_effect=FileNotFoundError):
        assert R._vxts_macro_context() is None
