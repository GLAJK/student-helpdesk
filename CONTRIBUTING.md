# Contributing

Thanks for taking an interest in Student Helpdesk. Bug reports and focused pull requests are welcome.

## Reporting a problem

Open an issue with the bug report form. It asks for the version, your Python version and the full terminal output, which is usually enough to reproduce a problem. Never paste your key. Security problems belong in a private report: see [SECURITY.md](SECURITY.md).

## Making a change

1. Fork the repository and create a branch from `main`.
2. Install the dependencies with `uv sync`.
3. Make the change, keeping it focused on one thing.
4. Run the checks:

   ```bash
   uv run ruff check .
   uv run ruff format --check .
   uv run pytest
   ```

5. Add a line to [CHANGELOG.md](CHANGELOG.md) and open a pull request.

## Guidelines

- **Respect the layers.** Calls go one way: `api` -> `services` -> `providers` / `storage`, and every layer may use `core`. Only `providers/llm.py` imports `openai`; only `api/` imports FastAPI; only `storage/` touches paths and the index. [`docs/RFC.md`](docs/RFC.md) section 6 explains why.
- **Settings live in one place.** Add a setting to [`core/config.py`](src/student_helpdesk/core/config.py) with a type and a sensible limit, and to `.env.example`. Never read `os.environ` anywhere else.
- **One error shape.** Services raise errors from [`core/errors.py`](src/student_helpdesk/core/errors.py). Only [`api/errors.py`](src/student_helpdesk/api/errors.py) turns them into HTTP responses.
- **The contract is documented.** If an endpoint, status code or schema changes, update the contract table in [`docs/RFC.md`](docs/RFC.md).
- **Prompts are files.** Change a prompt by adding a new version folder under `src/student_helpdesk/prompts/<name>/`, then switch `ASK_PROMPT_VERSION`.
- **Tests never need a key or a network.** Use the `FakeLLM` in `tests/conftest.py`, and a temporary `UPLOAD_DIR`.
- **Never log private data.** Log ids, sizes and counts, not document text, questions or keys.
