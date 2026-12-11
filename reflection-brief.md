# Reflection Brief — Harness Engineering Capstone

**Name:** Maristella Duque
**Date:** 2026-12-11

**Environment**

- Model(s): claude-haiku-4-5-20251001 (Claims Intake runs and Context-strategy runs, via the Vocareum proxy)
- OS / Python: Linux (Vocareum code-server workspace) / Python 3.13.0
- Approx. API spend: about $0.29 estimated for the two Claims Intake runs (`$0.1511` for run `20261211_145015` plus `$0.1412` for run `20261211_145324`, from their `summary.md`), plus a few cents for the Context-strategy runs. The exact figure is in the Vocareum budget panel.

---

## Part 1 — Per-system

### System 1 — Agentic loop

1. **Loop control.** In run `20261211_145015`, the trace of `claim_03_water_damage` shows: turn 1 `tool_use` (`lookup_policy`, three `record_claim_fact`), turn 2 `tool_use` (`request_clarification`), turn 3 `tool_use` (`record_claim_fact`, `classify_claim`, `assess_severity`), turn 4 `tool_use` (`route_to_adjuster`), turn 5 `end_turn`. The decision lives in `claims_intake/loop.py`, function `run`. After each model call it reads `response.stop_reason`: `"end_turn"` returns a `FinalState`, `"tool_use"` executes every tool block, appends one user turn with all `tool_result` blocks and `continue`s, and anything else raises `UnexpectedStopReason`.
   → The trace is saved in `evidence/trace_claim03.txt`.

2. **Anti-pattern.** `tests/test_antipatterns.py` checks for an integer-literal iteration cap such as `for _ in range(N)` or `while turn < N`. In my run `claim_03` needed 5 turns before `route_to_adjuster`, so a cap of 3 or 4 would have cut the loop off before the terminal tool ran, leaving the claim with no routing decision. Another check in the same file rejects string-membership tests such as `"done" in text`, which would let the assistant's wording decide control flow instead of `stop_reason`.

3. **Tool design.** `classify_claim` (field `claim_type`) and `route_to_adjuster` (field `queue`) share the same enum `CLAIM_TYPES`, and `route_to_adjuster` and `escalate_to_human` are both terminal. The descriptions separate them by timing and condition: classify is called "exactly once, after enough facts", route is a "TERMINAL TOOL" used only after `classify_claim` with confidence >= 0.6 and `assess_severity`, and escalate is for claims that "cannot be routed safely". Errors use the shape `{"is_error", "error_category", "is_retryable", "message"}`. For example, `route_to_adjuster` called too early returns `classify_claim must be called before route_to_adjuster` (checked by `test_routing_requires_classification_and_severity`), so the agent can fix the order and retry instead of guessing from a generic string.

4. **Your numbers.** `claim_03_water_damage` in run `20261211_145015`: 5 turns, 1 clarification, 16,318 input / 966 output tokens, estimated cost $0.0211. The whole 8-claim run cost $0.1511 against the README estimate of about $0.05, roughly three times higher. The likely cause is that every turn resends the system prompt, the seven tool schemas and the growing message history (12.5k to 17.7k input tokens per claim), and my system prompt is longer than a minimal one.

### System 2 — Context strategy

5. **The reduction.** From `runs/20261211-144437/budget.json`: baseline 38,708 tokens, assembled 16,828 tokens, reduction 56.53%. The `active` section dominates with 15,789 tokens, about 94% of the assembled context. It stays verbatim because the open payment-method issue depends on exact values such as `AVS_MISMATCH` and the card digits `7782`, which a summary could alter or drop.

6. **Summarize vs preserve.** The rule is by issue status: segments marked `resolved` are summarized, and the `active` segment is kept byte-exact (`summarize_segment` in `compressor.py` raises `ValueError` on an active segment). The two resolved threads (turns 1-28, roughly 22.9k raw tokens by subtraction from the baseline) became `resolved_refund` 377 and `resolved_subscription` 476 tokens. The structured `case_facts` block is 204 tokens, and `active` stays at 15,789.

7. **Facts block.** `eval.jsonl` passed 6/6 (Q1 to Q6). In `eval_control.jsonl` (case-facts block stripped) Q1 still passed and Q6 failed. Q6 asks for the structured status token, `in_progress`, which appears only in the case-facts block, so the block carries information the summaries and the active prose do not. Q1 surviving shows that the summarizer preserved the refund amount, so for that fact the block is a cheaper path rather than the only one.

### System 3 — Claude Code config

8. **Path-scoped rules.** From `.claude/rules/tests.md`: `paths: - "**/*.test.tsx"` and `- "**/*.test.ts"`. Tests are co-located across `src/components/` and `src/api/`, so one glob covers every test file wherever it lives. A directory-level `CLAUDE.md` would have to be duplicated in each folder and would load for every file there, not only for test files. `test_ac_02_06` confirms `src/components/Cart/Cart.test.tsx` matches both `react` and `tests`, while `Cart.tsx` matches only `react`.

9. **Forked skill.** In `.claude/skills/deploy-check/SKILL.md`: `context: fork` and `allowed-tools` limited to `Read`, `Grep`, `Glob`, `Bash(git status:*)`, `Bash(git diff:*)`, `Bash(git log:*)`, `Bash(git ls-files:*)`, `Bash(gh pr view:*)`, `Bash(gh pr checks:*)`. Forking keeps the verbose diff and file enumeration out of the main session and returns only the pass/fail summary. The read-only allowlist guarantees the check cannot edit files or push. Without the fork, that output would fill the main conversation, and without the allowlist a deploy check could change the tree it is validating (`test_ac_04_03` rejects write-capable tools).

10. **Scope.** The validator printed `OK` with exit code 0 (`evidence/tests_system4.txt`, 35 passed). Project-level scope is `./CLAUDE.md` and `.claude/`, committed and shared; example: `.claude/commands/review.md`. User-level scope is `~/.claude/`, not shared through version control; example: a personal `~/.claude/commands/review-strict.md` or a preferred commit-message style, as documented in the scope table in `CLAUDE.md` (checked by `test_ac_01_05`).

### System 4 — Orchestration

11. **Push work down.** In my shift run the SQL query returned 17 defects out of 40 in the warm tier (`evidence/sql_slice.txt`). The query is `defects_since` in `shift_monitor/warm.py`: `WHERE ts > ? ORDER BY ts DESC LIMIT ?`, backed by an index, with `explain_defects_since` used by the test to confirm the plan uses it. `gather_new_defects` is a pure pass-through, so `build_rich_prompt` receives only that slice plus the hot state, and the model never sees the full history.

12. **Crash recovery.** `shift_monitor/recovery.py`, function `decide`: an empty or completed manifest returns `"fresh"`; an incomplete one returns `"resume"` if the last step is at most `STALE_RESUME_THRESHOLD_MINUTES = 30` old, otherwise `"fresh"` (30 resumes, 31 is fresh, per the truth-table test). A stale partial run may rest on an outdated working set, for example new defects may have arrived. Starting fresh with the manifest's findings injected as a summary gives a clean context with the useful findings, instead of continuing from a half-finished state.

13. **Small state.** `data/hot_state.json` was 643 bytes after the first shift run and 965 bytes after the rerun (`evidence/hot_state_size.txt`), against the 5,120-byte budget. `write_atomic` raises `ValueError` above the budget, and `recent_defect_hashes` is capped at 20. The system runs every shift indefinitely, so an unbounded state would grow without limit and be injected into every prompt, which would raise cost and eventually crowd out the new data.

---

## Part 2 — Synthesis

14. **Three layers.**
    → Model: `retail_context/client.py`, `complete_with_system`, which sends the request to `claude-haiku-4-5-20251001`. The model does the extraction, summarization and tool choices.
    → Harness: `claims_intake/loop.py`, `run`, the loop that executes tools, enforces the budget and branches on `stop_reason`, together with `tools.py` (dispatcher and graceful errors).
    → Orchestration: `shift_monitor/pipeline.py`, `run_shift`, which runs one Claude call per shift around SQL pre-filtering and an atomic state write, with `recovery.py` and `fork.py` deciding resume and isolation across invocations.

15. **Deterministic vs prompt.** Guaranteed in code: `write_atomic` in `shift_monitor/state.py` refuses any hot state over 5,120 bytes (mine was 965), and `route_to_adjuster` rejects a second terminal call. Guided by prompt: the rule "route when confidence is at least 0.6, otherwise escalate" in `claims_intake/system_prompt.py`. Code is right for invariants that must never be violated; the prompt is right for judgment calls. The prompt rule varies in practice: run `20261211_145015` gave 7 routed and 1 escalated, while run `20261211_145324` gave 6 routed and 2 escalated.

16. **Context, two faces.** In the context-strategy system, the pipeline went from 38,708 to 16,828 tokens (56.53%, run `20261211-144437`) by summarizing resolved threads and keeping the active one verbatim. In the orchestration system, context is bounded across sessions: 17 of 40 defects reach the prompt through SQL and the hot state stays at 965 bytes under a 5,120 cap. The principle is the same, keep only what the next decision needs. The mechanisms differ: compression plus position-aware assembly inside one conversation, versus pre-filtering and a capped state carried between invocations.

17. **Reliability you can't see in one run.** `test_no_claim_type_equality_branching_in_package` scans every file in the package for `if claim_type == "..."` branches, and the recovery truth table checks the exact 30/31-minute boundary. A single successful run exercises only the path the model happened to take (one claim, one timestamp) and would never reveal a hidden branch or an off-by-one at the threshold. Both matter before shipping because they fail rarely and silently in production. All four suites passed (30, 33, 30 and 35 tests).

18. **Blast radius.** System 1 (Claims Intake). The tools only mutate the in-memory `ClaimSession` and append JSON lines to `runs/<id>/queues/*.jsonl` and `escalations.jsonl`, so a misbehaving agent can at worst misroute or wrongly escalate claims in that run, with no external side effects. The kill switches are the `Budget` (defaults in `run.py`: 500,000 input tokens and 180 s per claim) which raises `BudgetExceeded`, the `terminal_called` guard that blocks a second terminal tool, and the `_escalate_without_terminal` backstop in `run.py` that escalates any claim the model leaves without a terminal action.

---

## Part 3 — Honest assessment

19. **What broke.** The first `--build` of the context system failed with `401 invalid x-api-key`. The key was valid (`voc-`, 49 characters), but it was being sent to the default Anthropic endpoint instead of the Vocareum proxy. Setting `ANTHROPIC_BASE_URL=https://claude.vocareum.com` fixed it. Earlier, `test_routing_requires_classification_and_severity` failed because my error message did not contain the phrase `classify_claim must be called`, and I fixed the wording to match what the test expects. A later `--all` run also failed once with a `JSONDecodeError` from the proxy response.

20. **What you'd change.** I would move the routing rule out of the prompt and into code. In run `20261211_145324`, `claim_02_stolen_bike` and `claim_03_water_damage` were escalated after only 2 turns with no claim type, while the same fixtures were routed in run `20261211_145015`. That shows the confidence and "ask first" behavior depends on the sampled response. I would add a guard in `route_to_adjuster` that enforces confidence >= 0.6 and a required classification in code, and require the policy lookup and at least one recorded fact before `escalate_to_human` is accepted, so the outcome no longer varies from run to run.