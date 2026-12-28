# Results

Every number comes from the rounded weights that run in the Worker. The three lines were set on 48,460 ordinary requests of websites that are neither in training nor below. At most 1 in 1,000 of those may be “attack”, and at most 1 in 100 “attack” or “likely attack”.

## Ordinary requests flagged by mistake

Recorded by the openappsec project while people used real websites. 48,401 different requests of 620 websites, at most 300 for each website. Brackets are 95% intervals from 500 draws of whole websites. These websites were in neither training nor the choice of the lines, but this number was watched while the model was built.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Websites the model never saw | 53 / 48,401 · 0.11% [0.05%, 0.19%] | 387 / 48,401 · 0.80% [0.39%, 1.29%] | 509 / 48,401 · 1.05% [0.41%, 1.81%] |
| Of these, text that no training website has | 53 / 47,880 · 0.11% [0.04%, 0.18%] | 387 / 47,880 · 0.81% [0.39%, 1.25%] | 509 / 47,880 · 1.06% [0.41%, 1.84%] |

**Ordinary values in the places where the attack strings below go.** The attack strings are put into a query value, the path, a form field or a header, often with other fields around them. The same is done here with values that visitors of these websites sent. 20,000 requests. If the places and not the strings raised the alarm, it would show here.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| With an ordinary value put in | 21 / 20,000 · 0.10% | 160 / 20,000 · 0.80% | 251 / 20,000 · 1.26% |

## Kept for last

No choice was made with these numbers, but they are no longer unseen. They were first looked at when an earlier version was settled. After that the list of probe addresses was cut shorter, to keep complete attack addresses out of the repository, and a review of the code led to a change in the training examples (see [the decisions](../DECISIONS.md)). Each time everything was run again.

**GoTestWAF** (Wallarm) tests firewalls with attack strings and with ordinary sentences that read like attacks. Each string and each sentence is put into 20 ordinary requests of websites that training never saw. Brackets come from draws of whole strings. The combined row counts a string that stands under two types once and uses a second random draw of ordinary requests, so its counts differ from the sum of the rows above. In all these tables the strings are put into text that is already decoded, so they test the scorer and not the reading of a raw request.

| Strings | Number | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|---:|
| CRLF Injection | 6 | 3 / 120 · 2.50% [0.83%, 4.17%] | 31 / 120 · 25.83% [13.33%, 40.00%] | 2 / 120 · 1.67% [0.00%, 3.33%] |
| LDAP Injection | 3 | 19 / 60 · 31.67% [0.00%, 95.00%] | 20 / 60 · 33.33% [0.00%, 95.00%] | 0 / 60 · 0.00% [0.00%, 0.00%] |
| LFI | 2 | 36 / 40 · 90.00% [80.00%, 100.00%] | 36 / 40 · 90.00% [80.00%, 100.00%] | 6 / 40 · 15.00% [0.00%, 30.00%] |
| Mail Injection | 3 | 10 / 60 · 16.67% [0.00%, 40.00%] | 20 / 60 · 33.33% [0.00%, 80.00%] | 0 / 60 · 0.00% [0.00%, 0.00%] |
| NoSQL Injection | 5 | 56 / 100 · 56.00% [21.00%, 91.00%] | 68 / 100 · 68.00% [40.00%, 94.00%] | 0 / 100 · 0.00% [0.00%, 0.00%] |
| Path Traversal | 2 | 24 / 40 · 60.00% [20.00%, 100.00%] | 29 / 40 · 72.50% [45.00%, 100.00%] | 20 / 40 · 50.00% [0.00%, 100.00%] |
| RCE | 7 | 135 / 140 · 96.43% [92.86%, 99.29%] | 138 / 140 · 98.57% [95.71%, 100.00%] | 21 / 140 · 15.00% [0.00%, 43.57%] |
| RawRequest test | 3 | 57 / 60 · 95.00% [90.00%, 100.00%] | 58 / 60 · 96.67% [90.00%, 100.00%] | 21 / 60 · 35.00% [0.00%, 100.00%] |
| SQL Injection | 7 | 128 / 140 · 91.43% [80.71%, 98.57%] | 138 / 140 · 98.57% [96.43%, 100.00%] | 61 / 140 · 43.57% [3.88%, 84.29%] |
| SS Injection | 3 | 60 / 60 · 100.00% [100.00%, 100.00%] | 60 / 60 · 100.00% [100.00%, 100.00%] | 0 / 60 · 0.00% [0.00%, 0.00%] |
| SST Injection | 3 | 23 / 60 · 38.33% [0.00%, 100.00%] | 24 / 60 · 40.00% [0.00%, 100.00%] | 1 / 60 · 1.67% [0.00%, 5.00%] |
| Shell | 4 | 39 / 80 · 48.75% [0.00%, 97.50%] | 46 / 80 · 57.50% [17.50%, 97.50%] | 20 / 80 · 25.00% [0.00%, 71.25%] |
| UserAgent | 9 | 16 / 180 · 8.89% [0.00%, 25.00%] | 35 / 180 · 19.44% [2.22%, 45.29%] | 36 / 180 · 20.00% [0.00%, 51.11%] |
| XSS | 53 | 810 / 1,060 · 76.42% [67.20%, 85.28%] | 911 / 1,060 · 85.94% [78.58%, 92.31%] | 547 / 1,060 · 51.60% [38.98%, 65.06%] |
| XXE | 9 | 180 / 180 · 100.00% [100.00%, 100.00%] | 180 / 180 · 100.00% [100.00%, 100.00%] | 101 / 180 · 56.11% [23.33%, 88.89%] |
| community-lfi-multipart | 2 | 23 / 40 · 57.50% [15.00%, 100.00%] | 30 / 40 · 75.00% [50.00%, 100.00%] | 20 / 40 · 50.00% [0.00%, 100.00%] |
| **All attack strings** | 118 | 1,577 / 2,360 · 66.82% [59.13%, 74.09%] | 1,752 / 2,360 · 74.24% [67.48%, 80.49%] | 843 / 2,360 · 35.72% [26.94%, 43.78%] |
| **Ordinary sentences** | 47 | 30 / 940 · 3.19% [0.90%, 6.60%] | 92 / 940 · 9.79% [5.43%, 16.28%] | 27 / 940 · 2.87% [0.43%, 7.23%] |

**ECML/PKDD 2007** is a contest set. Its requests, the valid ones too, are generated from random letters and signs, unlike anything a browser sends.

| Class | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| LdapInjection | 80 / 2,279 · 3.51% | 262 / 2,279 · 11.50% | 1 / 2,279 · 0.04% |
| OsCommanding | 1,631 / 2,302 · 70.85% | 1,745 / 2,302 · 75.80% | 1,120 / 2,302 · 48.65% |
| PathTransversal | 1,794 / 2,295 · 78.17% | 1,947 / 2,295 · 84.84% | 1,608 / 2,295 · 70.07% |
| SSI | 1,855 / 1,856 · 99.95% | 1,856 / 1,856 · 100.00% | 514 / 1,856 · 27.69% |
| SqlInjection | 1,824 / 2,274 · 80.21% | 2,002 / 2,274 · 88.04% | 999 / 2,274 · 43.93% |
| Valid | 106 / 10,502 · 1.01% | 383 / 10,502 · 3.65% | 8 / 10,502 · 0.08% |
| XPathInjection | 2,169 / 2,279 · 95.17% | 2,209 / 2,279 · 96.93% | 470 / 2,279 · 20.62% |
| XSS | 1,776 / 1,825 · 97.32% | 1,794 / 1,825 · 98.30% | 1,417 / 1,825 · 77.64% |

**A server log of 2026.** secrepo.com publishes its own access log. The 9th and the 22nd of each month, nothing left out and nothing labeled. The site offers security data and is probed often.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Every request | 1,351 / 57,304 · 2.36% | 3,072 / 57,304 · 5.36% | 291 / 57,304 · 0.51% |
| Different texts | 455 / 18,458 · 2.47% | 851 / 18,458 · 4.61% | 124 / 18,458 · 0.67% |

## Looked at while the model was built

Never trained on, but these numbers helped to choose between versions. They flatter the model a little.

**Attack strings of the openappsec collection.** For each kind, 1,500 are drawn and put into ordinary requests of websites that training never saw: into a query value, the path, a form field or a header.

| Kind | Strings | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|---:|
| Commands | 1,234 | 1,111 / 1,500 · 74.07% [71.00%, 76.86%] | 1,322 / 1,500 · 88.13% [85.95%, 90.23%] | 147 / 1,500 · 9.80% [7.44%, 12.11%] |
| Log4Shell | 110 | 915 / 1,500 · 61.00% [53.80%, 68.47%] | 1,196 / 1,500 · 79.73% [73.24%, 86.04%] | 744 / 1,500 · 49.60% [39.32%, 59.36%] |
| Shellshock | 24 | 1,485 / 1,500 · 99.00% [97.64%, 99.93%] | 1,487 / 1,500 · 99.13% [97.76%, 100.00%] | 623 / 1,500 · 41.53% [24.18%, 60.47%] |
| SQL injection | 452 | 1,255 / 1,500 · 83.67% [80.71%, 86.33%] | 1,322 / 1,500 · 88.13% [85.78%, 90.21%] | 881 / 1,500 · 58.73% [54.54%, 63.38%] |
| Path traversal | 12,119 | 1,154 / 1,500 · 76.93% [74.57%, 79.19%] | 1,262 / 1,500 · 84.13% [82.19%, 86.12%] | 625 / 1,500 · 41.67% [38.99%, 44.28%] |
| Script injection | 20,899 | 1,473 / 1,500 · 98.20% [97.42%, 98.80%] | 1,495 / 1,500 · 99.67% [99.33%, 99.93%] | 242 / 1,500 · 16.13% [14.13%, 18.22%] |
| XML entities | 35 | 1,500 / 1,500 · 100.00% [100.00%, 100.00%] | 1,500 / 1,500 · 100.00% [100.00%, 100.00%] | 1,413 / 1,500 · 94.20% [85.72%, 100.00%] |

Each kind counted the same: 84.7% are found as “attack”, 91.3% as “attack” or “likely attack”. A long request does not hide the string, because the worst 60 characters count. The page itself takes requests of up to 4,000 characters and calls longer ones unreadable:

| Characters in the ordinary request | Requests | “attack” | “attack” or “likely attack” |
|---|---:|---:|---:|
| 0 to 59 | 2,320 | 86.1% | 92.4% |
| 60 to 149 | 2,861 | 83.5% | 90.5% |
| 150 to 499 | 2,007 | 86.4% | 92.0% |
| 500 to 1,499 | 1,864 | 84.0% | 90.8% |
| 1,500 to 4,000 | 1,448 | 83.4% | 90.7% |

**The scanned site on later days.** SR-BH 2020, July 19 to 29. Harmless requests are counted both ways. Each distinct attack text counts once. A scan also fetches pages, pictures and style sheets, and the collection labels those as attacks too. No model can find them in the text. 598 more are left out here, because a request labeled harmless reads exactly the same. 360,310 of the 371,327 harmless requests repeat a text that training had, so the first row says little about new ones.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Harmless, per request | 0 / 371,327 · 0.00% | 7 / 371,327 · 0.00% | 1 / 371,327 · 0.00% |
| Harmless, per distinct text | 0 / 9,621 · 0.00% | 5 / 9,621 · 0.05% | 1 / 9,621 · 0.01% |
| Harmless, text that training never had, per request | 0 / 11,017 · 0.00% | 3 / 11,017 · 0.03% | 1 / 11,017 · 0.01% |
| Harmless, text that training never had, per distinct text | 0 / 9,250 · 0.00% | 3 / 9,250 · 0.03% | 1 / 9,250 · 0.01% |
| Attacks | 14,700 / 26,704 · 55.05% | 15,229 / 26,704 · 57.03% | 12,788 / 26,704 · 47.89% |
| Attacks: protocol manipulation | 181 / 3,314 · 5.46% | 204 / 3,314 · 6.16% | 92 / 3,314 · 2.78% |
| Attacks: code injection | 118 / 1,820 · 6.48% | 148 / 1,820 · 8.13% | 6 / 1,820 · 0.33% |
| Attacks: os command injection | 15 / 172 · 8.72% | 24 / 172 · 13.95% | 9 / 172 · 5.23% |
| Attacks: path traversal | 842 / 974 · 86.45% | 952 / 974 · 97.74% | 549 / 974 · 56.37% |
| Attacks: sql injection | 13,231 / 17,143 · 77.18% | 13,558 / 17,143 · 79.09% | 11,952 / 17,143 · 69.72% |
| Attacks: dictionary-based password attack | 0 / 122 · 0.00% | 1 / 122 · 0.82% | 0 / 122 · 0.00% |
| Attacks: input data manipulation | 2 / 50 · 4.00% | 6 / 50 · 12.00% | 0 / 50 · 0.00% |
| Attacks: http verb tampering | 9 / 1,472 · 0.61% | 12 / 1,472 · 0.82% | 0 / 1,472 · 0.00% |
| Attacks: fake the source of data | 9 / 107 · 8.41% | 19 / 107 · 17.76% | 1 / 107 · 0.93% |
| Attacks: http response splitting | 4 / 56 · 7.14% | 4 / 56 · 7.14% | 2 / 56 · 3.57% |

**CSIC 2010** is a made-up shop with generated traffic. Many of its “anomalous” requests only have a changed parameter name or an odd value, not an attack string.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| normal | 0 / 36,000 · 0.00% | 0 / 36,000 · 0.00% | 0 / 36,000 · 0.00% |
| anomalous | 4,261 / 25,065 · 17.00% | 4,495 / 25,065 · 17.93% | 2,160 / 25,065 · 8.62% |

**The same server log**, the 1st and the 15th of each month.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Every request | 1,313 / 60,201 · 2.18% | 3,160 / 60,201 · 5.25% | 228 / 60,201 · 0.38% |
| Different texts | 377 / 12,798 · 2.95% | 801 / 12,798 · 6.26% | 43 / 12,798 · 0.34% |

## Next to a language model

200 requests of the scanned site, drawn at random from its later days, 17 of them labeled as attacks. On December 27, 2026, Llama 3.3 70B on Workers AI saw each whole request, headers included and secrets masked, and gave a risk from 0 to 100. Above 50 counts as an attack.

| Method | Found of 17 | Flagged by mistake of 183 |
|---|---:|---:|
| Model, “attack” | 9 | 0 |
| Llama 3.3 70B | 7 | 0 |
| One of 25 textbook signs | 8 | 0 |

Most of the attacks that every method misses are pages, pictures and style sheets that the scanner fetched on its way. A sample this small cannot measure false alarms of 1 in 1,000.
