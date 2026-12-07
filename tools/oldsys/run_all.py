"""Run every old-system scenario (par_*.py with a run() function) and write one summary.

Each scenario restores what it changes. One failing scenario does not stop the others.
Summary: _diag/oldsys/summary.md; per-scenario records: _diag/oldsys/<name>.json.
"""
import importlib
import pathlib
import sys
import traceback

import oldsys as o

here = pathlib.Path(__file__).parent
only = set(sys.argv[1:])
lines = ["# Old-system scenario run", "", "| Scenario | Verdict |", "|---|---|"]
for f in sorted(here.glob("par_*.py")):
    name = f.stem
    if only and name not in only:
        continue
    try:
        mod = importlib.import_module(name)
        result = mod.run()
        o.write_result(name.replace("_", "-"), result)
        verdict = result.get("verdict", "no verdict")
    except Exception:
        verdict = "ERROR: " + traceback.format_exc().strip().splitlines()[-1]
        o.write_result(name.replace("_", "-"), {"error": traceback.format_exc()})
    lines.append(f"| {name} | {verdict.replace('|', '/')} |")
    print(name, "->", verdict)
o.DIAG.mkdir(parents=True, exist_ok=True)
(o.DIAG / "summary.md").write_text("\n".join(lines) + "\n")
print("summary:", o.DIAG / "summary.md")
