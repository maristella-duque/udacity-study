---
description: Review a pull request or diff against the team's conventions and report findings
argument-hint: <pr-number | git diff range | file path>
allowed-tools:
  - "Read"
  - "Grep"
  - "Glob"
  - "Bash(git diff:*)"
  - "Bash(git log:*)"
  - "Bash(git show:*)"
  - "Bash(git status:*)"
  - "Bash(gh pr view:*)"
  - "Bash(gh pr diff:*)"
  - "Bash(gh pr checks:*)"
---

# /review — team PR review

You are reviewing the diff identified by `$ARGUMENTS` against this repository's conventions. Apply the path-scoped rules in `.claude/rules/` (they auto-load based on the files touched) and the shared standards in `.claude/standards/`.

## Phase 1 — Interview pattern

Before reporting any finding, check whether the author's intent is clear. If it is not, ask the author clarifying questions first and wait for the answers. Do not commit to a verdict on an ambiguous change. A confidently wrong finding (for example "no test coverage" on a refactor whose behavior is already covered elsewhere) forces the author to argue against the review.

Interview the author instead of reporting when any of these triggers applies:

- **Dependency changes**: the diff touches `package.json`, a lockfile or `pyproject.toml`. Ask why the dependency is needed and whether an existing one could do the job.
- **Contract changes**: the diff changes a public API response shape or a database column. Ask which clients and migrations are affected.
- **Refactors without test changes**: production code changed but no `*.test.ts` or `*.test.tsx` file did. Ask which existing tests cover the new behavior.
- **Multi-surface changes**: the diff touches `src/components/`, `src/api/` and `src/db/` at once. Ask whether it should be split.

Ask at most three focused questions, then continue with the review using the answers.

## Phase 2 — Review criteria

Two teammates running this command on the same PR must reach the same verdict, so the criteria are explicit.

**Must report** (always raise these):

- **Bugs**: logic errors, a missing `await`, race conditions, off-by-one errors.
- **Security**: raw SQL built from user input, missing auth checks, secrets in code, `dangerouslySetInnerHTML`.
- **Convention violations** caught by the path-scoped rules in `.claude/rules/`.
- **Breaking changes**: removed or renamed response fields, changed signatures used elsewhere.
- **Migration safety**: destructive migrations, missing forward migration, long table locks.

**Skip** (do not block the PR on these):

- Minor formatting, because Prettier handles it.
- Naming bikeshedding when the existing name is clear enough.
- Personal stylistic preferences not encoded in the rules or standards.
- `TODO` comments that already reference a tracked ticket.

The skip list keeps false positives low, which keeps the author's trust in the review.

## Phase 3 — Bundling: interacting vs. independent findings

- **Interacting findings** overlap or share one fix. Bundle them into a single message with all the context, because the author must see them together. Example: a missing `await` and a missing transaction wrapper in the same function.
- **Independent findings** live in separate functions or files and share no fix. Report them sequentially as separate items, one at a time, so each is actionable on its own.

Heuristic: if fixing finding A changes the code that finding B refers to, they are interacting. Otherwise they are independent.

## Phase 4 — Output format

For each finding, produce:

```
[severity] path/to/file.ts:line
finding: <one-sentence description>
fix: <one-sentence recommendation>
```

Severity is `bug` | `security` | `convention` | `breaking`. End with a one-line verdict: `approve`, `comment`, or `request-changes`.

## Examples

### Example 1 — Independent findings

**Input**

`/review 142`, where `src/api/orders/getOrder.ts` contains:

```ts
export async function getOrder(req: ApiRequest) {
  const order = await pool.query("SELECT * FROM orders WHERE id = 1");
  if (!order.rows[0]) return { status: 404, body: {} };
  return { status: 200, body: order.rows[0] };
}
```

**Output**

```
[convention] src/api/orders/getOrder.ts:3
finding: The handler returns a { status: 404 } shape instead of throwing ApiError.
fix: Throw ApiError(404, "ORDER_NOT_FOUND", "Order not found").

[convention] src/api/orders/getOrder.ts:2
finding: The handler uses raw SQL on the pool and bypasses the repository layer.
fix: Move the query into src/db/orders.ts and call it from the handler.

verdict: request-changes
```

The two findings are independent, so they are reported separately.

### Example 2 — Interacting findings

**Input**

`/review 187`, where `src/api/orders/refundOrder.ts` contains:

```ts
export async function refundOrder(req: ApiRequest) {
  const order = orderRepo.findById(req.params.id);
  paymentService.refund(order.paymentId, order.total);
  orderRepo.markRefunded(order.id);
  return { status: 200, body: { refunded: true } };
}
```

**Output**

```
[bug] src/api/orders/refundOrder.ts:2-4
finding: Three problems share one fix: the calls are missing await, there is no transaction wrapper, and the refund runs before the database write.
fix: Wrap the writes in withTransaction, await every call, and refund only after the write succeeds.

verdict: request-changes
```

The findings interact because one fix changes the same three lines, so they are bundled into one message.

## Notes

- This command is project-scoped (`.claude/commands/review.md`) so everyone on the team gets the same review. Personal preferences go in `~/.claude/commands/review-strict.md`, which does not affect teammates.
- If a finding requires running code or modifying files to verify, ask the author to run a specific check. This command's `allowed-tools` are read-only by design.