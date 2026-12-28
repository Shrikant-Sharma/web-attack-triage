# A real log, checked against one rule

100 different requests from the 9th and the 22nd of each month of 2026 in secrepo.com's own access log, drawn at random within three groups. An attack here is a request that only makes sense for someone looking for a way in, because it asks for a secret file or for a program that this site does not run, or because it carries code. Claude judged each request by [this rule](../docs/evaluation.md#the-check-against-a-rule) before it saw what this version of the model says about it.

| The model said | Different requests in the log | Checked | Attacks by the rule |
|---|---:|---:|---:|
| attack | 455 | 40 | 39 |
| likely attack | 396 | 30 | 29 |
| clean or likely clean | 17,607 | 30 | 12 |
