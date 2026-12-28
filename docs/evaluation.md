# Making the results again

Python 3.12 or newer and Node 22.19 or newer. The first run downloads about 1.7 GB into `data/` and needs about 4 GB of memory.

```sh
python -m pip install -r model/requirements.txt
cd app && npm ci && cd ..
python run_all.py
```

It runs these steps in order. Each can also be started alone.

| Step | What it does |
|---|---|
| `model/get_data.py` | downloads the collections and checks them |
| `model/split.py` | reads SR-BH 2020 and splits it by time, [results/split.md](../results/split.md) |
| `model/sites.py` | reads the recordings and gives each website to one part |
| `model/train.py` | makes the examples and fits the weights |
| `model/export.py` | rounds the weights to one byte each, sets the three lines, writes the Worker's files and the numbers that the TypeScript tests compare |
| `model/report.py` | [results/model.md](../results/model.md) and the short table of the README |
| `model/review.py` | writes `results/to_judge.csv`, and after it is filled in, [results/review.md](../results/review.md) |
| tests, `npm run benchmark` | [results/parity.md](../results/parity.md) and [results/speed.md](../results/speed.md) |

The same computer gives the same files each time. Another computer can differ in the last digits of the weights, and so in a few scores.

## The model

Character pieces of 2 to 4 signs, hashed into 524,288 places (`HashingVectorizer`), and a logistic regression fitted by averaged stochastic gradient descent, 6 passes (`SGDClassifier`). A window's margin is the sum of the weights of its different pieces, divided by the square root of their number plus 20, plus the intercept. The window with the highest margin speaks for the request.

The settings were chosen on attack strings held back from training, once at random and once by leaving out a whole source. Size and step of the window, the lengths of the pieces and the number of places were compared there, not on the test websites.

## The three lines

All 48,460 ordinary requests of the 610 websites for this step are scored with the rounded weights. "Attack" starts above the margin that at most 1 in 1,000 of them exceeds, "likely attack" above 1 in 100, "likely clean" above 1 in 10. Inside each class the score follows the margin.

## The check against a rule

`results/to_judge.csv` holds 100 different requests from a real log of 2026: 40 that the model calls "attack", 30 "likely attack" and 30 from the rest, in random order and without the model's answer. Each gets `attack` or `harmless` in the last column. Then `python model/review.py` counts. The script waits while every verdict is blank. It checks for missing numbers, duplicates and unfilled verdicts, and it stops if the sheet is not the sample that this model draws from this log. The sheet stays out of the repository because it holds complete attack addresses.

One rule decides each verdict. An attack is a request that only makes sense for someone looking for a way in: it asks for a secret file or for a program that this site does not run, or it carries code. secrepo.com serves files for download. In the sampled logs, no request for a path ending in `.php` received a successful response. The rule treats those requests as probes on this site. A request that a visitor, a search engine or an old link could send is harmless.

The author judged a first sheet and then handed the task to Claude. After the training examples changed, a new sheet was drawn. Claude judged it by the rule before it saw what the new model says about each request. It knew the answers of the earlier model for some of them.

## The comparison with a language model

`data/llama_answers.jsonl` holds the answers that Llama 3.3 70B gave on December 27, 2026, to 200 requests of the scanned site, with secrets masked and no label or score shown. `app/llama.mjs` asked for them once, with the request text of the first model. Without that file the report leaves the section out.
