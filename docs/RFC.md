# RFC-001: Delta University Student Helpdesk

Status: accepted for S1-S4. Owner: (your team).

## 1. Problem

Students ask Student Affairs the same questions all day (drop deadlines, fees, housing, exam rules). The answers exist
in PDFs and Word-style handbooks, but nobody reads 60 pages to find one date. An LLM alone invents answers
(see `docs/S1_findings.md`). We need an assistant that answers **only from the university's documents**.

## 2. Goals

- G1. Answer a student's question in Arabic or English from uploaded university documents.
- G2. Say "I don't have this information" instead of guessing.
- G3. Let staff upload PDF / TXT / MD documents safely.
- G4. Start with one command, and fail at startup, with a clear message, if configuration is wrong.
- G5. Offer the same abilities from the terminal (`student-helpdesk ingest`, `ask`) as over HTTP.

## 3. Non-goals (not now, on purpose)

- N1. No search or ranking yet: `/ask` puts as many chunks as fit in the prompt (`ASK_CONTEXT_CHARS`). Known limit.
- N2. No actions: it cannot register, pay or cancel. It explains the steps and who does them.
- N3. No login, no roles, no database (documents are listed in `data/uploads/index.json`).
- N4. No scanned (image-only) PDFs, no Word files, no OCR.
- N5. No chat memory: each question stands alone.

## 4. Requirements (each has a source)

| ID | Requirement | Source |
| --- | --- | --- |
| R1 | Answers must come from the documents; unknown -> honest "don't know" | Student Affairs head: "a wrong deadline costs a student a semester" |
| R2 | Arabic and English questions | Student survey: most ask in Arabic |
| R3 | Uploads limited to PDF, TXT, MD; max 5 MB; max 50 pages | IT policy: no executables on university servers |
| R4 | File content must match its name | Security review: renamed .exe files |
| R5 | Uploaded file names never become disk paths | Security review: path traversal |
| R6 | No keys in the repository | IT policy; course rule |
| R7 | One timeout on every LLM call | Ops: a hanging model must not hang the API |
| R8 | Same file twice = one copy | Registrar: staff re-upload the same handbook often |

(Replace sources with your real interviews/documents when you adapt this.)

## 5. Constraints: who can be hurt

| Who | How | Our answer |
| --- | --- | --- |
| A student | acts on a wrong date | R1: grounded answer, "I don't know" allowed |
| The university | a private document leaks into logs | log ids and counts only, never text or questions |
| The server | huge or hostile upload | size cap while streaming, allowlist, magic bytes, random name |
| The budget | model called with all text every time | `ASK_CONTEXT_CHARS` cap, token counts logged |
| Everyone | the model server is down or slow | timeout, one retry, 503 with a safe message |

## 6. Architecture

```
api  ->  services  ->  providers (LLM)      prompts (files, versioned)
              \->  storage (files, registry)
every layer  ->  core (settings, logging, errors, enums)
```

`container.py` is the composition root: it builds the file store, registry, LLM client and prompt once. The API's
lifespan and the command line (`cli.py`) both use it, so they always agree. `cli.py` and `main.py` are entry points
and sit outside the layers.

Rules: calls only go in the direction of the arrows. Only `providers/llm.py` imports `openai`. Only `api/` imports
FastAPI. Only `storage/` touches paths and the JSON index. Services raise `core.errors`; only `api/errors.py` turns
them into HTTP.

Settings: `pydantic-settings`, validated at startup (`core/config.py`). Logs: `structlog` (`core/logging.py`).
Provider: one class, `OpenAICompatibleLLM`, one explicit timeout. Objects that are expensive or shared (file store,
registry, LLM client, prompt) are built once in the `lifespan` and handed to routes with `Depends`.

## 7. API contract

One error shape for every failure: `{"error": {"code": "...", "message": "...", "details": [{"field": "...", "problem": "..."}]}}`.

| Method | Endpoint | Purpose | Success | Every error it can return |
| --- | --- | --- | --- | --- |
| GET | `/health` | Is the service up? | 200 | 405 wrong method |
| POST | `/ask` | Answer a question from the documents | 200 | 422 `validation_error` (question missing, <3 or >500 chars) · 503 `unavailable` (model down or timed out) · 500 `internal_error` |
| POST | `/documents` | Upload a document | 201 created · 200 already had it | 413 `file_too_large` · 415 `unsupported_file` (type, content mismatch, password/damaged PDF, not UTF-8) · 422 `empty_document` (no text) or `validation_error` (no file part) · 500 |
| GET | `/documents` | List documents | 200 | 500 |
| GET | `/documents/{id}/chunks` | Show a document's chunks | 200 | 404 `not_found` · 422 `validation_error` (id is not 32 hex chars) · 500 |

Any unknown URL: 404 `http_error`. Wrong method: 405 `http_error`. Schemas live in `api/schemas.py`; `/docs` shows them.

## 8. Ingestion rules (S4)

1. Name: keep only the last path part, replace unsafe characters. Shown to people, **never** used as a path.
2. Type: extension must be in `DocumentType` (pdf, txt, md).
3. Save as `<random uuid>.<ext>`, streaming in 64 KB blocks, stop the moment size passes `MAX_UPLOAD_MB`.
   A middleware also stops oversized requests before they reach the route.
4. Check the first bytes: PDF must start with `%PDF-`; text must be UTF-8 with no zero bytes.
5. Load keeping the source: PDF -> one block per page; MD/TXT -> one block per heading.
6. Clean: Unicode NFKC, remove invisible characters and Arabic tatweel, keep paragraph breaks.
7. Chunk each block separately: 800 characters, 120 overlap, preferring paragraph/sentence breaks.
8. Same SHA-256 = same document (200, no copy). Any failure deletes the saved file.

## 9. Open questions

- Which real documents will the university give us, and in what formats?
- When does N1 (no search) start to hurt? Measure with 5 vs 50 documents, then design search.
