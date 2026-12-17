"""SOURCE C labels (Rohit 19 Nov 2026): the model's entry list holds Shorts, so it must
never be presented as a BUY list ("SFTBY ranks #2 in the current BUY candidates list")."""

from chatbot.conviction_context import ConvictionContextBuilder


class _Client:
    def get(self, path, params=None):
        if path == "/signals/entries":
            return {"as_of": "2026-11-17T16:00:00Z", "entries": [
                {"rank": 2, "ticker": "SFTBY", "function": "FRACTAL TRACK", "interval": "Quarterly",
                 "direction": "Short", "signal_date": "2026-11-17", "score": 65.6, "forward_win_rate_pct": 63.64},
                {"rank": 3, "ticker": "MCY.NZ", "function": "TRENDPULSE", "interval": "Daily",
                 "direction": "Long", "signal_date": "2026-11-17", "score": 39.9, "forward_win_rate_pct": 76.9},
            ]}
        return None


def test_entry_list_is_not_called_buy_and_states_direction():
    block = ConvictionContextBuilder(client=_Client()).build("sftby its been a sell, what is the view, buy?")
    assert "BUY candidates" not in block
    assert "Ranked ENTRY candidates" in block and "Long or Short" in block
    assert "rank 2: SFTBY | SHORT entry | FRACTAL TRACK Quarterly" in block
    assert "rank 3: MCY.NZ | LONG entry |" in block
    assert "Never call a list or a ticker a 'BUY candidate'" in block
