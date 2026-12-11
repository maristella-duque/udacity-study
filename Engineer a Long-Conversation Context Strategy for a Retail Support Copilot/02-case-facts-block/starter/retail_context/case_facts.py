"""Case-facts extraction into a persistent block at the top of context.

Extraction is LLM-driven: one Claude call against the full transcript that returns
strict JSON for the 12 required fields. This is commonly called a *scratchpad* — same
concept, different word: a dense structured block that survives compression and is
placed at the top boundary of context so the model can recover transactional facts
without scanning thousands of tokens of narrative.

Missing-field behavior raises `CaseFactExtractionError` listing the gaps — silent
null-fill is forbidden.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from retail_context.client import complete_with_system, get_model
from retail_context.transcript import Transcript

# The 12-field contract. Order matters: to_markdown() renders in this order, and
# each name is the exact JSON key the extraction prompt asks the model to return.
REQUIRED_FIELDS: tuple[str, ...] = (
    "customer_id",
    "refund_order_id",
    "refund_amount_usd",
    "refund_status",
    "subscription_id",
    "subscription_plan",
    "subscription_cancel_reason",
    "subscription_status",
    "active_payment_method_last4",
    "new_payment_method_last4",
    "payment_update_failure_code",
    "payment_update_status",
)


@dataclass
class CaseFacts:
    customer_id: str
    refund_order_id: str
    refund_amount_usd: float
    refund_status: str
    subscription_id: str
    subscription_plan: str
    subscription_cancel_reason: str
    subscription_status: str
    active_payment_method_last4: str
    new_payment_method_last4: str
    payment_update_failure_code: str
    payment_update_status: str

    def to_markdown(self) -> str:
        lines = [
            "# Case Facts",
            "",
            f"**Customer:** {self.customer_id}",
            "",
            "**Refund (resolved)**",
            f"- refund_order_id: {self.refund_order_id}",
            f"- refund_amount_usd: {self.refund_amount_usd:.2f}",
            f"- refund_status: {self.refund_status}",
            "",
            "**Subscription (resolved)**",
            f"- subscription_id: {self.subscription_id}",
            f"- subscription_plan: {self.subscription_plan}",
            f"- subscription_cancel_reason: {self.subscription_cancel_reason}",
            f"- subscription_status: {self.subscription_status}",
            "",
            "**Payment update (active)**",
            f"- active_payment_method_last4: {self.active_payment_method_last4}",
            f"- new_payment_method_last4: {self.new_payment_method_last4}",
            f"- payment_update_failure_code: {self.payment_update_failure_code}",
            f"- payment_update_status: {self.payment_update_status}",
        ]
        return "\n".join(lines) + "\n"


class CaseFactExtractionError(ValueError):
    def __init__(self, missing: list[str], raw: dict[str, Any]):
        super().__init__(f"case-facts extraction missing required fields: {missing}")
        self.missing = missing
        self.raw = raw


_FIELD_LIST = "\n".join(f"- {name}" for name in REQUIRED_FIELDS)

_SYSTEM_PROMPT = f"""You extract structured case facts from a customer-support transcript.

Return EXACTLY ONE JSON object and nothing else. No prose, no markdown, no code fences.

The JSON object must contain exactly these 12 keys:
{_FIELD_LIST}

Rules:
- refund_amount_usd is a JSON number (for example 22.14), not a string.
- The two *_last4 fields are strings of exactly four digits, keeping any leading zeros.
- All other fields are strings. Preserve identifiers (customer, order and subscription ids)
  and status or failure tokens (for example AVS_MISMATCH, in_progress) verbatim, exactly as
  they appear in the transcript or in tool results. Do not paraphrase them.
- Use the final, most recent value when a fact changes during the conversation.
- If a fact is not present in the transcript, set its value to null. Never invent values.
- Output the JSON object only.
"""


def _parse_json(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        if raw.rstrip().endswith("```"):
            raw = raw.rsplit("```", 1)[0]
    return json.loads(raw)


def extract(
    transcript: Transcript,
    *,
    model: str | None = None,
    log_path: Path | None = None,
) -> CaseFacts:
    user = f"Transcript:\n\n{transcript.full_text}"
    text, input_tokens, output_tokens = complete_with_system(
        _SYSTEM_PROMPT, user, model=model, max_tokens=2048
    )
    parsed = _parse_json(text)

    if log_path is not None:
        log_path = Path(log_path)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(
            json.dumps(
                {
                    "model": model or get_model(),
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "parsed": parsed,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    missing = [
        name
        for name in REQUIRED_FIELDS
        if name not in parsed or parsed[name] is None or parsed[name] == ""
    ]
    if missing:
        raise CaseFactExtractionError(missing=missing, raw=parsed)

    values: dict[str, Any] = {}
    for name in REQUIRED_FIELDS:
        if name == "refund_amount_usd":
            values[name] = float(parsed[name])
        else:
            values[name] = str(parsed[name])
    return CaseFacts(**values)


def to_dict(facts: CaseFacts) -> dict[str, Any]:
    return asdict(facts)