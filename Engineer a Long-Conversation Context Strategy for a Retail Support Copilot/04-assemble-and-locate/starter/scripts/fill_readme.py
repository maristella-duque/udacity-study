import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
readme = ROOT / "README.md"
text = readme.read_text(encoding="utf-8")

runs = sorted(p for p in (ROOT / "runs").iterdir() if p.is_dir() and (p / "budget.json").exists())
run = runs[-1]
b = json.loads((run / "budget.json").read_text())

anatomy = (
    "## Context-window anatomy\n\n"
    "    +---------------------------------------------+\n"
    "    | 1. System prompt                            |\n"
    "    +---------------------------------------------+\n"
    "    | 2. CLAUDE.md (project instructions)         |\n"
    "    +---------------------------------------------+\n"
    "    | 3. Memory (durable facts across sessions)   |\n"
    "    +---------------------------------------------+\n"
    "    | 4. Conversation history   <-- THIS PROJECT  |\n"
    "    |    - # Case Facts                           |\n"
    "    |    - # Resolved: Refund inquiry             |\n"
    "    |    - # Resolved: Subscription cancellation  |\n"
    "    |    - # Active issue: Payment-method update  |\n"
    "    +---------------------------------------------+\n"
    "    | 5. Current turn (new user message)          |\n"
    "    +---------------------------------------------+\n\n"
    "This project works on layer 4, the conversation history. The harness replaces the raw "
    "48-turn transcript with the four labeled sections shown above, so each box can be found "
    "under the matching header in runs/<id>/context.md. The other layers are left untouched.\n\n"
)

layout = (
    "## Why this layout?\n\n"
    "Case facts sit at the top because models attend best to the boundaries of the context and "
    "worse to the middle (the \"lost in the middle\" effect), so the structured facts that must "
    "never be missed, also called the scratchpad, go where attention is strongest. Resolved "
    "summaries sit in the middle, the lower-attention zone, because those threads are finished "
    "and a compressed summary is enough. The active segment sits verbatim at the bottom, next to "
    "the new user turn, because of the resolved-vs-active fidelity tradeoff: the open issue needs "
    "exact codes and digits, while a closed one does not. The baseline this project deliberately "
    "deviates from is passing the complete history, and it does so only for resolved threads, "
    "where coherence is no longer load-bearing.\n\n"
)

rows = "\n".join(f"| {k} | {v} |" for k, v in b["per_section_tokens"].items())
budget = (
    "## Before / after token budget\n\n"
    f"Token counts use: {b['token_counter_methodology']}. Source: runs/{run.name}/budget.json.\n\n"
    "| Section | Tokens |\n|---|--:|\n"
    f"{rows}\n"
    f"| **Assembled total** | **{b['assembled_tokens']}** |\n"
    f"| Baseline (full transcript) | {b['baseline_tokens']} |\n"
    f"| **Reduction** | **{b['reduction_pct']}%** |\n\n"
)


def replace_section(src, heading, new_block):
    pattern = re.compile(
        r"## " + re.escape(heading) + r"\n\n<!-- TODO \(Exercise 4\).*?-->\n\n", re.DOTALL
    )
    out, n = pattern.subn(lambda m: new_block, src, count=1)
    if n != 1:
        raise SystemExit("section not found or already replaced: " + heading)
    return out


text = replace_section(text, "Context-window anatomy", anatomy)
text = replace_section(text, "Why this layout?", layout)
text = replace_section(text, "Before / after token budget", budget)
readme.write_text(text, encoding="utf-8")
print("README updated from", run.name)
