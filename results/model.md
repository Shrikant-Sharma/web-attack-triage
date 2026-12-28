# Results

Every number comes from the rounded weights that run in the Worker. The three lines were set on 48,460 ordinary requests of websites that are neither in training nor below. At most 1 in 1,000 of those may be “attack”, and at most 1 in 100 “attack” or “likely attack”.

## Ordinary requests flagged by mistake

Recorded by the openappsec project while people used real websites. 48,401 different requests of 620 websites, at most 300 for each website. Brackets are 95% intervals from 500 draws of whole websites. These websites were in neither training nor the choice of the lines, but this number was watched while the model was built.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Websites the model never saw | 32 / 48,401 · 0.07% [0.03%, 0.11%] | 307 / 48,401 · 0.63% [0.37%, 0.97%] | 509 / 48,401 · 1.05% [0.41%, 1.81%] |

## Looked at once, after the model was settled

No choice was made with these numbers. After the first look only the list of probe addresses was cut shorter, to keep complete attack addresses out of the repository, and everything was run again.

**GoTestWAF** (Wallarm) tests firewalls with attack strings and with ordinary sentences that read like attacks. Each string and each sentence is put into 20 ordinary requests of websites that training never saw. Brackets come from draws of whole strings. The combined row uses a second random draw of ordinary requests for the same strings, so its counts can differ from the sum of the rows above.

| Strings | Number | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|---:|
| CRLF Injection | 6 | 39 / 120 · 32.50% [28.33%, 37.50%] | 57 / 120 · 47.50% [38.73%, 55.87%] | 1 / 120 · 0.83% [0.00%, 2.50%] |
| LDAP Injection | 3 | 26 / 60 · 43.33% [5.00%, 100.00%] | 27 / 60 · 45.00% [10.00%, 100.00%] | 0 / 60 · 0.00% [0.00%, 0.00%] |
| LFI | 2 | 37 / 40 · 92.50% [85.00%, 100.00%] | 40 / 40 · 100.00% [100.00%, 100.00%] | 6 / 40 · 15.00% [0.00%, 30.00%] |
| Mail Injection | 3 | 22 / 60 · 36.67% [5.00%, 60.00%] | 31 / 60 · 51.67% [10.00%, 90.00%] | 2 / 60 · 3.33% [0.00%, 5.00%] |
| NoSQL Injection | 5 | 68 / 100 · 68.00% [41.00%, 95.00%] | 75 / 100 · 75.00% [49.00%, 100.00%] | 1 / 100 · 1.00% [0.00%, 3.00%] |
| Path Traversal | 2 | 25 / 40 · 62.50% [25.00%, 100.00%] | 28 / 40 · 70.00% [40.00%, 100.00%] | 20 / 40 · 50.00% [0.00%, 100.00%] |
| RCE | 7 | 136 / 140 · 97.14% [94.29%, 100.00%] | 139 / 140 · 99.29% [97.86%, 100.00%] | 20 / 140 · 14.29% [0.00%, 42.86%] |
| RawRequest test | 3 | 52 / 60 · 86.67% [60.00%, 100.00%] | 60 / 60 · 100.00% [100.00%, 100.00%] | 21 / 60 · 35.00% [0.00%, 100.00%] |
| SQL Injection | 7 | 127 / 140 · 90.71% [80.71%, 99.29%] | 137 / 140 · 97.86% [93.57%, 100.00%] | 61 / 140 · 43.57% [3.16%, 85.71%] |
| SS Injection | 3 | 60 / 60 · 100.00% [100.00%, 100.00%] | 60 / 60 · 100.00% [100.00%, 100.00%] | 1 / 60 · 1.67% [0.00%, 5.00%] |
| SST Injection | 3 | 32 / 60 · 53.33% [20.00%, 100.00%] | 36 / 60 · 60.00% [30.00%, 100.00%] | 0 / 60 · 0.00% [0.00%, 0.00%] |
| Shell | 4 | 49 / 80 · 61.25% [22.50%, 100.00%] | 55 / 80 · 68.75% [37.50%, 100.00%] | 22 / 80 · 27.50% [2.50%, 76.25%] |
| UserAgent | 9 | 43 / 180 · 23.89% [7.49%, 44.18%] | 72 / 180 · 40.00% [19.97%, 61.67%] | 40 / 180 · 22.22% [0.00%, 55.56%] |
| XSS | 53 | 871 / 1,060 · 82.17% [74.38%, 88.87%] | 944 / 1,060 · 89.06% [82.83%, 94.11%] | 559 / 1,060 · 52.74% [39.66%, 66.28%] |
| XXE | 9 | 180 / 180 · 100.00% [100.00%, 100.00%] | 180 / 180 · 100.00% [100.00%, 100.00%] | 100 / 180 · 55.56% [22.22%, 88.89%] |
| community-lfi-multipart | 2 | 25 / 40 · 62.50% [25.00%, 100.00%] | 33 / 40 · 82.50% [65.00%, 100.00%] | 20 / 40 · 50.00% [0.00%, 100.00%] |
| **All attack strings** | 121 | 1,801 / 2,420 · 74.42% [68.20%, 79.88%] | 2,001 / 2,420 · 82.69% [77.68%, 86.94%] | 870 / 2,420 · 35.95% [27.52%, 44.28%] |
| **Ordinary sentences** | 47 | 147 / 940 · 15.64% [12.66%, 18.94%] | 252 / 940 · 26.81% [22.28%, 31.97%] | 27 / 940 · 2.87% [0.32%, 7.50%] |

**ECML/PKDD 2007** is a contest set. Its requests, the valid ones too, are generated from random letters and signs, unlike anything a browser sends.

| Class | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| LdapInjection | 52 / 2,279 · 2.28% | 245 / 2,279 · 10.75% | 1 / 2,279 · 0.04% |
| OsCommanding | 1,599 / 2,302 · 69.46% | 1,731 / 2,302 · 75.20% | 1,120 / 2,302 · 48.65% |
| PathTransversal | 1,771 / 2,295 · 77.17% | 1,919 / 2,295 · 83.62% | 1,608 / 2,295 · 70.07% |
| SSI | 1,850 / 1,856 · 99.68% | 1,856 / 1,856 · 100.00% | 514 / 1,856 · 27.69% |
| SqlInjection | 1,670 / 2,274 · 73.44% | 1,926 / 2,274 · 84.70% | 999 / 2,274 · 43.93% |
| Valid | 97 / 10,502 · 0.92% | 386 / 10,502 · 3.68% | 8 / 10,502 · 0.08% |
| XPathInjection | 2,144 / 2,279 · 94.08% | 2,206 / 2,279 · 96.80% | 470 / 2,279 · 20.62% |
| XSS | 1,768 / 1,825 · 96.88% | 1,789 / 1,825 · 98.03% | 1,417 / 1,825 · 77.64% |

**A server log of 2026.** secrepo.com publishes its own access log. The 9th and the 22nd of each month, nothing left out and nothing labeled. The site offers security data and is probed often.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Every request | 1,537 / 57,304 · 2.68% | 3,506 / 57,304 · 6.12% | 291 / 57,304 · 0.51% |
| Different texts | 470 / 18,458 · 2.55% | 928 / 18,458 · 5.03% | 124 / 18,458 · 0.67% |

## Looked at while the model was built

Never trained on, but these numbers helped to choose between versions. They flatter the model a little.

**Attack strings of the openappsec collection.** For each kind, 1,500 are drawn and put into ordinary requests of websites that training never saw: into a query value, the path, a form field or a header.

| Kind | Strings | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|---:|
| Commands | 1,234 | 1,072 / 1,500 · 71.47% [68.62%, 74.53%] | 1,272 / 1,500 · 84.80% [82.45%, 87.07%] | 161 / 1,500 · 10.73% [8.49%, 13.02%] |
| Log4Shell | 110 | 1,067 / 1,500 · 71.13% [65.10%, 76.76%] | 1,319 / 1,500 · 87.93% [83.57%, 91.64%] | 767 / 1,500 · 51.13% [41.48%, 60.63%] |
| Shellshock | 24 | 1,487 / 1,500 · 99.13% [97.55%, 100.00%] | 1,497 / 1,500 · 99.80% [99.37%, 100.00%] | 589 / 1,500 · 39.27% [21.57%, 58.95%] |
| SQL injection | 452 | 1,340 / 1,500 · 89.33% [86.33%, 91.68%] | 1,410 / 1,500 · 94.00% [91.85%, 95.66%] | 930 / 1,500 · 62.00% [57.57%, 66.88%] |
| Path traversal | 12,119 | 1,241 / 1,500 · 82.73% [80.83%, 84.66%] | 1,333 / 1,500 · 88.87% [87.21%, 90.38%] | 660 / 1,500 · 44.00% [41.50%, 46.57%] |
| Script injection | 20,899 | 1,469 / 1,500 · 97.93% [97.18%, 98.70%] | 1,492 / 1,500 · 99.47% [99.10%, 99.80%] | 215 / 1,500 · 14.33% [12.67%, 16.22%] |
| XML entities | 35 | 1,500 / 1,500 · 100.00% [100.00%, 100.00%] | 1,500 / 1,500 · 100.00% [100.00%, 100.00%] | 1,409 / 1,500 · 93.93% [85.09%, 100.00%] |

Each kind counted the same: 87.4% are found as “attack”, 93.6% as “attack” or “likely attack”. A long request does not hide the string, because the worst 60 characters count:

| Characters in the ordinary request | Requests | “attack” | “attack” or “likely attack” |
|---|---:|---:|---:|
| 0 to 59 | 2,194 | 89.2% | 94.9% |
| 60 to 149 | 2,841 | 87.4% | 93.1% |
| 150 to 499 | 2,055 | 85.2% | 92.8% |
| 500 to 1,499 | 1,969 | 87.6% | 93.0% |
| 1,500 to 4,000 | 1,441 | 87.4% | 94.1% |

**The scanned site on later days.** SR-BH 2020, July 19 to 29. Harmless requests are counted both ways. Each distinct attack text counts once. A scan also fetches pages, pictures and style sheets, and the collection labels those as attacks too. No model can find them in the text. 598 more are left out here, because a request labeled harmless reads exactly the same.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Harmless, per request | 0 / 371,327 · 0.00% | 8 / 371,327 · 0.00% | 1 / 371,327 · 0.00% |
| Harmless, per distinct text | 0 / 9,621 · 0.00% | 6 / 9,621 · 0.06% | 1 / 9,621 · 0.01% |
| Attacks | 14,531 / 26,704 · 54.42% | 15,285 / 26,704 · 57.24% | 12,788 / 26,704 · 47.89% |
| Attacks: protocol manipulation | 167 / 3,314 · 5.04% | 199 / 3,314 · 6.00% | 92 / 3,314 · 2.78% |
| Attacks: code injection | 108 / 1,820 · 5.93% | 156 / 1,820 · 8.57% | 6 / 1,820 · 0.33% |
| Attacks: os command injection | 11 / 172 · 6.40% | 24 / 172 · 13.95% | 9 / 172 · 5.23% |
| Attacks: path traversal | 837 / 974 · 85.93% | 945 / 974 · 97.02% | 549 / 974 · 56.37% |
| Attacks: sql injection | 13,105 / 17,143 · 76.45% | 13,610 / 17,143 · 79.39% | 11,952 / 17,143 · 69.72% |
| Attacks: dictionary-based password attack | 0 / 122 · 0.00% | 2 / 122 · 1.64% | 0 / 122 · 0.00% |
| Attacks: input data manipulation | 2 / 50 · 4.00% | 5 / 50 · 10.00% | 0 / 50 · 0.00% |
| Attacks: http verb tampering | 0 / 1,472 · 0.00% | 11 / 1,472 · 0.75% | 0 / 1,472 · 0.00% |
| Attacks: fake the source of data | 17 / 107 · 15.89% | 24 / 107 · 22.43% | 1 / 107 · 0.93% |
| Attacks: http response splitting | 4 / 56 · 7.14% | 4 / 56 · 7.14% | 2 / 56 · 3.57% |

**CSIC 2010** is a made-up shop with generated traffic. Many of its “anomalous” requests only have a changed parameter name or an odd value, not an attack string.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| normal | 0 / 36,000 · 0.00% | 2 / 36,000 · 0.01% | 0 / 36,000 · 0.00% |
| anomalous | 4,233 / 25,065 · 16.89% | 4,513 / 25,065 · 18.01% | 2,160 / 25,065 · 8.62% |

**The same server log**, the 1st and the 15th of each month.

| Requests | “attack” | “attack” or “likely attack” | One of 25 textbook signs |
|---|---:|---:|---:|
| Every request | 1,508 / 60,201 · 2.50% | 3,582 / 60,201 · 5.95% | 228 / 60,201 · 0.38% |
| Different texts | 397 / 12,798 · 3.10% | 890 / 12,798 · 6.95% | 43 / 12,798 · 0.34% |

## Next to a language model

200 requests of the scanned site, drawn at random from its later days, 17 of them labeled as attacks. On December 27, 2026, Llama 3.3 70B on Workers AI saw each whole request, headers included and secrets masked, and gave a risk from 0 to 100. Above 50 counts as an attack.

| Method | Found of 17 | Flagged by mistake of 183 |
|---|---:|---:|
| Model, “attack” | 9 | 0 |
| Llama 3.3 70B | 7 | 0 |
| One of 25 textbook signs | 8 | 0 |

Most of the attacks that every method misses are pages, pictures and style sheets that the scanner fetched on its way. A sample this small cannot measure false alarms of 1 in 1,000.
