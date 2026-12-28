# Split by recorded log time

Train before July 18 at 06:00. Validate from 06:00 through the end of July 18. Test from July 19 through July 29. All times use the clock printed in the log, without timezone conversion.

The initial calendar split put all 28 validation attacks and 289 of 290 test attacks in a single user-agent category that the author identified as a labeling artifact. Excluding all 362 exact matches before splitting lets us test on July 19, when there are still many labeled attacks. The split was revised after inspecting the initial labels. The revised test is not a blind external evaluation.

After the user-agent filter we removed 4,660 more records from November 1 because that date contains duplicates from July 17. Also excluded 2 records with no time, method or request target. See [data notes](../docs/data.md).

The model takes the scanner's attack strings and the site's harmless pages from the training part only. The validation part served an earlier model and is left alone now. The later days are for testing.

| Set | Attacks | Normal | Rows | Groups | Exact texts |
|---|---:|---:|---:|---:|---:|
| Train | 284,071 | 14,947 | 299,018 | 198,841 | 207,786 |
| Validation | 182,601 | 8,257 | 190,858 | 112,321 | 123,536 |
| Test | 41,588 | 371,327 | 412,915 | 30,421 | 36,345 |
| Test on unseen groups | 31,040 | 10,328 | 41,368 | 28,857 | 34,364 |

| Day | Use | Rows | Labeled attacks | Attack share | Exact texts | Groups | First seen | Absent from training |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2020-07-17 | train | 127,733 | 120,181 | 94.0877% | 83,894 | 80,135 | 80,135 | 0 |
| 2020-07-18 | train / validation | 362,143 | 346,491 | 95.6780% | 247,893 | 231,496 | 230,525 | 111,819 |
| 2020-07-19 | test | 55,458 | 41,588 | 74.9901% | 36,330 | 30,406 | 26,283 | 28,846 |
| 2020-07-20 | test | 8,103 | 0 | 0.0000% | 91 | 90 | 5 | 8 |
| 2020-07-21 | test | 10,542 | 0 | 0.0000% | 71 | 71 | 2 | 4 |
| 2020-07-22 | test | 10,354 | 0 | 0.0000% | 95 | 94 | 3 | 8 |
| 2020-07-23 | test | 10,443 | 0 | 0.0000% | 63 | 63 | 0 | 2 |
| 2020-07-24 | test | 11,232 | 0 | 0.0000% | 61 | 61 | 0 | 3 |
| 2020-07-25 | test | 11,258 | 0 | 0.0000% | 72 | 72 | 1 | 4 |
| 2020-07-26 | test | 11,209 | 0 | 0.0000% | 66 | 66 | 0 | 2 |
| 2020-07-27 | test | 2,809 | 0 | 0.0000% | 52 | 52 | 0 | 0 |
| 2020-07-28 | test | 1,929 | 0 | 0.0000% | 1 | 1 | 0 | 0 |
| 2020-07-29 | test | 279,578 | 0 | 0.0000% | 1 | 1 | 0 | 0 |

First seen counts groups absent on all earlier calendar dates. A test group is new if it never appeared in training, even if it appeared during validation.

An exact text keeps digits. Grouping replaces each digit with zero. July 29 repeats a small number of requests many times. Report both per-row and per-distinct-text false alarms. November is excluded.

Run `python model/get_data.py` then `python model/split.py` from the repository root.
