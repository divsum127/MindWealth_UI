"""macro_tasks 7b: date-stamped JSON + 12-variable CSV attached to the nightly email."""

import csv
import json
from pathlib import Path

from src.macro_intelligence.output.daily_export import write_daily_export
from src.macro_intelligence.output.email_delivery import MacroEmailSettings, build_macro_report_message


def _settings():
    fields = MacroEmailSettings.__dataclass_fields__
    vals = {k: "x" for k in fields}
    vals.update(recipients=("a@example.com",), sender="s@example.com", subject_prefix="Macro")
    for k, f in fields.items():
        if "port" in k:
            vals[k] = 465
    return MacroEmailSettings(**vals)


def test_export_and_attach(tmp_path: Path):
    payload = {"date": "2026-10-23", "variables_dashboard": [
        {"num": 2, "variable": "HY", "current": 3.4, "tier": "NORMAL", "pctile_3yr": 85.6, "tier_basis": "abs"}]}
    paths = write_daily_export(payload, tmp_path)
    assert Path(paths["json"]).name == "runic_output_2026-10-23.json"
    assert json.loads(Path(paths["json"]).read_text())["date"] == "2026-10-23"
    rows = list(csv.DictReader(Path(paths["csv"]).open()))
    assert rows[0]["variable"] == "HY" and rows[0]["current_display"].startswith("3.40%")
    html = tmp_path / "r.html"; html.write_text("<p>x</p>")
    pdf = tmp_path / "r.pdf"; pdf.write_bytes(b"%PDF-1.4 test")
    msg = build_macro_report_message(report_date="2026-10-23", html_path=html, pdf_path=pdf,
                                     settings=_settings(), extra_attachments=[Path(paths["json"]), Path(paths["csv"])])
    names = [p.get_filename() for p in msg.iter_attachments()]
    assert names == ["r.pdf", "runic_output_2026-10-23.json", "variables_12_2026-10-23.csv"]
