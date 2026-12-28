# Reproducing the local evaluation

From the repository root, use Python 3.12 or newer and a virtual environment. The recorded run used Python 3.13. Run the following in order.

```sh
python -m pip install -r model/requirements.txt
python model/get_data.py
python model/split.py
python model/train.py
python model/score.py
python model/report.py
python model/review.py
python -m unittest discover -s model
```

The first command after installation checks the input files against fixed checksums and counts. Training needs several GB of temporary disk space in `data/`. The sparse blocks are removed after training. Each occurrence contributes its own training weight, even if its text is repeated. The full-precision model and all request-level files stay outside Git. The Worker contains the signed 8-bit weights, scale, intercept and frozen cutoffs.

The [date split](../results/split.md) and [evaluation](../results/model.md) use the [request fields and grouping rules](data.md). The estimates describe the supplied labels. They do not measure live traffic.

## Llama benchmark

`model/review.py` freezes the random sample. It masks cookie and authorization headers, common sensitive fields, long opaque strings, email addresses and IPv4 addresses in text for display or remote evaluation. Masking can miss sensitive data. Keep all request files local except the approved benchmark inputs. Only the request string goes to the model. The local benchmark uses original features.

In `app/`, install the locked dependencies with `npm ci`. Run `node llama.mjs` to check the number of requests remaining offline. The user handles sign-in with `npx wrangler login`. [Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) uses a daily free allocation. Confirm the Workers Free plan and available allowance before running `node llama.mjs --workers-free` from `app/`. No deployment is required. It uses the [Workers AI REST API](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) through the active [Wrangler login](https://developers.cloudflare.com/workers/wrangler/commands/general/#auth-token). It requires one available account and keeps the login details in memory.

Each record is reserved locally before inference. A failed or interrupted attempt stays reserved to avoid asking twice. The local answer file records only numeric answers and marks invalid output as null. Run `python model/report.py` from the root to include the paired comparison.

## Review

Open `results/label_check.csv` locally as UTF-8 CSV. Treat the request column as untrusted plain text. Enter `harmless` or `attack` in each blank `verdict` cell. Keep the record IDs intact. Repeated lines are intentional. The script leaves an existing review in place and stops if the selected records change.

## Worker scoring

Use Node with native TypeScript support. The timing report records the version used. From the repository root, run `python model/export.py` after `model/score.py`. The exporter rounds each weight to the nearest signed integer using one symmetric scale, the largest absolute weight divided by 127. It preserves the intercept and thresholds. The additional full-precision comparison file is local to the test environment.

In `app/`, run the following in PowerShell.

```powershell
npm ci
npm run check
$env:WRITE_PARITY = "1"
npm test
npm run benchmark
```

The tests compare Python and TypeScript using the same weights at each precision. [The comparison](../results/parity.md) reports rounding effects separately. Without private inputs, `npm test` still checks the scoring rules and the saved Python expectations for 1,000 constructed strings. It explicitly skips the held-out comparison until the exporter supplies the local inputs. The [timing report](../results/speed.md) uses only Node.

The Worker loads the [binary as an ArrayBuffer](https://developers.cloudflare.com/workers/vite-plugin/reference/non-javascript-modules/). Its synchronous `ChatAgent.scoreRequest(text)` accepts the canonical request text described in [data notes](data.md). It returns the raw margin, score, class label, distinct feature count and strongest non-overlapping positive spans. Slice the supplied string at the returned start and end offsets to reproduce the evidence. No request is sent to a language model by this function.
