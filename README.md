# Web Attack Triage

[![tests](https://github.com/Shrikant-Sharma/web-attack-triage/actions/workflows/tests.yml/badge.svg)](https://github.com/Shrikant-Sharma/web-attack-triage/actions/workflows/tests.yml)

Paste the lines of a web server's log. Every readable request gets a score from 1 (attack) to 99 (clean), the worst come first, and the text that raised the alarm is marked and explained in plain words. It reads logs and blocks nothing.

**Try it: [https://web-attack-triage.shrikant-sharma.workers.dev](https://web-attack-triage.shrikant-sharma.workers.dev)**

![The page with ten example lines](docs/page.png)

## Results

| Never in training | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Ordinary requests of 620 websites, flagged by mistake | 0.11% | 0.80% | 1.05% |
| The same requests with an ordinary value put in, flagged by mistake | 0.10% | 0.80% | 1.26% |
| 118 attack strings of GoTestWAF | 67% | 74% | 36% |
| 47 sentences of GoTestWAF that read like attacks, flagged by mistake | 3% | 10% | 3% |
| Attack strings of the openappsec collection, seven kinds counted the same | 85% | 91% | 45% |

The websites and attack collections were held out of training. Some websites sent identical requests. The last column is a plain list of 25 patterns, for comparison. No choice was made with the two GoTestWAF rows. The others were watched while I chose between versions, so they flatter the model a little. All tables, with intervals and by kind of attack: [results/model.md](results/model.md).

**A real server log of 2026.** 100 different requests, each judged by [one written rule](docs/evaluation.md#the-check-against-a-rule): 39 of the 40 that the model called “attack” were attacks, and 29 of the 30 it called “likely attack”. It also misses some. Of 30 drawn from the rest, 12 were probes, half of them requests for WordPress files. [The table](results/review.md).

The Worker gives the same scores as Python ([1,000 of 1,000](results/parity.md)). In the [local Node benchmark](results/speed.md), median scoring time was 30 microseconds per request.

## How it works

1. **Read.** The score sees only what a stranger can write: the address, the body, and header values with odd signs in them. An ordinary browser name is ignored.
2. **Score.** The request is read in windows of 60 characters. Each short piece of text has a weight, and the most suspicious window speaks for the request. The weights take about 524 KB and run in a Cloudflare Worker.
3. **Explain.** Llama 3.3 on Workers AI sees the five worst requests at most and says what they try to do. It can't change a score, so an order hidden in a log line can only spoil an explanation. [160 lines test that](results/injection.md).
4. **Correct.** An analyst can correct the class and give a reason. The correction and original score stay visible, and the list can be downloaded.

The model learned from ordinary requests of 1,833 real websites. Training uses each request as recorded, with an ordinary value put into it, and with an attack string put into the same kind of place. This makes the surrounding text a less reliable clue. Where everything comes from: [docs/data.md](docs/data.md). Why I built it this way: [DECISIONS.md](DECISIONS.md).

My first model learned the whole requests of a single scanned site and looked very good on that site's later days. In an [early spot check](DECISIONS.md), it called ordinary lines “attack”. It had learned what the scanner looks like, not what an attack looks like. I threw it out. The second had a smaller fault that a review of the code found: it took the form fields around our test attacks for a sign of an attack. [DECISIONS.md](DECISIONS.md) tells both stories.

## What it can't do

- It doesn't see passwords being guessed one by one, stolen sessions or floods of requests. Each request is judged alone.
- It doesn't know your site. A call for `/test.php` is a probe on one site and a page on another.
- Sentences with words from code can raise an alarm, such as a search for “select list from array”. So can the old `/cgi-bin/` addresses and some login forms.
- Some attacks pass, for example a database filter like `{"$ne": null}`, most LDAP strings, and many requests for the files of a program that the site doesn't run.
- The rates hold for the collections above. On your own traffic they will differ.
- 1 to 99 is the scale of Cloudflare's own attack score. The model behind it is mine, and the two have nothing else in common.

## Run it yourself

```sh
cd app
npm ci
npm run dev
```

Open the address it prints and choose **Try an example**. Local development uses fixed sentences for explanations. To use Workers AI, sign in with Wrangler and run `npm run dev:ai`. To train the model again: [docs/evaluation.md](docs/evaluation.md). To deploy it, sign in with `npx wrangler login` and run `npm run check && npx wrangler deploy`. Everything fits the free plan.

## Credits

Ordinary requests and test attacks from the [openappsec WAF comparison](https://github.com/openappsec/waf-comparison-project). Attack strings from [SR-BH 2020](https://huggingface.co/datasets/mattebit/SR-BH2020-fix), the [OWASP Core Rule Set](https://github.com/coreruleset/coreruleset), [HttpParamsDataset](https://github.com/Morzeux/HttpParamsDataset) and [SecLists](https://github.com/danielmiessler/SecLists). Tests from [GoTestWAF](https://github.com/wallarm/gotestwaf), CSIC 2010 and ECML/PKDD 2007. Server log from [secrepo.com](https://www.secrepo.com) by Mike Sconzo, CC BY 4.0. The app started from [Cloudflare's agents starter](https://github.com/cloudflare/agents-starter), [MIT license](app/LICENSE).

Codex and Claude wrote the code from my plan and my decisions. Every prompt to Codex is in [PROMPTS.md](PROMPTS.md).
