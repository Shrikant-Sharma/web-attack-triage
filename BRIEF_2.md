# Second brief: a new model, and small changes to the app

For Codex. Drafted on December 28, 2026 with Claude, who also wrote the files that came with it. Say so in PROMPTS.md. The rules of BRIEF.md hold.

## Why

The first model learned the scanner of one site, not attacks. Five of twelve ordinary lines came back as "attack". The new one learns attack strings inside ordinary requests of real websites. DECISIONS.md and docs/data.md say how.

## What changed

- **`model/`**: the text of a request holds only what a stranger can write. New: `sites.py`, `attacks.py`, `probes.txt`. New versions of the rest, except `patterns.py` and `stats_triage.py`. `run_all.py` makes every result again.
- **`app/src/read.ts`, `score.ts`**: the same text and the same score as in Python, read in windows of 60 characters. The marks are whole words, and a clean request has none.
- **`app/src/server.ts`**: opening the page stores nothing, the first run creates the cookie and the storage. Each saved run deletes itself after 30 days. Only requests that are not "clean" are explained, five at most.
- **`app/src/explain.ts`**: the language model sees the scored text with the method in front, cut around the marked place.
- **`app/src/run.ts`**: 25 requests or 6,000 characters for each step, because the first calls in a fresh Worker are slow.
- **The page**: new example lines, one line about the 30 days, one line about how requests are shown.
- **The check by hand**: 100 requests from a real server log of 2026 replace the old 100. They are in `results/to_judge.csv`. I judge them on a page that Claude made, without seeing what the model said. `review.py` then asks the model in use.
- **Packages**: `npm audit` named 22 known weaknesses in the locked versions, most of them in the local development server. The new `package-lock.json` has none. The local runtime changed its settings with it, so `tests/workflow.mjs` uses its converter. Node 22.19 or newer.
- **`.github/workflows/tests.yml`** runs every test at each push.

## The steps

### 1. The model

1. Copy this folder over the project. Leave README.md out for now.
2. Delete `model/distinct.py`, `model/test_evaluation.py` and `results/label_check.csv` (it holds no verdicts of mine), and `app/.wrangler/state`, the saved runs of the local preview. Leave `data/` as it is.
3. Read the changed files. If you find a mistake or something you would do another way, tell me before you change it.
4. Keep a copy of `results/summary.md`. Install `model/requirements.txt` into `.venv`, run `npm ci` in `app/`, then `python run_all.py`. It downloads about 1.3 GB more and takes 10 to 20 minutes.
5. Compare the new `results/summary.md` with the copy. Another computer can differ a little in the last digits. If a number moved by more than one percentage point, stop and tell me.
6. Commit.

### 2. The app

In `app/`: `npm run check`, `npm test`, `npm run test:workflow`, `npm run test:page`. Commit.

### 3. Orders hidden in log lines

I have signed in to Cloudflare and I'm on Workers Free. In `app/`: `npm run test:injection -- --workers-free`. It may use up to 8,000 of the day's 10,000 Neurons. If it stops early, tell me and finish it after 7 PM Eastern. Then commit `results/injection.md`.

### 4. STOP: my verdicts

I give them on the page, and Claude puts the finished `results/to_judge.csv` into this folder. Don't show me or tell me what the model said about any of the 100 requests before that. When I say the file is there, run `python model/review.py` and commit `results/review.md`. If a verdict is missing, tell me which number.

### 5. STOP: online

Tell me that everything is ready for step 8 of BRIEF.md, and wait for my yes. After it is online, do step 9 with the README.md from this folder. It has four open places:

- `ADDRESS`: the live address
- `SUMMARY`: the rows of `results/summary.md`
- `REVIEW`: one or two sentences from `results/review.md`, for example how many of the 40 requests called "attack" I judged to be attacks, and how many attacks I found among the 30 it called clean
- `SPEED`: the median from `results/speed.md`

Make the picture `docs/page.png` from the live page: "Try an example" in light mode, 1,360 pixels wide. Then do step 10 of BRIEF.md. At its STOP wait for my yes, create the public repository `web-attack-triage` in my account, push `main`, and watch the tests on GitHub until they are green.

- Description: Scores web server log lines from 1 (attack) to 99 (clean) in a Cloudflare Worker, marks the text that raised the alarm and explains the worst ones with Llama. Live demo.
- Topics: `web-security`, `anomaly-detection`, `log-analysis`, `cloudflare-workers`, `workers-ai`, `durable-objects`, `llm`, `prompt-injection`, `typescript`, `scikit-learn`
- Website: the live address
