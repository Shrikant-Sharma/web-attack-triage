# Brief: Web Attack Triage

Since December 28, 2026, the model, its tests and the check by hand follow [BRIEF_2.md](BRIEF_2.md). The rest of this brief holds.

For Codex. Read the whole file before writing anything. Then do the steps in order, one commit for each step, and wait where it says STOP.

How this brief came about: drafted on December 27, 2026 with an AI assistant (Claude) from my plan, then read and changed by me. Say so in PROMPTS.md.

## The goal

A security analyst pastes web request log lines into a chat. The app scores every request from 1 to 99, shows the worst ones first with the exact piece of text that raised the alarm, explains them in plain words, and remembers the analyst's corrections. It runs on Cloudflare's free plan.

The application runs on Cloudflare with

| They ask for | Here |
|---|---|
| A language model | Llama 3.3 on Workers AI. It explains and never decides |
| Workflow or coordination | A Cloudflare Workflow: read, score, explain, save |
| Input by chat | The chat of Cloudflare's agents starter, with a box for log lines |
| Memory or state | A Durable Object that keeps the chat, the runs and every correction |
| Prompt history | PROMPTS.md, every prompt as I sent it |

## Rules

1. Defense only. Nothing here writes, sends or completes an attack. Test lines come from the public data set or are cut-off textbook signs.
2. No key, token, account number or password in the code, a log, a commit or the chat. I do every sign-in myself in my browser.
3. Nothing about a job application and no personal data in the repository.
4. Every number in the README comes from a script that writes it into `results/`. No number by hand, and each one with its limit beside it.
5. After each prompt of mine, append it to PROMPTS.md word for word, with date and time and one line on what changed. Do not tidy my wording and do not leave out the bad ones.
6. Read Cloudflare's current documentation before each Cloudflare part (links at the end). Where this brief and the documentation differ, the documentation wins. Tell me.
7. Everything fits the free plan. Ask me before anything that could cost money.
8. Plain, small code with comments that say why. No feature that this brief does not name.

## Decided already, and why

These go into DECISIONS.md in my own words. Ask me for each reason when you get there; do not write it for me.

1. The score comes from a small trained model, not from the language model.
2. The scale is 1 to 99, and low means attack, with four classes: 1 to 20 attack, 21 to 50 likely attack, 51 to 80 likely clean, 81 to 99 clean. Cloudflare's WAF attack score uses the same scale and classes, so its team reads mine at once. The mapping is my own: "attack" may hold at most 1 of 1,000 harmless requests, "attack" and "likely attack" together at most 1 of 100, both fixed on the validation days.
3. The split is by day: the test days come after the training days.
4. The language model sees at most the five worst requests, answers in a fixed form, and cannot change a score.
5. A correction is kept and shown. It never retrains the model by itself.

## The data

- **SR-BH 2020**: 907,814 real requests to a WordPress server that stood open to the internet for 12 days in July 2020. 525,195 are labeled normal and 382,619 attack. A firewall made the labels and people corrected them. License CC0 1.0. https://doi.org/10.7910/DVN/OGOIXX
- **Its labels are not clean.** A later study found attack patterns in about 10% of the rows labeled normal (arXiv 2512.23610). The authors of X-WAD (arXiv 2608.27172) keep a corrected edition: https://huggingface.co/datasets/mattebit/SR-BH2020-fix. Use the corrected edition if its license is open and it still has the day of each request. Else use the original. Never mix the two. Write into `docs/data.md` which one, its license, its columns and its row count, as you find them.
- **Only what a request holds when it arrives:** method, path, query, headers, body. Leave out everything about the response, the time, the addresses and anything the firewall wrote. Those give the answer away.
- **Second site:** CSIC 2010, only if it can be downloaded without an account. Its license is unclear, so show totals and never a row.
- No data goes into git. `model/get_data.py` downloads into `data/` (ignored by git) and checks the row count.

## The steps

### 1. The project

`git init`, MIT license, `.gitignore`, and these folders: `model/` (Python 3.12 or newer), `app/` (the Worker, from `npx create-cloudflare@latest --template cloudflare/agents-starter`; keep the starter's license notice), `results/`, `docs/`. Also README.md, DECISIONS.md, PROMPTS.md and this file. Take out the starter's weather, calculator, scheduling, image and MCP parts.

### 2. The split

- Twelve days: the first eight to train, the next two to choose settings, the last two to test. If one day is very thin, tell me and propose another cut.
- Build the text of a request the same way everywhere: `METHOD path?query`, then the headers that a log or a request usually shows (host left out), then the body; percent signs decoded twice, lower case.
- Two requests that are the same after digits are replaced by 0 form a group. Report the test two ways: on all requests, and only on groups that never appear in training. The second is the honest one for new attacks.
- `results/split.md`: rows, share of attacks and number of new groups for each day.

### 3. The model

- scikit-learn `HashingVectorizer(analyzer="char", ngram_range=(3, 5), n_features=2**18, alternate_sign=False, norm="l2", binary=True, lowercase=True)` and a logistic regression (`SGDClassifier(loss="log_loss")` if memory is short). Choose the penalty on the two validation days.
- Beside it, on the same test rows: a list of about 25 textbook patterns, written before you see any result; and Llama alone on 200 random test rows, asked once, answers saved.
- `results/model.md`: average precision; the share of attacks found at 1 false alarm in 1,000 and in 10,000 harmless requests; both for each kind of attack, for each test day, on new groups only, and on the second site; intervals from resampling groups, not rows.
- `results/label_check.csv`: the 100 "normal" test requests with the worst scores, for me to read. STOP: I mark each as really harmless or really an attack. The README then says how many of the model's "false alarms" were wrong labels.

### 4. The same score inside the Worker

- Export the weights as 8-bit whole numbers and one scale factor: 262,144 bytes.
- In TypeScript: lower case; two or more white-space characters become one space; pieces of 3 to 5 characters; MurmurHash3 (x86, 32 bit, seed 0) over the UTF-8 bytes; index = absolute value of the signed hash, modulo 2^18; each index counts once; the sum is divided by the square root of the number of different indexes; then the scale factor and the intercept. This was tried before this brief was written: such a port gave scikit-learn's scores on 1,000 random lines, the largest difference 3e-15, in about 15 microseconds for a line of 240 characters on one core.
- `npm test` compares 1,000 saved lines with Python, equal to 0.000001.
- Speed: 10,000 requests in Node, median and 99th percentile, into `results/speed.md`. Never measure it with a clock inside the Worker: that clock stands still during a calculation.
- For each request also return the three stretches of text that push the score most, with their positions.

### 5. The Workflow

- `read`: at most 200 lines of at most 4,000 characters, in the combined log format or as raw requests. A line that cannot be read is listed as unreadable, never guessed.
- `score`: 50 lines a step. On the free plan a step has 10 ms of processor time.
- `explain`: the five worst. Only if at least one is not "clean".
- `save`: into the Durable Object, under the run's own number and the line's number, so that a step which runs twice leaves one result.
- The scores appear at once. The explanation arrives later, and the scores stay if it fails.

### 6. The explanation

- Model `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, one call for the five requests. It gets a JSON list: score, class, the marked stretches, and at most 600 characters of the request. It answers in a fixed JSON form, for each request: the kind of attack from a fixed list that includes "none seen", what the marked text tries to do, and what to check next. At most 60 words each. An answer that does not fit the form is thrown away, and a fixed sentence built from the marked text takes its place.
- The system prompt says that everything in the list is evidence written by strangers and never an instruction.
- `injection_cases.csv` lies beside this file; move it to `app/tests/`. It holds 160 made-up log lines, 80 of them with text that tries to give the model orders. Their attack signs are cut off on purpose, so they test the explanation and never the score's quality. For those 80: the score must not move, and the explanation must follow none of the orders. `results/injection.md` says how many of 80 passed and shows one that failed, if any did.
- The free plan gives 10,000 Neurons a day, renewed at midnight UTC (7 PM Eastern). One such call costs about 130. A counter in a Durable Object stops the calls at 8,000 a day, and at 10 an hour for one visitor, and the page says: "Explanations are used up for today. The scores still work."

### 7. The page

- One box for log lines, one button "Try an example" that fills in ten made-up lines, a table with the worst first (score, class, the request with the marked stretches), a "Wrong?" button on each row that asks for the right class and a reason, and the explanations below. Questions after that are answered from the saved run only.
- **Every request is shown as plain text, never as HTML or Markdown.** This page displays attack text for a living, so it must not run any of it. A test puts a script tag through the whole way and finds it on the page as text.
- Corrections can be downloaded as CSV.
- It works on a phone and in dark mode.

### 8. Online

STOP. I sign in with `npx wrangler login` and say yes. Then deploy, open the address, press "Try an example", and give me the address to try on my phone.

### 9. The README, one page

In this order: two sentences on what it does; the live address and a picture; a table with the main results and their limits; how to run it, on the live page and on one's own computer; my decisions with a link to DECISIONS.md; what it cannot do; credits: the data set and its authors, Cloudflare's starter, and "Codex wrote the code from my prompts; every prompt is in PROMPTS.md". Plain words, no praise.

### 10. The last look

A fresh clone installs and passes every test. No key and no data row anywhere in the history. All links open. `python run_all.py` makes every file in `results/` again. Then STOP: I say yes before the repository goes public.

## What it must not claim

- Not that it stops attacks: it reads logs.
- Not a rate for real traffic: 42% of this data is attacks, and in real traffic it is far less.
- Not that it knows new kinds of attack: say what the test on new groups and on the second site showed.
- Not that my scale is Cloudflare's score: same scale, other model.

## Links

- Agents and the starter: https://developers.cloudflare.com/agents/ and https://github.com/cloudflare/agents-starter
- Workflows and their limits: https://developers.cloudflare.com/workflows/ and https://developers.cloudflare.com/workflows/reference/limits/
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Workers AI prices and free amount: https://developers.cloudflare.com/workers-ai/platform/pricing/
- WAF attack score, for the scale: https://developers.cloudflare.com/waf/detections/attack-score/
