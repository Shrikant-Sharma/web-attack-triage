# Local triage

## Workflow

The Worker keeps each browser's run numbers in a separate SQLite-backed chat agent. An HTTP-only cookie selects that agent. Clearing the cookie loses access to its runs. Use redacted examples. Request text is stored, including any unrecognized lines.

The [Workflow](https://developers.cloudflare.com/workflows/build/workers-api/) receives a run number and session reference. The agent holds the input in chunks because the [Workflow event limit](https://developers.cloudflare.com/workflows/reference/limits/) is 1 MiB. Read validates up to 200 physical lines of 4,000 Unicode characters each. Apache combined log entries and raw request lines are accepted. Raw headers follow a request line. Separate a body from its headers with a blank line. Each complete raw request must fit 4,000 characters. Invalid lines remain visible with their original line number.

Score steps take up to 50 requests. A second limit of 18,000 UTF-16 units per batch reduces CPU pressure from long inputs. No local benchmark guarantees compliance with the 10 ms production CPU limit. Each save uses the run and line as its primary key and ignores duplicate writes. Scores are readable while explanations are pending. Only the five lowest scores go to the explanation step and clean-only runs skip it.

From `app/`, use `npm ci`, `npm run check`, `npm test` and `npm run test:workflow`. The last command runs the built Worker with a local Workflow and SQLite Durable Objects in Miniflare.
