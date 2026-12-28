# Scoring speed in Node

| Measure | Median | 99th percentile |
|---|---:|---:|
| Time per request (µs) | 21.40 | 118.90 |
| Request length (Unicode code points) | 204 | 570 |

Node v25.8.2 on AMD Ryzen 7 4800H with Radeon Graphics. The sample contains 10,000 held-out rows selected without replacement using seed 2026. Repeated texts are retained.

After 1,000 warm-up calls, one thread scored each canonical request once. A monotonic timer measured normalization, feature hashing, scoring and evidence selection together. The median averages the two middle values. The 99th percentile uses nearest rank.

These local wall times include timer overhead and possible scheduling pauses. They exclude file loading, log parsing, sorting and network calls. They cannot establish Worker CPU usage.
