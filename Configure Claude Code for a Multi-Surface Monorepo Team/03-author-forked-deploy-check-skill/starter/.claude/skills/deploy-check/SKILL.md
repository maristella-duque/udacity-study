---
name: deploy-check
description: Run the team's read-only pre-deployment checklist and return a single pass or fail summary
context: fork
argument-hint: "[target-branch] (defaults to main)"
allowed-tools:
  - "Read"
  - "Grep"
  - "Glob"
  - "Bash(git status:*)"
  - "Bash(git diff:*)"
  - "Bash(git log:*)"
  - "Bash(git ls-files:*)"
  - "Bash(gh pr view:*)"
  - "Bash(gh pr checks:*)"
---

# /deploy-check

Runs the team's pre-deployment validation checklist against the current working tree and the branch you're about to ship. Read-only by design — this skill never modifies files, never pushes, never deploys. It returns a single structured summary so the calling session can decide whether to proceed.

## Why this is a skill (not a CLAUDE.md addition)

A skill is on-demand, forked and task-specific: you only need it right before a deploy, and it produces verbose intermediate output (file enumeration, diff parsing, check execution traces) that has no value once the summary is known. CLAUDE.md is always-loaded and universal: conventions that every session needs, such as "tests are co-located" or "throw ApiError for validation failures", belong there.

Putting everything into CLAUDE.md ends in a monolith that wastes context in every session. Rule of thumb: on-demand, forked, task-specific work is a skill; always-loaded, universal guidance goes in CLAUDE.md.

## Why `context: fork`

The goal of `context: fork` is to keep verbose intermediate output out of the main session. A deploy check walks the working tree, inspects diffs and runs several enumeration passes. None of that has any value to the calling conversation once we know whether to ship, so only the structured summary returns to the main session.

`context: fork` is a Claude Code product feature that operates at the skill-invocation layer. It is conceptually analogous to the Architect's Playbook Branching Reality pattern, which describes session-level forking via `fork_session`. Both give the work an isolated context and bring back only the result.

## Checks

Run all three. Each check produces a pass-or-fail verdict; if any fails, the overall summary is **fail**.

### 1. Uncommitted changes

- **Detect:** run `git status --porcelain` and inspect the output.
- **Pass:** the output is empty, so the working tree is clean.
- **Fail:** the output lists modified, staged or untracked files. Surface the number of files and the first few paths in the summary so the author can act on them.

### 2. Migrations up-to-date with code

- **Detect:** run `git diff --name-only main...HEAD` and look for new or changed files under `src/db/`, then check that the same diff also contains a new file under the migrations folder.
- **Pass:** every repository change that alters a table or column is backed by a migration file in the same branch, or no repository change touches the schema.
- **Fail:** a schema-affecting change under `src/db/` has no matching migration file. Name the repository file that is missing its migration.

### 3. CI checks green on the open PR

- **Detect:** run `gh pr view --json statusCheckRollup` and `gh pr checks` for the current branch.
- **Pass:** every required check reports SUCCESS.
- **Fail:** any required check is failing, pending or missing, or there is no open PR for the branch. Surface the name and state of each non-green check.

## Output format

Return exactly this shape to the main session:

```
verdict: pass | fail
checks:
  - name: <check-name>
    status: pass | fail
    detail: <one line or empty>
```

Do not include the raw `git status`, raw diff hunks, or full check logs in the returned summary — those stay in the fork. If the author wants to investigate a failed check, they can re-invoke the skill targeting that single check or run the underlying command themselves.

## Personalization

This skill is project-scoped (`.claude/skills/deploy-check/`), so the whole team gets the same checks. A teammate who wants a stricter personal variant, for example one that additionally fails when the diff exceeds 500 lines without a long enough PR description, can create a parallel skill at `~/.claude/skills/deploy-check-strict/` with a different name. That variant is not committed to the repo and does not affect teammates.

## What this skill deliberately does not do

- It never pushes, deploys, or runs migrations. The `allowed-tools` allowlist is read-only by construction; even if a future maintainer adds `Write` here, the team's `/review` command should catch the change.
- It does not run the test suite. Tests have their own pre-merge gate in CI; duplicating that here would slow every deploy check without adding signal.
- It does not check for secrets in code. That's the job of the `gitleaks` pre-commit hook, which fails the commit, not the deploy.