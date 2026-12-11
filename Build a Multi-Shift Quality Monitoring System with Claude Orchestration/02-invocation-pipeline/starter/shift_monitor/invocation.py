"""Three invocation shapes.

thin     — prompt only.
rich     — hot state + new defects.
resumed  — prior partial findings + new defects since the last manifest step.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from .state import HotState

InvocationShape = Literal["thin", "rich", "resumed"]

_PAYLOAD_PREVIEW_CHARS = 120


@dataclass(frozen=True)
class Invocation:
    shape: InvocationShape
    prompt: str


def thin(prompt: str) -> Invocation:
    return Invocation(shape="thin", prompt=prompt)


def rich(
    role: str, hot_state: HotState, new_defects: Sequence[Mapping[str, Any]]
) -> Invocation:
    hashes = ", ".join(hot_state.recent_defect_hashes) or "(none)"
    alerts = (
        "\n".join(f"  - {a}" for a in hot_state.active_alerts)
        if hot_state.active_alerts
        else "  - (none)"
    )
    thresholds = (
        "\n".join(f"  - {k}: {v}" for k, v in hot_state.threshold_statuses.items())
        if hot_state.threshold_statuses
        else "  - (none)"
    )

    defect_lines = [
        f"- {d.get('id')} | {d.get('ts')} | shift {d.get('shift')} | "
        f"{d.get('component')} | {d.get('severity')} | {d.get('description')}"
        for d in new_defects
    ]
    if not defect_lines:
        defect_lines = ["- (none)"]

    lines = [
        f"You are the on-call {role} for Northridge Plant 3.",
        "",
        "## Current hot state",
        f"- recent_defect_hashes: {hashes}",
        f"- current_shift_summary: {hot_state.current_shift_summary or '(empty)'}",
        "- active_alerts:",
        alerts,
        "- threshold_statuses:",
        thresholds,
        "",
        "## New defects since last shift",
        *defect_lines,
        "",
        "Respond with these sections: Summary, Findings, Recommended actions, "
        "and an Updated hot state proposal as a JSON block.",
    ]
    return Invocation(shape="rich", prompt="\n".join(lines) + "\n")


def _preview(payload: Any) -> str:
    text = str(payload)
    if len(text) > _PAYLOAD_PREVIEW_CHARS:
        return text[:_PAYLOAD_PREVIEW_CHARS] + "..."
    return text


def resumed(
    session_id: str,
    summary: str,
    latest_message: str,
    prior_steps: Sequence[Mapping[str, Any]],
    new_defects: Sequence[Mapping[str, Any]],
) -> Invocation:
    step_lines = [
        f"- {s.get('name')}: {_preview(s.get('payload'))}" for s in prior_steps
    ]
    if not step_lines:
        step_lines = ["- (none)"]

    defect_lines = [
        f"- {d.get('id')} | {d.get('ts')} | {d.get('component')} | "
        f"{d.get('severity')} | {d.get('description')}"
        for d in new_defects
    ]
    if not defect_lines:
        defect_lines = ["- (none)"]

    lines = [
        f"Resuming session {session_id}.",
        "",
        "## Prior partial findings",
        *step_lines,
        "",
        "## Prior summary",
        summary,
        "",
        "## New defects since last partial step",
        *defect_lines,
        "",
        "## Latest instruction",
        latest_message,
    ]
    return Invocation(shape="resumed", prompt="\n".join(lines) + "\n")