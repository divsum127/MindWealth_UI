"""Daily read-only export: runic_output JSON + 12-variable CSV, date-stamped (macro_tasks 7b).

Rohit 15 Oct 7b asked for runic_output.json plus the 12 Variables table as CSV so he can check the
page without screenshots. On 24 Aug he asked for files attached directly rather than Drive links
(the Drive API is disabled on our project). So both files are written to a date-stamped folder
(history is kept) and attached to the existing nightly macro email.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src.config_paths import MACRO_INTEL_DATA_DIR

EXPORT_DIR = Path(MACRO_INTEL_DATA_DIR).parent / "output" / "daily_export"
COLUMNS = [
    "num", "variable", "current", "current_display", "tier", "tier_basis", "pctile_3yr", "pctile_window",
    "direction", "as_of", "source_date", "sd_3y_z", "change_4wk_bps",
]


def write_daily_export(payload: dict[str, Any], out_dir: Path | None = None) -> dict[str, str]:
    from src.macro_intelligence.output.structured_brief import _fmt_var

    date = str(payload.get("date") or "unknown")
    out = Path(out_dir or EXPORT_DIR)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / f"runic_output_{date}.json"
    csv_path = out / f"variables_12_{date}.csv"
    json_path.write_text(json.dumps(payload, indent=2, default=str))
    with csv_path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for row in payload.get("variables_dashboard") or []:
            rec = dict(row)
            rec.setdefault("current_display", _fmt_var(str(row.get("variable")), row.get("current")))
            rec["as_of"] = row.get("as_of") or row.get("source_date") or date
            w.writerow(rec)
    return {"json": str(json_path), "csv": str(csv_path)}
