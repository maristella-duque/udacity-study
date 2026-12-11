"""Resume-vs-fresh decision logic for crash recovery.

The 30-minute threshold is ~1/16 of an 8-hour shift cycle: a resume inside this
window is still operating on the same shift's working set; anything older is
treated as a stale partial that should be re-started from scratch with whatever
findings the manifest already captured injected as a summary.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal

from .manifest import ManifestState

# 30 minutes is about one-sixteenth of an 8-hour shift (480 min / 16). A resume
# inside this window is still on the same shift's working set; older partials
# are treated as stale and restarted fresh.
STALE_RESUME_THRESHOLD_MINUTES = 30

Decision = Literal["resume", "fresh"]


def decide(state: ManifestState, now: datetime) -> Decision:
    # 1. Empty manifest: nothing to resume.
    if not state.steps:
        return "fresh"

    last = state.steps[-1]

    # 2. Completed run: start a new one.
    if last.name == "complete":
        return "fresh"

    # 3. Incomplete: resume only if the last step is recent enough.
    #    At exactly 30 minutes, "resume" wins (<=, not <).
    gap = now - last.ts
    if gap <= timedelta(minutes=STALE_RESUME_THRESHOLD_MINUTES):
        return "resume"
    return "fresh"