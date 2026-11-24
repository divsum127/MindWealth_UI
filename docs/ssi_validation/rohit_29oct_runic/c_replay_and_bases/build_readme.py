"""Fill README_template.md placeholders with out/tables_*.md -> README.md."""
from pathlib import Path

H = Path(__file__).resolve().parent
s = (H / "README_template.md").read_text()
for key, f in (("{{T1}}", "tables_t1.md"), ("{{T2}}", "tables_t2.md"), ("{{T4}}", "tables_t4_summary.md"),
               ("{{T4E}}", "tables_t4_lown_episodes.md")):
    s = s.replace(key, (H / "out" / f).read_text())
(H / "README.md").write_text(s)
print("README.md written")
