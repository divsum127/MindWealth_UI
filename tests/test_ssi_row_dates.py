"""Rohit 17 Dec item 7: data / published / picked-up dates on every Sentiment row."""

import json
import sqlite3

from src.sentiment_superindex.engine.row_dates import row_dates


def _payload(day, *, cot_pos="2026-12-08", cot_rel="2026-12-11"):
    return {
        "date": day,
        "inputs": {"layer3_cftc": {"position_date": cot_pos, "release_date": cot_rel}},
        "inputs_meta": {"layer1": {"aaii_spread": {"as_of": "2026-12-10", "source": "aaii_urllib"}}},
        "layers": {
            "layer1": {"components": {"aaii_spread": {"stale_days": 6}}},
            "layer2": {"components": {"vix_ratio": {"stale_days": 0}}},
            "layer3": {"components": {"cftc_fm_net": {"stale_days": 5}}},
        },
    }


def _db(tmp_path, rows):
    db = tmp_path / "ssi.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE ssi_daily (date TEXT, created_at TEXT, payload_json TEXT)")
    con.executemany("INSERT INTO ssi_daily VALUES (?,?,?)", [(d, c, json.dumps(p)) for d, c, p in rows])
    con.commit()
    con.close()
    return db


def test_three_dates_and_gaps(tmp_path):
    db = _db(tmp_path, [
        ("2026-12-11", "2026-12-14 08:03:00", _payload("2026-12-11")),
        ("2026-12-16", "2026-12-17 08:03:00", _payload("2026-12-16")),
    ])
    out = row_dates(_payload("2026-12-16"), db)
    cot = out["cftc_fm_net"]
    assert (cot["observed"], cot["released"], cot["picked_up"]) == ("2026-12-08", "2026-12-11", "2026-12-14")
    assert (cot["release_gap_days"], cot["pickup_gap_days"]) == (3, 3)
    assert cot["release_basis"] == "source_calendar"
    vix = out["vix_ratio"]
    assert (vix["observed"], vix["released"], vix["picked_up"]) == ("2026-12-16", "2026-12-16", "2026-12-17")
    assert vix["release_basis"] == "same_day"
    assert out["aaii_spread"]["observed"] == "2026-12-10"


def test_backfilled_rows_do_not_count_as_a_pickup(tmp_path):
    # A row written weeks after its date came from a rebuild, not from the night it happened.
    db = _db(tmp_path, [("2026-12-16", "2027-01-20 10:00:00", _payload("2026-12-16"))])
    out = row_dates(_payload("2026-12-16"), db)
    assert out["vix_ratio"]["picked_up"] is None
    assert out["vix_ratio"]["pickup_gap_days"] is None
