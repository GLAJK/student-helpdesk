<div align="center">

# Student Helpdesk

**Answer Delta University students' questions from the university's own documents, over an HTTP API or the terminal.**

An LLM on its own invents deadlines and fees. This service puts your documents in front of it, tells it to say "I don't have this information" when they don't contain the answer, and takes those documents in safely.

[![CI](https://github.com/GLAJK/student-helpdesk/actions/workflows/ci.yml/badge.svg)](https://github.com/GLAJK/student-helpdesk/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/GLAJK/student-helpdesk)](https://github.com/GLAJK/student-helpdesk/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)](#requirements)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](#usage)

[Quick start](#quick-start) · [Usage](#usage) · [API contract](#api-contract) · [Documents](#documents) · [Troubleshooting](#troubleshooting) · [Changelog](CHANGELOG.md)

</div>

> Delta University is fictional. This is an educational prototype, not an official university service.

## Features

- **Grounded answers.** The model answers only from the uploaded documents, in the language of the question (Arabic or English), and says so when the documents don't contain the answer.
- **Safe uploads.** Only PDF, TXT and MD; the size limit is enforced while the file is still arriving; the first bytes must match the claimed type; every file is stored under a random name; the same file twice is one copy.
- **Sources kept.** Loaders remember the page or section of every piece of text, and 800-character chunks (120 overlap) never mix two pages or two sections.
- **Three ways in.** An HTTP API, a `student-helpdesk` command, and plain Python classes you can import.
- **One error shape.** Every failure, from a bad upload to a model outage, is `{"error": {"code", "message", "details"}}`, and never a stack trace.
- **Fails at startup, not mid-request.** Typed settings are checked once; a missing key stops the app and names the setting without printing its value.
- **Provider-agnostic.** One `OpenAICompatibleLLM` class with an explicit timeout. Gemini, Groq or a local Ollama: only `.env` changes.
- **Tested without a key.** 44 tests run against a fake model and a temporary folder.

## How it works

```mermaid
flowchart LR
    F[("PDF · TXT · MD")] --> I["Ingestion<br/>allowlist · size cap · magic bytes<br/>load · clean · chunk"]
    I --> R[("data/uploads/<br/>files + index.json")]
    Q(["Student's question"]) --> A["Ask service<br/>chunks + versioned prompt"]
    R --> A
    A --> L[("LLM server<br/>Gemini · Groq · Ollama")]
    L --> A
    A --> O(["Answer + documents used"])
```

Calls go one way, and every layer may use `core`:

```text
api  ->  services  ->  providers (LLM)      prompts (versioned files)
              \->  storage (files, index)
```

## Requirements

| | |
| --- | --- |
| **Python** | 3.12 or newer. [uv](https://docs.astral.sh/uv/) downloads it for you if it is missing. |
| **Tooling** | [uv](https://docs.astral.sh/uv/getting-started/installation/) |
| **An LLM key** | Any OpenAI-compatible server: [Gemini](https://aistudio.google.com) (free tier), Groq, or a local Ollama. Tests and uploads need none. |
| **Tested on** | Python 3.12 with the versions pinned in `uv.lock` |

## Quick start

```bash
git clone https://github.com/GLAJK/student-helpdesk.git
cd student-helpdesk
uv sync
cp .env.example .env        # then paste YOUR key into .env. Never commit it.
uv run student-helpdesk ingest data/handbook/*
uv run student-helpdesk serve
```

The API is at <http://localhost:8000> and its interactive docs at <http://localhost:8000/docs>. Run `uv run student-helpdesk --help` for all commands.

## Usage

| Command | What it does |
| --- | --- |
| `student-helpdesk serve` | Starts the HTTP API on `127.0.0.1:8000` (`--host`, `--port`, `--reload`). `uv run fastapi dev` works too. |
| `student-helpdesk ingest FILE...` | Adds PDF, TXT or MD files. Every file goes through the same checks as `POST /documents`. `--json` prints machine-readable output. |
| `student-helpdesk documents` | Lists the documents we hold, with their ids and chunk counts. |
| `student-helpdesk ask "..."` | Answers one question and prints which documents were read. `--json` prints machine-readable output. |

### Ask from the terminal

```bash
uv run student-helpdesk ask "When is the last day to drop a course without a W?"
```

```text
The last day to drop a course without a "W" on the transcript is the end of week 3.

Read: registration_and_fees.md, exams_and_grading.md, housing.txt, library_and_labs.md
```

### Ask over HTTP

```bash
curl -F "file=@data/handbook/housing.txt" http://localhost:8000/documents
curl -X POST http://localhost:8000/ask -H "content-type: application/json" \
     -d '{"question": "What time does the gate close on Thursday?"}'
```

```json
{
  "question": "What time does the gate close on Thursday?",
  "answer": "The gate closes at midnight on Thursday.",
  "documents_used": ["housing.txt"]
}
```

### Use it from Python

```python
from student_helpdesk.core.config import get_settings
from student_helpdesk.container import build_components
from student_helpdesk.services.ask import AskService

settings = get_settings()
parts = build_components(settings)
service = AskService(parts.llm, parts.ask_prompt, parts.registry, settings)
print(service.ask("Can I pay the housing fee in installments?").text)
```

## API contract

Every endpoint, with every status code it can return, is in [`docs/RFC.md`](docs/RFC.md) section 7. In short:

| Method | Endpoint | Success | Errors |
| --- | --- | --- | --- |
| GET | `/health` | 200 | 405 |
| POST | `/ask` | 200 | 422, 503, 500 |
| POST | `/documents` | 201 (new) · 200 (already had it) | 413, 415, 422, 500 |
| GET | `/documents` | 200 | 500 |
| GET | `/documents/{id}/chunks` | 200 | 404, 422, 500 |

Every error looks like this:

```json
{"error": {"code": "unsupported_file", "message": "This file is named .pdf, but it is not a PDF.", "details": []}}
```

## What it does and does not do

- **No search yet.** `/ask` sends as many chunks as fit in `ASK_CONTEXT_CHARS`. With a handful of documents that works; with hundreds the right chunk may not fit. This is a documented non-goal (RFC section 3).
- **It cannot act.** It explains how to register or pay and who does it; it never registers or pays. The model only writes words, which is exactly what experiment 4 shows.
- **No login.** `serve` listens on `127.0.0.1` only. Put authentication in front of it before exposing it: see [SECURITY.md](SECURITY.md).
- **Text only.** Scanned PDFs, Word files and images are refused or unsupported.
- **Answers are only as good as the documents.** If the handbook is out of date, so is the answer.

## Documents

[`data/handbook/`](data/handbook) holds five fictional documents: registration and fees, exams and grading, housing, library and labs, and scholarships (a two-page PDF). Replace them with your own.

| Format | How it is read |
| --- | --- |
| `.pdf` | One block per page, so every chunk knows its page. Password-protected, damaged, over-long (`MAX_PDF_PAGES`) and text-less PDFs are refused. |
| `.md` | One block per `#` heading, and the heading stays in the text. |
| `.txt` | A short line in CAPITALS is a heading. Must be UTF-8. |

<details>
<summary><b>Settings</b></summary>

<br>

All settings are read from `.env` (see [`.env.example`](.env.example)) and checked when the app starts.

| Setting | Default | Meaning |
| --- | --- | --- |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | required | Any OpenAI-compatible server |
| `LLM_TIMEOUT_SECONDS` | 30 | The most one try may take |
| `LLM_MAX_RETRIES` | 1 | Tries after the first |
| `LLM_TEMPERATURE` | 0 | 0 gives the most likely words, the same answer every time |
| `ASK_CONTEXT_CHARS` | 12000 | Document text one `/ask` may send |
| `ASK_PROMPT_VERSION` | v1 | A folder in `src/student_helpdesk/prompts/ask/` |
| `MAX_UPLOAD_MB` / `MAX_PDF_PAGES` | 5 / 50 | Upload limits |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 800 / 120 | Chunking; overlap must be under half the size |
| `LOG_LEVEL` / `LOG_JSON` | INFO / false | Log detail and format |

</details>

## Project layout

```text
src/student_helpdesk/
  core/          settings, logging (structlog), errors, enums: used by every layer
  providers/     llm.py: the only code that imports `openai`
  prompts/       loader.py and prompts/<name>/<version>/*.md
  services/      file_checks, loaders, cleaning, chunking, ingestion, ask
  storage/       files.py (disk, random names) and registry.py (the index)
  api/           factory, routes, schemas, errors, limits, deps: the only HTTP code
  container.py   builds the long-lived objects once (API and CLI share it)
  cli.py         the student-helpdesk command
  main.py        `app`, for `fastapi dev` and `student-helpdesk serve`
experiments/     S1: four attempts that show where a bare LLM fails
docs/            RFC.md, S1_findings.md, CHECKLIST.md
data/handbook/   the sample documents
tests/           pytest suite (no key, no network)
scripts/         regenerates the sample PDF
```

## Troubleshooting

| Symptom | Likely cause and fix |
| --- | --- |
| `Configuration error. Check your .env file:` | A setting is missing or invalid; the message names it. Copy `.env.example` to `.env` and fill it in. |
| `The assistant is not available right now` (503) | The model server did not answer in time, or the key or URL is wrong. Check `LLM_*` in `.env`; for Ollama, check it is running. |
| `Only PDF, TXT, MD files are accepted.` (415) | The extension is not on the allowlist. |
| `This file is named .pdf, but it is not a PDF.` (415) | The content does not match the name. Export a real PDF. |
| `No text could be read from this file.` (422) | A scanned (image-only) PDF. OCR is not supported yet. |
| A new document is missing from the running API | The API reads the index at startup. Restart `serve` after `ingest`, or upload through `POST /documents`. |
| uv complains that Python 3.12 is required | Run `uv python install 3.12`, then `uv sync` again. |

Still stuck? [Open an issue](https://github.com/GLAJK/student-helpdesk/issues/new/choose) with the terminal output, and remove your key first.

## Notes

- `.env` holds your key and is in `.gitignore`; CI fails if it is ever tracked.
- Uploaded files and the index live in `data/uploads/`, which is also ignored.
- Logs contain ids, sizes and counts, never document text or questions.
- Answers are guidance, not official statements. Confirm important dates with Student Affairs.

## Development

```bash
uv sync                      # install runtime and dev dependencies
uv run ruff check .          # lint
uv run ruff format --check . # formatting
uv run pytest                # tests; the model is faked, uploads go to a temp folder
```

CI runs the same checks on every push. See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request, [`docs/RFC.md`](docs/RFC.md) for the design, and [SECURITY.md](SECURITY.md) to report a vulnerability. The course checklist, with the file that proves each item, is in [`docs/CHECKLIST.md`](docs/CHECKLIST.md).

## License

[MIT](LICENSE)
