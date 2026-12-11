# Plan mode vs. direct execution — team decision guide

Choosing between Claude Code's **plan mode** (investigate and propose before changing anything) and **direct execution** (change code immediately) is the single biggest leverage point in how the team uses the harness day-to-day. The wrong mode at either extreme costs us: plan mode for trivial fixes is friction; direct execution for architectural changes burns context and produces rework.

> "SWE Is Becoming Plan and Review" — Knight-Webb, sourced from the anchor-talks table in the Module 8 curriculum doc. The talk's argument is that engineers spend less time typing code and more time planning changes and reviewing the results, so choosing the right mode up front is a core skill.

This doc walks four concrete decisions against our codebase: one plan-mode example, one direct-execution example, one Explore-subagent example, and one combined-workflow example.

---

## 1. Plan-mode example

**Task:** extract a shared `useCart(userId)` hook into a new file under the hooks folder in src (the file does not exist yet). Three components currently duplicate the same cart-loading pattern:

- `src/components/Cart/Cart.tsx`
- `src/components/Checkout/Checkout.tsx`
- `src/components/MiniCart/MiniCart.tsx`

**Why plan mode:** this is a large-scale, multi-file change with more than one valid approach and an architectural decision inside it. Should the hook own the loading state or only return the data? Should it wrap the existing cart context or replace it? Each answer changes all three components, so the choice has to be made before any file is edited.

**The value of planning:** a plan lets us review the approach and the list of touched files first, which helps prevent costly rework. Without it, Claude may commit to one design across three files, and we only discover the disagreement in code review, when the changes have to be unwound in all three places.

---

## 2. Direct-execution example

**Task:** add a minimum of zero to the quantity field in the orders handler, so a negative quantity is rejected with a validation error.

**Why direct execution:** this is a simple, well-scoped change in one function. The author already knows what the diff looks like: one validation rule added in one place. If you can describe the change in one sentence and predict the patch before invoking Claude, skip planning and run it directly. A plan would only add a round trip with nothing to decide.

---

## 3. Explore-subagent example

**Task:** find every place that calls `processRefund`. The answer is spread across the orders API, the billing API and the payment service, and the search involves many greps and file reads.

**Why an Explore subagent:** the goal is isolating verbose discovery output. The subagent reads dozens of files and produces long intermediate results that the main session does not need. Only a short summary of call sites comes back, which keeps that noise out of the main conversation and preserves its context for the actual work.

**Scratchpad pattern (Architect's Playbook):** the Explore subagent writes its working notes, such as the list of call sites found so far, to a scratchpad file in a temporary folder. The inventory then survives even if the main session's context window fills up or is compacted, and later steps can re-read it instead of repeating the search.

---

## 4. Combined workflow — plan mode for investigation, then direct execution

**Task:** rename the repository function that reads a single order by id from findById to getById, to match the team convention (get for single-row reads, find for multi-row reads).

**Why combine the two modes:** this is not binary. Plan mode handles the discovery, where we do not yet know the call-site list or whether some calls are dynamic lookups that a plain grep would miss. Once the list is known, the rename itself is mechanical, which is exactly what direct execution is for. This is combining plan mode for investigation with direct execution for implementation.

**Flow:**

1. **Plan mode investigates and proposes.** It finds every call site, flags the dynamic ones, and proposes the ordered list of edits.
2. **You approve the plan.** Review the call-site list and confirm nothing was missed.
3. **Direct execution applies the rename and runs the tests.** With the plan fixed, the edits are keystrokes and the test run confirms nothing broke.

---

## Quick reference

| Situation | Mode |
|-----------|------|
| Single function, fix is obvious, you can predict the diff | Direct execution |
| Multi-file refactor, API shape is debatable | Plan mode |
| Discovery / inventory across the codebase, you'll throw away the intermediate steps | Explore subagent |
| Investigation-then-mechanical-change | Plan mode → direct execution |
| Architectural decision (which database, which queue) | Plan mode, possibly with a fork to compare options |

When in doubt: plan mode is recoverable (you can switch to execution), but direct execution on a complex change is not. Default to plan when uncertain.