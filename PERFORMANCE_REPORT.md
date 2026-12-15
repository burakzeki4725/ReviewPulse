# Performance report · 14 December 2026

## NFR-3 · Implemented but Target Not Met

**The recorded 100-review run took 149.770 seconds against a 15-second limit.** AI analysis alone took 149.754 seconds. No live benchmark was run during this change. These historical measurements come from the project handover, using [benchmark_ai.py](backend/benchmark_ai.py) before the revised retry policy.

| Run | Analyzed | Groups | Tasks | AI seconds | Clustering seconds | Task seconds | Total seconds | Reviews/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sequential | 20/20 | 6 | 4 | 17.427 | 0.000272 | 0.000037 | 17.427 | 1.15 |
| Parallel | 20/20 | 6 | 4 | 42.011 | 0.000423 | 0.000056 | 42.011 | 0.48 |
| Parallel | 100/100 | 8 | 7 | 149.754 | 0.014958 | 0.000299 | 149.770 | 0.67 |

The 100 inputs repeated 20 synthetic reviews with new IDs. Ten batches ran with two workers. The handover records 429, 503 and 504 responses, with eight batches completing on the fallback model. The 20-review comparisons involved different service conditions. They cannot isolate the effect of concurrency. Time excludes persistence and browser rendering.

## Changes and measured limits

- Retries share a batch-wide budget. A batch can use four requests with 2, 4 and 8 seconds of backoff. The 20-second timeout applies per HTTP request. One slow call or several waits can exceed the whole target. Lowering timeouts alone can reduce completeness.
- Recovery sends pending IDs only. An offline failure test reduced subsequent batches from 20 inputs to 15, then 10. This can save repeat calls after outages. Fresh runs still analyze the full sample.
- Repeated cause pairs reuse up to 1,024 cosine similarity results within one clustering call. The cache is discarded between runs. The threshold and task policy are unchanged.

### Local clustering experiment

A read-only replay loaded the 20 saved analyses in review-ID order and repeated them five times with unique IDs. Using Python timeit, seven runs of ten clustering calls each gave a median of **4.0676 ms per call before caching and 0.2162 ms after**. Both produced sizes 25, 20, 20, 15, 5 and 5. This repeated-text microbenchmark favors caching. It excludes provider calls, persistence and HTTP. It cannot predict the performance of new unique reviews or replace the earlier NFR-3 result.

## Remaining measurements

NFR-1 (5,000-review page loads under 2 s), NFR-2 (saved card move under 500 ms), NFR-4 (20 concurrent users), NFR-18 (99% uptime) and NFR-21 (restore under 30 minutes) remain unverified. A successful build and fast offline tests provide no timing evidence for those requirements.

For a future approved live run, use the root virtual environment and `python -m backend.benchmark_ai --count 100`. This spends quota. Record model configuration, dates, provider failures, total successful IDs, time for each stage and repeated-run variability. Keep the prior failure in the history. Decoupling background work can improve responsiveness but cannot satisfy the inference target by itself.
