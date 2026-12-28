Shrikant Sharma's reasons, drafted with Claude

## Who decides the score

Every request needs a score, fast, and the same one each time. A small model does that in well under a millisecond, and its false alarms can be counted.
A language model takes seconds, has a daily limit, and can answer differently the next time.
Strangers write these log lines, so a line can hold orders for the language model. It can't change a score, so such an order achieves nothing.
What it does well is put into plain words why a line was marked.

Drafted with Claude

## The scale and false alarms

1 to 99, low means attack, four classes: Cloudflare's own attack score works that way, so its team can read mine at once. Same scale, my own model.
Nearly all real traffic is harmless, so small error rates bury an analyst. One false alarm in 1,000 is still 1,000 a day on a site with a million harmless requests.
So "attack" is strict (1 in 1,000), because someone acts on it. "Likely attack" may be looser (1 in 100 together), because someone only looks.
Both limits are set before the test days are opened, so the result is honest.

Drafted with Claude

## Testing on later days

In real use the model only meets requests that come after its training.
Attacks come in bursts of near copies. A random split puts copies on both sides, so the model is graded on what it has already seen and looks better than it is.

Drafted with Claude

## What the language model sees

An analyst first needs to understand the few worst lines, and every call to the language model costs time and part of a daily allowance. So it sees five requests at most, in one call.
The fixed form lets the app check each answer. An answer that doesn't fit is thrown away, and a plain sentence built from the marked text takes its place.
Strangers write these lines, so one can carry orders for the model. It can't touch the score, so the worst such an order can do is spoil an explanation.

Drafted with Claude.

## Keeping corrections

A correction is one person's opinion about one request. It's worth keeping and showing beside the score, so the next reader sees both.
It never retrains the model by itself. One wrong click would change the scores for everyone, an attacker could teach the model to let his requests through, and the results I measured would no longer describe the model that is running.
The corrections can be downloaded. Retraining is a step I take on purpose, with corrections checked by hand and a new test on later days.

Drafted with Claude.
