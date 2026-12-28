# Scoring speed

| Measure | Median | 99th percentile | Longest |
|---|---:|---:|---:|
| Time for a request (µs) | 22 | 563 | 3437 |
| Characters in a request | 157.5 | 4000 | 4000 |

10,000 requests of websites that training never saw, drawn at random. Node v25.8.2 on AMD Ryzen 7 4800H with Radeon Graphics, one thread, after 1,000 calls to warm up. The time covers hashing, all windows, the score and the marked evidence. It leaves out reading the log line.

A Worker on the free plan has 10 ms of processor time for a step. A step scores at most 25 requests or 6,000 characters, because the first calls in a fresh Worker are several times slower than these. The clock inside a Worker stands still during a calculation, so this was measured in Node.
