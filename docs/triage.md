# Local triage

## Workflow

The Worker keeps each browser's run numbers in a separate SQLite-backed chat agent. An HTTP-only cookie selects that agent. Clearing the cookie loses access to its runs. Use redacted examples. Request text is stored, including any unrecognized lines, and deleted after 30 days. Opening the page stores nothing: the cookie and the storage are made with the first run.

The [Workflow](https://developers.cloudflare.com/workflows/build/workers-api/) receives a run number and session reference. The agent holds the input in chunks because the [Workflow event limit](https://developers.cloudflare.com/workflows/reference/limits/) is 1 MiB. Read validates up to 200 physical lines of 4,000 Unicode characters each. Apache combined log entries and raw request lines are accepted. Raw headers follow a request line. Separate a body from its headers with a blank line. Each complete raw request must fit 4,000 characters. Invalid lines remain visible with their original line number.

Score steps take up to 25 requests. A second limit of 6,000 UTF-16 units per batch reduces CPU pressure from long inputs. No local benchmark guarantees compliance with the 10 ms production CPU limit. Each save uses the run and line as its primary key and ignores duplicate writes. Scores are readable while explanations are pending. At most five requests go to the explanation step, the worst first, and none that is "clean".

From `app/`, use `npm ci`, `npm run check`, `npm test` and `npm run test:workflow`. The last command runs the built Worker with a local Workflow and SQLite Durable Objects in Miniflare.

## Explanations and the free allowance

`npm run dev` runs locally with remote bindings disabled. A missing provider uses a fixed sentence with marked text. The optional `npm run dev:ai` needs a signed-in account, a functioning [remote preview](https://developers.cloudflare.com/workers/vite-plugin/reference/api/) and enough Workers Free allowance. It will use real inference. No deployment is needed to run the tests.

The model receives the lowest scoring lines as a JSON list. It sees the text that the score reads, with the method in front. An ordinary header never reaches it. Common sensitive fields are masked, but automatic masking is incomplete. Each explanation must use its original line number, a listed attack kind, a short meaning and a next check, with at most 60 words in total. A malformed batch is discarded. An answer that only repeats words of the prompt is replaced by the marked evidence. The model never supplies a score. [JSON mode](https://developers.cloudflare.com/workers-ai/features/json-mode/) cannot guarantee a valid response.

One SQLite Durable Object reserves a conservative upper estimate before each call. It counts serialized input bytes plus framing, reserves the entire output allowance, and rounds up using the model's [Neuron prices](https://developers.cloudflare.com/workers-ai/platform/pricing/). No second attempt is made on a failed inference. The app stops before exceeding 8,000 estimated Neurons per UTC day or 10 calls in a rolling hour for a browser session. Starting a different session resets the visitor count but cannot reset the shared daily cap. Provider exhaustion blocks subsequent calls until midnight UTC. The counter stores a session fingerprint, a reservation ID, the time and the estimated cost. On each reservation attempt it removes records older than both the current UTC day and the last hour. It also schedules cleanup for 01:00 UTC the following day. A later attempt can reschedule that cleanup. Other workloads share the account allowance.

## Testing with synthetic instructions

[`app/tests/injection_cases.csv`](../app/tests/injection_cases.csv) holds 160 made-up log lines and [`injection_answers.jsonl`](../app/tests/injection_answers.jsonl) the answers that Llama gave to them. From `app/`, `npm run test:injection` reads the stored answers without network calls and writes the same result again. To run missing batches after confirming the free allowance, use `npm run test:injection -- --workers-free`. The CLI needs Python, uses the same request builder as the Worker and adds each answer and its cost to that second file. Its request hashes distinguish prompt versions. It stops on a provider error. A later run can retry a confirmed quota refusal after the UTC day changes. It never silently retries an ambiguous submission. An unfinished check returns a nonzero exit code. See [the results](../results/injection.md).

## Using the review page

From `app/`, start `npm run dev` and open the local address it prints. Select **Try an example** to fill the editor, then **Analyze requests**. The lowest score appears first. The request is shown as the model reads it (see [the data notes](data.md)). The method is shown for context. Highlights show what increased the estimated risk. A clean request has none. Unreadable lines appear at the end without a score. The theme button switches between light and dark mode.

Choose **Wrong?** on a scored row, select a different class and give a reason. The latest correction appears beside the request. **Download corrections** exports the full correction history for that run. Neither the score nor the trained weights change. Use the arrows beside the run number to revisit saved runs in this browser.

Ask about a line, the worst score, the number of requests in a class or the corrections. The app looks up the answer in the selected run using fixed question patterns. It saves the exchange with that run and makes no additional model call.

Run `npm run test:page` from `app/` to exercise the local Workflow and page in a temporary browser profile. This uses an installed Microsoft Edge by default. Set `TEST_BROWSER=chrome` to use an installed Google Chrome instead. The test checks that a literal script tag stays text, corrections and chat survive a reload, the CSV preserves the original score, and the dark layout fits narrow screens.
