# Python and TypeScript scoring

The first 1,000 of the 10,000 held-out requests drawn without replacement using seed 2026 were scored in both languages. Python used scikit-learn. The tolerance is 0.000001 on the raw decision margin. Repeated text remains in the sample.

| Weights | Maximum absolute margin difference | Identical scores and classes |
|---|---:|---:|
| Signed 8-bit | 1.9185e-13 | 1,000 / 1,000 |
| Original floating point | 1.6342e-13 | 1,000 / 1,000 |

## Effect of rounding

The Worker uses 262,144 signed bytes and one scale factor. Holding the validation thresholds fixed, rounding changed 26 displayed scores and 0 classes in this sample. The largest absolute change to a raw margin was 0.879199. The original model evaluation uses floating-point weights.

After rounding, the attack cutoff flagged 5 of 8,257 validation normals. The attack and likely attack classes together flagged 54. The stricter evaluation cutoff flagged 0. These counts cannot establish a production error rate.

## Evidence

Three disjoint positive spans were available on 1,000 of 1,000 requests. Each distinct feature contributes once at its first occurrence. The scorer chooses the largest remaining positive contribution that does not overlap a previously selected span. Ties favor the earliest position, then the shorter feature. With less evidence it returns fewer spans. Positions are zero-based UTF-16 offsets into the supplied text, with an exclusive end. Collisions make these local contributions approximate explanations.
