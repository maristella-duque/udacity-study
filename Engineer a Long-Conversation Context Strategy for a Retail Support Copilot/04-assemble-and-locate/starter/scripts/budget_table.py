"""Print the README token-budget table from the latest runs/<id>/budget.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
runs = sorted(p for p in (ROOT / "runs").iterdir() if p.is_dir() and (p / "budget.json").exists())
if not runs:
    raise SystemExit("No runs/<id>/budget.json found. Run: python -m retail_context.run --build")

run = runs[-1]
b = json.loads((run / "budget.json").read_text())

print(f"Token counts use: {b['token_counter_methodology']}. Source: `runs/{run.name}/budget.json`.")
print()
print("| Section | Tokens |")
print("|---|--:|")
for name, n in b["per_section_tokens"].items():
    print(f"| {name} | {n} |")
print(f"| **Assembled total** | **{b['assembled_tokens']}** |")
print(f"| Baseline (full transcript) | {b['baseline_tokens']} |")
print(f"| **Reduction** | **{b['reduction_pct']}%** |")
