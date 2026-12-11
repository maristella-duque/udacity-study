"""Deterministic tool-output pruning for the verbose `lookup_order` response.

The "Tool Context Pruning" pattern: application-side filtering
of a verbose tool result so only the fields needed for the immediate decision survive
into context. For return/refund reasoning, exactly five fields matter — order identity,
when it was placed, what it cost, whether it shipped, and the return-window deadline.

Why each kept field is the only one that matters for return/refund reasoning:
  - order_id: identifies which order the customer is asking about, so every
    refund or return action is tied to the right record.
  - order_date: the return window is counted from when the order was placed, so
    the agent needs it to reason about timing.
  - order_total_usd: sets the maximum refundable amount and is the figure the
    agent quotes back to the customer.
  - fulfillment_status: a return only makes sense once the order has shipped or
    been delivered; an unshipped order is cancelled rather than returned.
  - return_eligible_until: the deadline of the return window, which decides
    directly whether a return is still allowed.

Implementation: deterministic field selection (no LLM call). The pruner has no
`anthropic` import — enforced by an AST audit.
"""
from __future__ import annotations

KEPT_FIELDS: tuple[str, ...] = (
    "order_id",
    "order_date",
    "order_total_usd",
    "fulfillment_status",
    "return_eligible_until",
)


class PrunerMissingFieldError(KeyError):
    """Raised when the raw tool response is missing one of the required kept fields."""


def prune_lookup_order(raw: dict) -> dict:
    missing = [name for name in KEPT_FIELDS if name not in raw]
    if missing:
        raise PrunerMissingFieldError(
            f"lookup_order response is missing required fields: {', '.join(missing)}"
        )
    return {name: raw[name] for name in KEPT_FIELDS}