## What does this change?

<!-- A short description, and the issue it fixes if there is one. -->

## How was it tested?

<!-- Python version and OS, or the tests you added. For API changes, say which row of the contract table in docs/RFC.md changed. -->

## Checklist

- [ ] `uv run ruff check .` and `uv run ruff format --check .` pass
- [ ] `uv run pytest` passes
- [ ] `docs/RFC.md` (contract table) is updated if an endpoint or status code changed
- [ ] `CHANGELOG.md` is updated under a new or `Unreleased` heading
- [ ] No `.env` file, key or uploaded document is part of this change
