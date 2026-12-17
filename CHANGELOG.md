# Changelog

All notable changes to this project are documented in this file. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.0] - 2026-12-17

First stable release. The HTTP API, the `student-helpdesk` command and the document-intake rules are now considered stable: changes that break them will bump the major version.

### Changed

- Local development and CI now run on Python 3.14 (`requires-python` stays `>=3.12`).
- Updated GitHub Actions to `actions/checkout@v7` and `astral-sh/setup-uv@v7`.
- Widened the `uv_build` requirement to `>=0.11.0,<0.14.0`.

### Fixed

- Invalid YAML in the CI workflow and the feature request template (an unquoted `: ` in a text value).

## [0.4.0] - 2026-12-17

First complete version, covering sessions S1 to S4.

### Added

- `student-helpdesk` command with `serve`, `ingest`, `documents` and `ask` subcommands, plus `--version`; `ingest`, `documents` and `ask` accept `--json`.
- HTTP API with `GET /health`, `POST /ask`, `POST /documents`, `GET /documents` and `GET /documents/{id}/chunks`. Every error has one shape: `{"error": {"code", "message", "details"}}`.
- Safe document intake: type allowlist (PDF, TXT, MD), size limit enforced while the file streams in, first-bytes check, random names on disk, duplicate detection by SHA-256, and cleanup of every file that fails a check.
- Loaders that keep each block's page or section, text cleaning for Arabic and invisible characters, and 800/120 overlapping chunks that never mix two pages or sections.
- One `OpenAICompatibleLLM` provider class with an explicit timeout and retry count; switching between Gemini, Groq and Ollama only changes `.env`.
- Typed settings with `pydantic-settings` that fail at startup naming the wrong setting but never its value; `structlog` logging.
- Versioned prompts stored as files; the answer prompt tells the model to say "I don't have this information" instead of guessing.
- `docs/RFC.md` (problem, goals, non-goals, requirements, constraints, layers, contract table) and `docs/S1_findings.md` for the four S1 experiments in `experiments/`.
- 30+ tests that run without a key or a network, Ruff linting and formatting, GitHub Actions CI (including a check that `.env` is never tracked), Dependabot, a security policy, and issue and pull request templates.
- `scripts/make_sample_pdf.py` to regenerate the sample PDF.
