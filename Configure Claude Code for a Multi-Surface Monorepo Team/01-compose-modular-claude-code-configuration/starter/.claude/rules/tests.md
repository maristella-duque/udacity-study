---
description: Conventions for co-located test files (*.test.ts and *.test.tsx)
paths:
  - "**/*.test.tsx"
  - "**/*.test.ts"
---

# Test file rules

Loads when editing any `*.test.ts` or `*.test.tsx` file, anywhere in the tree. These rules layer on top of the React or API rules when the file under test sits in those directories.

## Structure

- Keep tests co-located: `Cart.test.tsx` lives next to `Cart.tsx`. Do not create a parallel `__tests__/` tree.
- Name tests after behavior, not implementation: `it("shows an error when the card is declined")`, never `it("calls setError")`.
- Each test arranges its own data. Do not share mutable fixtures between tests.

## Assertions

- Component tests query by role or label (`getByRole("button", { name: "Checkout" })`). Never query by CSS class or `data-testid` unless no accessible query exists.
- Assert on what the user sees, not on internal hook state.
- API handler tests call the handler function directly with a request object. Never start the HTTP layer.

## Forbidden

- Snapshot tests (`toMatchSnapshot`, `toMatchInlineSnapshot`). Assert on explicit values instead.
- `setTimeout` or fixed sleeps. Use `await findBy...` or `waitFor`.
- Mocking the database layer. Repository tests hit the real PostgreSQL test instance.
- `.only` and `.skip` committed to the repository.