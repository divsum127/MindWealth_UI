"""StockCharts NAAIM / AAII sources and the one-multiplier rule (2026-11-23).

Rohit sir asked three times whether StockCharts could replace the missing AAII/NAAIM feeds.
`!NAAIM`, `!AAIIBULL` and `!AAIIBEAR` answer without a login but give the latest value only,
so the dating rule is what keeps a pre-release read from becoming a fake new week.
"""

from __future__ import annotations

import json
from datetime import date
from unittest import mock

import pandas as pd

from src.sentiment_superindex.data import stockcharts
from src.sentiment_superindex.data.stockcharts import date_weekly_print, last_weekday_on_or_before


def test_last_weekday_on_or_before() -> None:
    assert last_weekday_on_or_before(date(2026, 11, 23), 2) == date(2026, 11, 18)  # Mon -> Wed
    assert last_weekday_on_or_before(date(2026, 11, 18), 2) == date(2026, 11, 18)  # Wed itself
    assert last_weekday_on_or_before(date(2026, 11, 23), 3) == date(2026, 11, 19)  # Mon -> Thu


def test_new_naaim_print_is_filed_on_its_wednesday() -> None:
    when = date_weekly_print(
        51.22, survey_weekday=2, today=date(2026, 11, 23),
        last_cached_date=date(2026, 11, 11), last_cached_value=72.90,
    )
    assert when == date(2026, 11, 18)


def test_unchanged_value_read_before_release_is_not_a_new_week() -> None:
    # Wednesday 08:00 UTC: NAAIM has not published yet, StockCharts still shows last week.
    when = date_weekly_print(
        51.22, survey_weekday=2, today=date(2026, 11, 25),
        last_cached_date=date(2026, 11, 18), last_cached_value=51.22,
    )
    assert when is None


def test_same_week_reread_keeps_its_date() -> None:
    when = date_weekly_print(
        51.22, survey_weekday=2, today=date(2026, 11, 23),
        last_cached_date=date(2026, 11, 18), last_cached_value=51.22,
    )
    assert when == date(2026, 11, 18)


def test_fetch_latest_parses_symsum_json() -> None:
    resp = mock.Mock()
    resp.raise_for_status = mock.Mock()
    resp.json.return_value = {"symbol": "!NAAIM", "lastClose": "51.22"}
    with mock.patch.object(stockcharts, "http_get", return_value=resp) as get:
        assert stockcharts.fetch_latest("!NAAIM") == 51.22
    assert "%21NAAIM" in get.call_args[0][0]


def test_fetch_latest_not_found_is_none() -> None:
    resp = mock.Mock()
    resp.raise_for_status = mock.Mock()
    resp.json.return_value = {"perf": '{"error": "$NAAIM not found"}'}
    with mock.patch.object(stockcharts, "http_get", return_value=resp):
        assert stockcharts.fetch_latest("$NAAIM") is None


def test_aaii_stockcharts_fills_only_a_missing_thursday() -> None:
    from src.sentiment_superindex.data import aaii_pull

    values = {"!AAIIBULL": 33.3, "!AAIIBEAR": 42.2}
    fixed_now = pd.Timestamp("2026-11-23 21:00")
    with mock.patch.object(stockcharts, "fetch_latest", side_effect=values.get), \
         mock.patch.object(pd.Timestamp, "now", return_value=fixed_now):
        missing = pd.Series([-20.6731], index=pd.DatetimeIndex(["2026-11-12"]))
        filled = aaii_pull._stockcharts_aaii(missing)
        assert list(filled.index) == [pd.Timestamp("2026-11-19")]
        assert abs(float(filled.iloc[0]) - (-8.9)) < 1e-9
        have = pd.Series([-8.8889], index=pd.DatetimeIndex(["2026-11-19"]))
        assert aaii_pull._stockcharts_aaii(have).empty


def test_macro_reads_the_same_multiplier_as_the_ssi_card(tmp_path) -> None:
    """Phone audit: /macro Regime Grid said 1.00x while the SSI card said 0.80x."""
    from src.macro_intelligence.output import json_writer

    positioning = {
        "ssi_multiplier": 0.8,
        "layer2_status": "UNCONFIRMED",
        "signals": {"long": {"size_mult": 1.0, "active": False}, "short": {"size_mult": 1.0}},
    }
    with mock.patch.object(json_writer, "read_positioning_data", return_value=positioning):
        assert json_writer.read_ssi_multiplier() == 0.8


def test_regime_grid_ssi_pill_uses_gate_multiplier_and_label() -> None:
    from src.macro_intelligence.output.briefing_renderer import build_regime_grid

    grid = dict(build_regime_grid({
        "regime": {},
        "ssi_multiplier": 1.2,
        "ssi_layer2_status": "CONFIRMED",
        "ssi_layer2_gate_label": "L2: 4 long / 1 short of 5 - long confirmed",
    }))
    assert grid["SSI"] == "1.20× (CONFIRMED) · L2: 4 long / 1 short of 5 - long confirmed"
    json.dumps(grid)
