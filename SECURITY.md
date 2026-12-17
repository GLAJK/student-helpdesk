# Security Policy

## Keys and uploads

- **Your API key lives in `.env` only.** `.env` is in `.gitignore`, and CI fails if it is ever tracked. If a key was committed by mistake, revoke it at the provider first, then remove it from the history.
- **Uploaded files are untrusted input.** The API accepts only PDF, TXT and MD, stops files over `MAX_UPLOAD_MB` while they are still arriving, checks that the first bytes match the claimed type, and stores every file under a random name. The name you upload is only ever shown, never used as a path.
- **Documents may contain personal data.** Logs record ids, sizes and counts, never document text or questions.
- **The API has no login.** `student-helpdesk serve` listens on `127.0.0.1` only. Put authentication in front of it before exposing it to a network.

## Supported versions

Only the latest commit on `main` is maintained.

## Reporting a vulnerability

Please do not open a public issue. Use **Security > Report a vulnerability** on this repository's page to report it privately. I will respond as soon as I can.
