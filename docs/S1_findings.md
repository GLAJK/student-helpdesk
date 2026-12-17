# S1 findings: where each attempt failed

Run each experiment with your real key, then fill in what YOU saw (copy a short real example). The rule of the
assignment: write down **where each one failed**, not that it "worked".

| # | Attempt | Command | What happened (fill in) | Where it failed | What the model must NOT do alone |
| :-: | --- | --- | --- | --- | --- |
| 1 | No information | `uv run python -m experiments.01_no_information` | | e.g. invented a drop deadline with full confidence | Know our private facts |
| 2 | One document | `uv run python -m experiments.02_one_document` | | e.g. answered the library question from the fees file, or admitted "not in the document" | Know which document to read |
| 3 | All documents | `uv run python -m experiments.03_all_documents` | | note tokens_in per question; what breaks with 500 files? | Fit everything in every prompt |
| 4 | It "does" something | `uv run python -m experiments.04_action` | | e.g. said "You are registered" but nothing changed | Change anything: it only writes text |

## The idea we take into the design (S2)

1. Facts must come **from our documents**, found per question, not pasted whole -> ingestion + (later) search.
2. The answer must admit **"I don't have this"** instead of guessing -> `prompts/ask/v1/rules.md`, rule 2.
3. Actions must be done by **our code**, after a check, never by the model's words -> RFC non-goal for now.

## Date run / model used

(fill in)
