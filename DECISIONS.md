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

## Why the first model had to go

The first model learned whole requests of one scanned site, and on that site's later days it looked very good. Then twelve ordinary lines went through it and five came back as "attack". It had learned what the scanner looks like, its browser name and its headers, not what an attack looks like.
A good number on the wrong test is worth nothing, so I started over.

Drafted with Claude.

## Ordinary requests from real websites

An attack is an ordinary request with something in it that doesn't belong. So the examples are made that way: requests recorded on 1,833 real websites, each once as it is and once with an attack string put into it.

I first wrote here that the two differ in nothing else. That was wrong. A review of the code found that the string often came with other form fields, and the script added those fields only to attacks. The model learned them.

Now each request stands there a third time, with an ordinary value put into the same kind of place. Both kinds of example can have the extra fields. The new model finds somewhat fewer attacks and raises fewer false alarms on ordinary forms and sentences.

Of the 20,000 requests with an ordinary value in [the test](results/model.md), 4,366 had that value put in a form. On those same forms the previous model called 1,492 “attack” and the new model called 3.

Drafted with Claude.

## Only what a stranger can write

The score reads the address, the body and odd header values. An ordinary browser name says nothing about an attack, and the first model leaned on it.
It also helps the explanation. An order to the language model that hides in an ordinary header never arrives.

Drafted with Claude.

## Windows of 60 characters

In a long request a short attack drowns among harmless text. So the request is read piece by piece, and its worst 60 characters decide.
In the test the share of attacks found is about the same in short and in very long requests. The same place is marked on the page, so the analyst sees at once what to look at.

Drafted with Claude.

## Websites apart

Pages of one website look alike. If a website stood in training and in the test, the model would be graded on pages it knows. So every website is in one part only.
The lines for "attack" and "likely attack" are set on 610 websites of their own, so neither the training nor the test can bend them.

Drafted with Claude.

## Tests kept for last

While I chose between versions, some tests were looked at again and again, and each look flatters the model. So three sets stayed closed until there was nothing left to choose: GoTestWAF, the contest set of 2007 and 24 days of a real server log.
They were opened, and later the training examples had to change (see above), so everything ran again. I made no choice with their numbers, but I can't call them unseen any more. They stand in the results as they came out, the bad ones too.

Drafted with Claude.
