"""Incremental crash-recovery manifest backed by JSON lines + fsync."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

InvocationShape = Literal["thin", "rich", "resumed"]


class Step(BaseModel):
    model_config = ConfigDict(frozen=True)

    step_id: str
    name: str
    ts: datetime
    invocation_shape: InvocationShape
    payload: dict[str, Any]


class ManifestState(BaseModel):
    complete: bool
    steps: list[Step]


class Manifest:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append_step(self, step: Step) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = (step.model_dump_json() + "\n").encode("utf-8")
        # Binary append mode so flush + fsync really reach the disk.
        with open(self.path, "ab") as fh:
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())

    @classmethod
    def load(cls, path: Path) -> ManifestState:
        path = Path(path)
        if not path.exists():
            return ManifestState(complete=False, steps=[])

        steps: list[Step] = []
        with open(path, "rb") as fh:
            for raw in fh:
                text = raw.decode("utf-8").strip()
                if not text:
                    continue
                steps.append(Step.model_validate_json(text))

        complete = bool(steps) and steps[-1].name == "complete"
        return ManifestState(complete=complete, steps=steps)