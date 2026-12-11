# E-Commerce Platform — Shared Claude Code Conventions

This file is the **project-level** entry point for the e-commerce monorepo. Every teammate's Claude session loads it automatically.

## Scope: what belongs here vs. elsewhere

| Scope | Where it lives | Shared with the team? | Example of what belongs here |
| --- | --- | --- | --- |
| Project-level | `./CLAUDE.md` and `.claude/` | Yes, committed to version control | Frontend and API standards, path-scoped rules, the `/review` command |
| User-level | `~/.claude/` (your home directory) | No. User-level settings are not shared via version control and teammates never see them | Your preferred commit message style, or your favorite editor shortcuts |
| Directory-level | A `CLAUDE.md` inside a subdirectory | Yes, if committed. Loaded only when Claude works in that directory | Notes specific to one package, such as `src/api/` |

User-level settings are personal: they live in `~/.claude/`, are **not shared via version control**, and only affect your own sessions. For example, a user-level `CLAUDE.md` might say "write commit messages in the imperative mood, under 72 characters".

The team's intent is simple: anything every teammate must follow goes in the project-level files so it is versioned and reviewed like code. Anything that is only your personal preference goes in your user-level `~/.claude/` directory, so it never leaks into the team's shared configuration.

## Shared standards (modular via @-imports)

The actual conventions live in focused files so this entry point stays scannable:

@.claude/standards/frontend.md
@.claude/standards/api.md
@.claude/standards/database.md
@.claude/standards/testing.md

Path-scoped rules in [.claude/rules/](.claude/rules/) layer on top of these standards and activate only when Claude is editing matching files (React components, API handlers, test files).

## Repository layout

```
src/components/   React components (functional + hooks)
src/pages/        Top-level routes
src/api/          Node.js API handlers
src/db/           PostgreSQL repository-pattern modules
```

Tests are co-located: `Foo.tsx` lives next to `Foo.test.tsx`.

## Troubleshooting

If a CLAUDE.md instruction isn't being followed, run `/memory` to see exactly which configuration files were loaded for the current session.

## Team workflows

- `/review <pr-ref>` — codified PR review checklist. (You will author this in Exercise 2.)
- `/deploy-check` — read-only pre-deployment validation. (You will author this in Exercise 3.)

For decisions about when to use plan mode vs. direct execution on this codebase, you will produce a team decision doc in Exercise 4.