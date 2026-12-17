"""A closed trade is shown by its realized result, never by today's price.

BDGI.TO DELTADRIFT Long 2026-10-26 (85.03) exited 2026-10-28 at 89.08. The exit
row still carried "-1.20%, 9 days" and stop_distance_pct 0.29 (from today's
84.01), and the chatbot said the stop sat "0.29% below entry". From the signal
price the F-Stack 1 stop (83.7634) is 1.49% below.
"""

import pandas as pd

from chatbot.signal_level_validator import (
    build_closed_trade_distance_lines,
    build_closed_trade_section,
)
from chatbot.smart_data_fetcher import SmartDataFetcher

STOP_COL = "Stop Loss (Recent Extrema/Horizontal/F-Stack 1/F-Stack 2/F-Track 1/F-Track 2/EMA 200) [$]"
TARGET_COL = (
    "Targets (Historic Rise or Fall to Pivot/Avg % Gain of Historic Winning trades/"
    "Function Specific Target/Horizontal/F-Stack 1/F-Stack 2/EMA 200) [$]"
)

BDGI_EXIT = {
    "Function": "DELTADRIFT",
    "Symbol, Signal, Signal Date/Price[$]": "BDGI.TO, Long, 2026-10-26 (Price: 85.03)",
    "Exit Signal Date/Price[$]": "2026-10-28 (Price: 89.08)",
    "Today Trading Date/Price[$], Today Price vs Signal": "2026-11-04 (Price: 84.0100), 1.20% below",
    "Current Mark to Market and Holding Period": "-1.20%, 9 days",
    "Trading Days between Signal and Today Date": "9 days",
    STOP_COL: "81.93/24.32/83.7634/79.9248/No F-Track Level/No F-Track Level/81.0",
    TARGET_COL: "90.1148/91.2287/90.67/No Horizontal Resistance/128.0695/134.4504/No EMA 200 Target",
    "nearest_support_stop": 83.7634,
    "risk_to_nearest_stop": 0.2466,
    "proposed_reward": 7.2187,
    "stop_distance_pct": 0.2935,
}


def test_exit_row_shows_realized_result_and_drops_today_fields():
    out = SmartDataFetcher._present_closed_trades(pd.DataFrame([BDGI_EXIT]))
    row = out.iloc[0]

    assert row["realized_return_pct"] == "4.76%"
    assert row["holding_days_to_exit"] == 2
    assert row["Current Mark to Market and Holding Period"].startswith("Realized 4.76% (closed 2026-10-28")
    assert row["Today Trading Date/Price[$], Today Price vs Signal"].startswith("Trade closed 2026-10-28")
    for live in ("stop_distance_pct", "risk_to_nearest_stop", "proposed_reward"):
        assert live not in out.columns
    assert row["nearest_support_stop"] == 83.7634


def test_closed_trade_stop_distance_is_from_signal_not_today():
    lines = build_closed_trade_distance_lines(BDGI_EXIT)

    assert lines[0].startswith("Realized: exit 89.08 on 2026-10-28 = +4.76% vs signal")
    fstack = next(l for l in lines if l.startswith("Stop FStack1"))
    assert "-1.49% vs signal" in fstack
    assert "vs today" not in "\n".join(lines)


def test_closed_trade_section_marks_rows_closed():
    section = build_closed_trade_section(pd.DataFrame([BDGI_EXIT]))
    assert "PRECOMPUTED CLOSED-TRADE DISTANCES" in section
    assert "(CLOSED)" in section


def test_short_realized_return_is_inverted():
    short = {**BDGI_EXIT, "Symbol, Signal, Signal Date/Price[$]": "BDGI.TO, Short, 2026-10-26 (Price: 85.03)"}
    out = SmartDataFetcher._present_closed_trades(pd.DataFrame([short]))
    assert out.iloc[0]["realized_return_pct"] == "-4.76%"
    assert "-4.76% vs signal" in build_closed_trade_distance_lines(short)[0]


def test_served_exit_payload_has_no_today_based_fields():
    # Live dev data: the served-rows quality refresh used to put the today-based
    # legs back after they were dropped.
    import pytest

    r = SmartDataFetcher().fetch_data(
        signal_types=["exit"],
        required_columns=None,
        assets=["BDGI.TO"],
        from_date="2026-10-15",
        to_date="2026-11-05",
        date_filter_mode="entry_or_exit",
    )
    df = r.get("exit")
    if df is None or df.empty:
        pytest.skip("no BDGI.TO exit rows in this checkout's data")
    for live in ("stop_distance_pct", "risk_to_nearest_stop", "proposed_reward"):
        assert live not in df.columns
    assert "realized_return_pct" in df.columns
