"""Write the Combo A BRAVE / FEARFUL provisional split (macro_tasks 3a.4). Read-only on runic.db."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import json  # noqa: E402

from src.macro_intelligence.data.yahoo_pull import spx_with_50wma  # noqa: E402
from src.macro_intelligence.engine.combo_a_split import SPLIT_PATH, split_summary_text, write_combo_a_split  # noqa: E402

data = write_combo_a_split(spx_with_50wma()["close"])
print(json.dumps(data, indent=1))
print(split_summary_text(data))
print("wrote", SPLIT_PATH)
