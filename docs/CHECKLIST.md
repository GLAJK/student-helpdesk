# Assignment checklist -> proof in this repo

## S1: talk to the LLM
- [x] One `openai` client, called from Python -> `src/student_helpdesk/providers/llm.py`
- [x] Key in `.env`, `.env` in `.gitignore`, before the first commit -> `.gitignore`, `.env.example`
- [ ] Four attempts on YOUR domain, written up with where each failed -> `experiments/01..04`, **fill `docs/S1_findings.md`**

## S2: design before building
- [x] RFC in one page: problem, goals, non-goals, requirements with sources, constraints -> `docs/RFC.md` §1-5
- [x] Layer folders `core`, `providers`, `services`, `prompts`, calls one way -> `src/student_helpdesk/`, RFC §6
- [x] `pydantic-settings` fails at startup -> `core/config.py`, `tests/test_settings.py`
- [x] `structlog` logs instead of `print` -> `core/logging.py`
- [x] One provider class, one timeout -> `providers/llm.py`

## S3: the API
- [x] Contract table: every endpoint, method, every status code -> `docs/RFC.md` §7
- [x] FastAPI with `/health` and the main endpoints; input checked by schemas -> `api/`
- [x] Service errors, one file that maps to HTTP, one error shape -> `core/errors.py`, `api/errors.py`
- [x] Services built once in `lifespan` (via `container.py`), delivered with `Depends` -> `api/factory.py`, `api/deps.py`

## S4: safe document intake
- [x] `POST /documents`: type allowlist, random disk name, size limit, check first bytes -> `services/file_checks.py`, `storage/files.py`, `api/limits.py`
- [x] Loader keeps page/section; text cleaned; ~800/120 chunks -> `services/loaders.py`, `cleaning.py`, `chunking.py`

## Before handing in
- [ ] `.env` is NOT in the repo, and no key is in any file (`git log -p | grep -i key` is empty)
- [ ] App starts from a clean clone: `uv sync`, then `uv run student-helpdesk serve` (or `uv run fastapi dev`)
- [ ] Every error returns the one shape (`uv run pytest` proves it)
- [ ] Uploading a wrongly named file is refused (`tests/test_api.py`)
- [ ] GitHub repo with a clear commit per session; README + `docs/RFC.md` explain how it runs
