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

The first command after installation checks the input files against fixed checksums and counts. Training needs several GB of temporary disk space in `data/`. The sparse blocks are removed after training. Each occurrence contributes its own training weight, even if its text is repeated. Local model weights and per-request files stay outside Git.

The [date split](../results/split.md) and [evaluation](../results/model.md) use the [request fields and grouping rules](data.md). The estimates describe the supplied labels. They do not measure live traffic.

## Llama benchmark

`model/review.py` freezes the random sample. It masks cookie and authorization headers, common sensitive fields, long opaque strings, email addresses and IPv4 addresses in text for display or remote evaluation. Masking can miss sensitive data. Keep all request files local except the approved benchmark inputs. Only the request string goes to the model. The local benchmark uses original features.

In `app/`, install the locked dependencies with `npm ci`. Run `node llama.mjs` to check the number of requests remaining offline. The user handles sign-in with `npx wrangler login`. [Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) uses a daily free allocation. Confirm the Workers Free plan and available allowance before running `node llama.mjs --workers-free` from `app/`. No deployment is required. It uses the [Workers AI REST API](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) through the active [Wrangler login](https://developers.cloudflare.com/workers/wrangler/commands/general/#auth-token). It requires one available account and keeps the login details in memory.

Each record is reserved locally before inference. A failed or interrupted attempt stays reserved to avoid asking twice. The local answer file records only numeric answers and marks invalid output as null. Run `python model/report.py` from the root to include the paired comparison.

## Review

Open `results/label_check.csv` locally as UTF-8 CSV. Treat the request column as untrusted plain text. Enter `harmless` or `attack` in each blank `verdict` cell. Keep the record IDs intact. Repeated lines are intentional. The script leaves an existing review in place and stops if the selected records change.
