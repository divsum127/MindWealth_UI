"""An exited trade must not be served as an open position.

entry.csv stops gaining rows once a signal exits, so its last row keeps saying
"No Exit Yet" with the price of its final day. BDGI.TO DELTADRIFT 2026-10-26
exited on 28 Oct at 89.08, but on 30 Oct the chatbot served the 27 Oct entry row
("4.22%, 1 day") and then told the user the data pipeline was stale.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from chatbot.smart_data_fetcher import SmartDataFetcher
from src.utils.mtm_pricing import (
    MTM_HOLDING_COLUMN,
    TODAY_PRICE_COLUMN,
    get_latest_price_from_stock_data,
)

SYMBOL_COL = "Symbol, Signal, Signal Date/Price[$]"
INTERVAL_COL = "Interval, Confirmation Status"
EXIT_COL = "Exit Signal Date/Price[$]"


def _row(function, signal, exit_cell, today):
    return {
        "Function": function,
        SYMBOL_COL: signal,
        INTERVAL_COL: "Daily, was CONFIRMED on 2026-10-26",
        EXIT_COL: exit_cell,
        TODAY_PRICE_COLUMN: today,
    }


BDGI = "BDGI.TO, Long, 2026-10-26 (Price: 85.03)"
OTHER = "BDGI.TO, Long, 2026-09-01 (Price: 82.34)"


def _fetcher(exit_df):
    fetcher = SmartDataFetcher()
    fetcher._read_consolidated_signal_csv = lambda signal_type: exit_df
    return fetcher


def test_entry_row_with_recorded_exit_is_dropped():
    entry = pd.DataFrame(
        [
            _row("DELTADRIFT", BDGI, "No Exit Yet", "2026-10-27 (Price: 88.62), 4.22% above"),
            _row("SIGMASHELL", OTHER, "No Exit Yet", "2026-10-27 (Price: 88.62), 7.63% above"),
        ]
    )
    exits = pd.DataFrame(
        [_row("DELTADRIFT", BDGI, "2026-10-28 (Price: 89.08)", "2026-10-29 (Price: 88.34)")]
    )

    out = _fetcher(exits)._drop_exited_entry_rows(entry, None)

    assert out["Function"].tolist() == ["SIGMASHELL"]


def test_outstanding_report_keeps_a_trade_open():
    entry = pd.DataFrame(
        [_row("DELTADRIFT", BDGI, "No Exit Yet", "2026-10-27 (Price: 88.62), 4.22% above")]
    )
    exits = pd.DataFrame(
        [_row("DELTADRIFT", BDGI, "2026-10-28 (Price: 89.08)", "2026-10-29 (Price: 88.34)")]
    )
    with TemporaryDirectory() as td:
        outstanding = Path(td) / "outstanding_signal.csv"
        entry.to_csv(outstanding, index=False)

        out = _fetcher(exits)._drop_exited_entry_rows(entry, outstanding)

    assert len(out) == 1


def test_latest_price_reads_unnamed_date_column():
    # cache/US exports write the date as an unnamed index: ",Close,High,Low,Open,Volume"
    with TemporaryDirectory() as td:
        pd.DataFrame(
            {"Close": [88.62, 89.08, 83.58]},
            index=pd.to_datetime(["2026-10-27", "2026-10-28", "2026-10-30"]),
        ).to_csv(Path(td) / "BDGI.TO.csv")

        price, date = get_latest_price_from_stock_data("BDGI.TO", td)

    assert date == "2026-10-30"
    assert abs(price - 83.58) < 1e-6


def test_served_rows_are_repriced_to_latest_close(monkeypatch):
    import src.utils.mtm_pricing as mtm

    monkeypatch.setattr(mtm, "batch_latest_prices", lambda symbols, d=None: {"BDGI.TO": (84.01, "2026-11-04")})
    df = pd.DataFrame(
        [
            {
                **_row("SIGMASHELL", OTHER, "No Exit Yet", "2026-10-16 (Price: 90.3700), 9.75% above"),
                MTM_HOLDING_COLUMN: "9.75%, 45 days",
            }
        ]
    )

    out = SmartDataFetcher._refresh_prices_for_served_rows(df)

    assert out[TODAY_PRICE_COLUMN].iloc[0].startswith("2026-11-04 (Price: 84.01")
    assert out[MTM_HOLDING_COLUMN].iloc[0].startswith("2.03%")


# --- converter: batch upsert and dedup key -------------------------------------

import chatbot.convert_signals_to_data_structure as conv


def test_trade_past_core_retention_window_stays_open():
    # META DELTADRIFT 2026-10-27 left core's reports on ~2 Nov (Daily signals are
    # listed for 5 days) with no exit; it must still be served from entry.csv.
    meta = _row("DELTADRIFT", "META, Long, 2026-10-27 (Price: 620.19)", "No Exit Yet", "2026-11-10")
    out = _fetcher(pd.DataFrame())._drop_exited_entry_rows(pd.DataFrame([meta]), None)
    assert len(out) == 1


def test_open_price_key_matches_after_csv_round_trip():
    base = {"Function": "A", SYMBOL_COL: BDGI, INTERVAL_COL: "Daily, x"}
    written = conv._consolidated_dedup_key({**base, "Signal Open Price": "83.8100"}, "entry")
    read_back = conv._consolidated_dedup_key({**base, "Signal Open Price": 83.81}, "entry")
    assert written == read_back


def test_batch_upsert_replaces_every_stale_copy(tmp_path):
    old = {**_row("DELTADRIFT", BDGI, "No Exit Yet", "2026-10-26"), "Signal Open Price": 83.81}
    pd.DataFrame([old, old]).to_csv(tmp_path / "entry.csv", index=False)
    new = pd.Series({**old, TODAY_PRICE_COLUMN: "2026-10-27", "Signal Open Price": "83.8100"})

    conv.upsert_rows_to_consolidated_csv([new], "entry", str(tmp_path))

    out = pd.read_csv(tmp_path / "entry.csv")
    assert out[TODAY_PRICE_COLUMN].tolist() == ["2026-10-27"]
