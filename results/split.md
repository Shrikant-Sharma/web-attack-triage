# Split by recorded log time

Train before July 18 at 06:00. Validate from 06:00 through the end of July 18. Test from July 19 through July 29. All times use the clock printed in the log, without timezone conversion.

The initial calendar split put all 28 validation attacks and 289 of 290 test attacks in a single user-agent category that the author identified as a labeling artifact. Excluding all 362 exact matches before splitting lets us test on July 19, when there are still many labeled attacks. The split was revised after inspecting the initial labels. The revised test is not a blind external evaluation.

After the user-agent filter we removed 4,660 more records from November 1 because that date contains duplicates from July 17. Also excluded 2 records with no time, method or request target. See [data notes](../docs/data.md).

| Set | Attacks | Normal | Rows | Groups | Exact texts |
|---|---:|---:|---:|---:|---:|
| Train | 284,071 | 14,947 | 299,018 | 274,620 | 278,564 |
| Validation | 182,601 | 8,257 | 190,858 | 183,276 | 185,775 |
| Test | 41,588 | 371,327 | 412,915 | 59,234 | 74,087 |
| Test on unseen groups | 39,613 | 118,637 | 158,250 | 56,174 | 63,564 |

| Day | Use | Rows | Labeled attacks | Attack share | Exact texts | Groups | First seen | Absent from training |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2020-07-17 | train | 127,733 | 120,181 | 94.0877% | 109,215 | 106,152 | 106,152 | 0 |
| 2020-07-18 | train / validation | 362,143 | 346,491 | 95.6780% | 355,073 | 351,735 | 351,680 | 183,212 |
| 2020-07-19 | test | 55,458 | 41,588 | 74.9901% | 50,670 | 47,385 | 44,737 | 45,821 |
| 2020-07-20 | test | 8,103 | 0 | 0.0000% | 6,130 | 3,755 | 2,680 | 2,770 |
| 2020-07-21 | test | 10,542 | 0 | 0.0000% | 7,546 | 4,536 | 2,279 | 3,449 |
| 2020-07-22 | test | 10,354 | 0 | 0.0000% | 7,396 | 4,499 | 1,634 | 3,410 |
| 2020-07-23 | test | 10,443 | 0 | 0.0000% | 7,464 | 4,483 | 1,170 | 3,380 |
| 2020-07-24 | test | 11,232 | 0 | 0.0000% | 7,887 | 4,715 | 971 | 3,595 |
| 2020-07-25 | test | 11,258 | 0 | 0.0000% | 7,922 | 4,692 | 867 | 3,569 |
| 2020-07-26 | test | 11,209 | 0 | 0.0000% | 7,990 | 4,783 | 704 | 3,666 |
| 2020-07-27 | test | 2,809 | 0 | 0.0000% | 1,690 | 1,069 | 48 | 610 |
| 2020-07-28 | test | 1,929 | 0 | 0.0000% | 865 | 404 | 0 | 190 |
| 2020-07-29 | test | 279,578 | 0 | 0.0000% | 999 | 451 | 0 | 213 |

First seen counts groups absent on all earlier calendar dates. A test group is new if it never appeared in training, even if it appeared during validation.

An exact text keeps digits. Grouping replaces each digit with zero. July 29 repeats a small number of requests many times. Report both per-row and per-distinct-text false alarms. November is excluded.

Run `python model/get_data.py` then `python model/split.py` from the repository root.
