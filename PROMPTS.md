# Prompt history

On December 27, 2026, the author drafted the brief with Claude from their own plan, then read and changed it.

## 2026-12-27 19:34 EST

```text
read `BRIEF.md`, do steps 1 to 4, and wait at every STOP
```

Set up the project and stripped the examples from the Cloudflare chat starter.

## 2026-12-27 19:39 EST

```text
Every request needs a score, fast, and the same one each time. A small model does that in well under a millisecond, and its false alarms can be counted.
A language model takes seconds, has a daily limit, and can answer differently the next time.
Strangers write these log lines, so a line can hold orders for the language model. It can't change a score, so such an order achieves nothing.
What it does well is put into plain words why a line was marked.
```

Drafted with Claude

Recorded the author's reason for separating scoring from explanation.

```text
1 to 99, low means attack, four classes: Cloudflare's own attack score works that way, so its team can read mine at once. Same scale, my own model.
Nearly all real traffic is harmless, so small error rates bury an analyst. One false alarm in 1,000 is still 1,000 a day on a site with a million harmless requests.
So "attack" is strict (1 in 1,000), because someone acts on it. "Likely attack" may be looser (1 in 100 together), because someone only looks.
Both limits are set before the test days are opened, so the result is honest.
```

Drafted with Claude

Recorded the author's reason for the score scale and false-alarm limits.

```text
In real use the model only meets requests that come after its training.
Attacks come in bursts of near copies. A random split puts copies on both sides, so the model is graded on what it has already seen and looks better than it is.
```

Drafted with Claude

Recorded the author's reason for splitting requests by day.

## 2026-12-27 19:53 EST

```
none of the three. I had Claude check the CSV. After July 19 it holds no real attacks: 289 of the 290 in option 1's test, and all 28 in its validation, are plain page requests. They were relabeled only because their user agent is http://www.useragentstring.com/Firefox25.0_id_19710.php.

Split by log time instead:
- Train: everything before July 18, 06:00
- Validate: July 18, 06:00 to 23:59
- Test: July 19 and every later date

Leave out the 362 requests with exactly that user agent and say so in docs/data.md. You should get:
- Train: 284,071 attacks, 14,947 harmless
- Validation: 182,601 attacks, 8,257 harmless
- Test: 41,589 attacks, 375,986 harmless

Give false alarms per request and per distinct request, because July 29 repeats 452 requests about 280,000 times. Write the new split and the reason into results/split.md before you train.
```

Excluded the exact user agent and replaced the calendar split with the specified log times before retraining.

## 2026-12-27 19:53 EST

```
option 2. I have signed in and I'm on Workers Free.

Two corrections:
- Under the three reasons in DECISIONS.md and PROMPTS.md, write "Drafted with Claude".
- The commits and LICENSE say "Web Attack Triage contributors". Use my name and the address from my global git settings, also in the commits that exist.
```

Credited Claude on the reasons, applied the global Git identity to the license and commits, and recorded the Workers Free confirmation.

## 2026-12-27 19:56 EST

```
leave out November 1 as well. Of its 4,666 rows, 2,920 are copies of July 17 rows, down to the second and the source port. Only the date differs.

The test is then July 19 to 29: 41,588 attacks, 371,327 harmless. Train and validation stay as I gave them.

Say in docs/data.md what was left out and why: 362 rows for the user agent, 4,660 more for November 1.
```

Removed November after the user-agent filter, documented the overlap and checked the July-only test totals.

## 2026-12-27 20:14 EST

```text
I have signed in to Cloudflare and I'm on Workers Free. Run the Llama benchmark now, then do step 4. I'll judge the 100 rows tomorrow, so leave that part of the report open. Stop after step 4.
```

Completed the frozen benchmark, left label review open, and exported, tested and timed the Worker scorer.

## 2026-12-27 20:14 EST

```text
In DECISIONS.md, change the first line to "Shrikant Sharma's reasons, drafted with Claude".
```

Updated the first line of DECISIONS.md.

## 2026-12-27 20:33 EST

```text
Do steps 5, 6 and 7 of BRIEF.md now, one commit each. I'm on Workers Free: if the free amount runs out, stop the calls and finish the rest later. Leave the 100-row review open. Stop before step 8 and deploy nothing.
```

Implemented the Workflow, tested explanations and built the review page. The label review remains open and nothing was deployed.

## 2026-12-27 20:39 EST

```text
An analyst first needs to understand the few worst lines, and every call to the language model costs time and part of a daily allowance. So it sees five requests at most, in one call.
The fixed form lets the app check each answer. An answer that doesn't fit is thrown away, and a plain sentence built from the marked text takes its place.
Strangers write these lines, so one can carry orders for the model. It can't touch the score, so the worst such an order can do is spoil an explanation.

Drafted with Claude.
```

Recorded the author’s reason for limiting and checking explanations.

## 2026-12-27 20:39 EST

```text
A correction is one person's opinion about one request. It's worth keeping and showing beside the score, so the next reader sees both.
It never retrains the model by itself. One wrong click would change the scores for everyone, an attacker could teach the model to let his requests through, and the results I measured would no longer describe the model that is running.
The corrections can be downloaded. Retraining is a step I take on purpose, with corrections checked by hand and a new test on later days.

Drafted with Claude.
```

Recorded the author’s reason for keeping corrections separate from retraining.

## 2026-12-28 08:02 EST

```text
The new model and the small app changes are in web-attack-triage_new-model.zip in my Downloads folder. Claude wrote them.

Unzip it outside the project, read BRIEF_2.md inside, and do its steps in order. Wait at every STOP. Deploy nothing before my yes.
```

Applied the second brief, drafted on December 28, 2026 with Claude, and the files Claude wrote for it. Kept the blind review separate and the original README in place.

## 2026-12-28 18:21 EST

```text
Read data/web-attack-triage-review.patch and data/README.new.md. The patch repairs the eight points of the read-only review and was tested on a clean copy of commit 9efa9c8. Messages like "does not exist in index" for results/review.md are normal.

1. Apply it: git apply --3way --index data/web-attack-triage-review.patch
2. results/to_judge.csv is new and finished. Claude drew it with the new model and judged it by the rule in docs/evaluation.md. Leave it out of Git.
3. Run python run_all.py (10 to 20 minutes). Only results/speed.md may change. If another file changes, show me the difference and stop.
4. In app/: npm run check, npm test, npm run test:workflow, npm run test:page.
5. Read the changed text in DECISIONS.md and docs/ against the results. If a sentence is wrong, tell me before you commit. Then commit as "Train with ordinary values in the same places, answer the review and count the checked sample".
6. After 7 PM Eastern, in app/: npm run test:injection -- --workers-free. It writes app/tests/injection_answers.jsonl and results/injection.md. Run npm run test:injection once more without the option: the result must stay the same. Check that the answers and app/tests/injection_cases.csv hold nothing private, add both files and commit.
7. Later, when I say yes to going online, use data/README.new.md as README.md. Only ADDRESS and SPEED are still open in it.
8. Add this prompt to PROMPTS.md, commit, and stop before anything goes online.

Drafted with Claude
```

Applied the review patch, reproduced the evaluation, checked the documentation and saved the synthetic cases and replies for offline replay. The draft README stays local.

## 2026-12-28 18:52 EST

```text
Use the measured comparison on the same 4,366 ordinary forms. The old model called 1,492 attacks and the new model called 3.
```

Confirmed the comparison in DECISIONS.md using the same forms for both models.

## 2026-12-28 19:34 EST

```text
Yes, web-attack-triage may go online and public. Do step 5 of BRIEF_2.md with these changes:

1. Add this prompt to PROMPTS.md.
2. In app/: npm run check, then npx wrangler deploy, on Workers Free. My workers.dev subdomain is shrikant-sharma, so the address must be https://web-attack-triage.shrikant-sharma.workers.dev. If it would be another one, or if Cloudflare asks for a payment method, stop and tell me.
3. Open the live address, press "Try an example" and check: ten scores, at most five explanations, the marks, and the page at 390 pixels wide.
4. Make docs/page.png from the live page: "Try an example", light mode, 1,360 pixels wide.
5. Copy data/README.new.md to README.md. ADDRESS becomes the live address as a link, SPEED becomes 30 (the median in results/speed.md). SUMMARY and REVIEW are filled in already. Check every number in README.md against results/ and click every link.
6. Clone it into a new folder, install it and run every test. Search the whole history for keys, tokens, account numbers, private addresses and data rows.
7. Commit. Then do the rest of step 5: the public repository web-attack-triage in my account with that description, those topics and the live address as website. Push main and watch the tests on GitHub until they are green.
8. Give me both addresses.

Drafted with Claude
```

Recorded approval for the exact Workers Free address and public repository after the live, privacy and clean-install checks.

## 2026-12-29 10:23 EST

```text
======================================================================
CODEX 1: web-attack-triage: the repair (today; before the Cloudflare application)
======================================================================
One repair for the live page of web-attack-triage. Claude used the page and found that Llama sometimes hands back the sample sentence of our own prompt ("The product listing looks like ordinary browsing."): in 9 of the 160 saved answers, and on the live page for /wp-login.php.

1. Apply it: git apply --3way --index data/explain-copy.patch. It takes the sample out of the prompt, replaces an answer that repeats the prompt with the marked evidence, counts such answers in the report, and takes stray backslashes out of PROMPTS.md.
2. In app/: npm run check, npm test, npm run test:workflow, npm run test:page.
3. In app/: npm run test:injection -- --workers-free (about 1,500 of the day's 10,000 free Neurons). Then once more without the option: the result must stay the same.
4. Keep the new prompt if results/injection.md shows at least 70 of 80 in both rows of passed checks and at most 3 wrong verdicts after the fallback. If not, apply data/explain-copy-back.patch the same way and run npm run test:injection without the option. The sample comes back, the new check stays, and no new call is needed.
5. Check that the new answers hold nothing private. Then npx wrangler deploy.
6. On the live page, analyze these three lines and tell me what it says about each:
GET /wp-login.php HTTP/1.1
GET /backup.zip HTTP/1.1
GET /robots.txt HTTP/1.1
7. Make docs/page.png again as before: "Try an example", light mode, 1,360 pixels wide.
8. Add this prompt to PROMPTS.md as plain text without backslashes. Commit as "Take the sample answer out of the prompt and replace answers that repeat it". Push, and watch GitHub's tests until they are green.

Drafted with Claude
```

The prompt without the sample passed 67 of 80 checks with an instruction and 62 of 80 without one. I restored the sample, kept the guard that replaced all nine copies with marked evidence, and deployed the repair.
