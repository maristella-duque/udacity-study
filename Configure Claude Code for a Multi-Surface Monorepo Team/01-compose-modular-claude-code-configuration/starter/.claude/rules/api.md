---
description: Conventions for API handlers under src/api/
paths:
  - "src/api/**/*"
---

# API handler rules

Loads when editing any file under `src/api/`. These rules add enforcement details on top of `.claude/standards/api.md`.

## Handler signature

- Every handler is an `async` function that returns `{ status, body }`. Never call `res.send` or `res.json` inside a handler.
- One handler per file, named after the verb and resource, for example `getOrder` or `createOrder`.
- Group handlers in a folder named after the resource, for example `src/api/orders/`.

## Errors

- Always throw `ApiError(status, code, message)` for expected failures. Never `throw new Error(...)` in handler code.
- The `code` argument is a stable `SCREAMING_SNAKE_CASE` string such as `ORDER_NOT_FOUND`. Do not put variable data in it.
- Do not catch and rethrow an error without adding context.

## Boundaries

- Always import data access from the repository modules in `src/db/`. Never import `pg` or write raw SQL in `src/api/`.
- Always validate `req.body` with the shared `zod` schemas from `src/api/_schemas/` before using it.
- Do not re-validate the same input in downstream functions.

## Forbidden

- `console.log` in handlers. Use the shared `logger` instead.
- Reading `process.env` directly. Import values from `src/config.ts`.
- Adding a field to a response without updating the schema in `src/api/_schemas/responses/` in the same commit.