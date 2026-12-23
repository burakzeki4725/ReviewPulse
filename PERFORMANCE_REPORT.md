# AI performance report

## Final release measurements · 21 December 2026

**NFR-3 passed in both real compact runs.** Each processed 100 distinct review IDs and saved all analyses within 15 seconds, including database publication. The matching [quality review](ACCURACY_REPORT.md) passed NFR-30 before these calls. The selected defaults are Gemini 3.5 Flash Lite, compact formatting, batch size 20 and concurrency 2.

See the [per-request timings and persistence checks](AI_FINAL_REPORT.md#gerçek-istekler) for the public evidence. The raw local files remain private.

| Run | Analysis | Compute | Persistence | Total wall | Saved | Pending | Clusters / tasks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Compact 1 | 14.015 s | 14.025 s | 33.52 ms | **14.060 s** | 100/100 | 0 | 6 / 6 |
| Compact 2 | 11.658 s | 11.663 s | 20.94 ms | **11.685 s** | 100/100 | 0 | 6 / 6 |

Both runs used five requests, five HTTP 200 responses and zero retries, switches or invalid batches. The shared transport ledger counted 10 of 20 authorized requests. No quota increase was made. The first run reported 5,727 input and 5,975 output tokens (11,702 total), the second 5,727 and 6,004 (11,731 total). Mean wall time was 12.872 s. The slowest result left only 0.940 s of margin. Two observations cannot guarantee continuous performance, especially with network variability, retries or fallback.

The harness ran full project analysis against two separately seeded temporary SQLite databases. Each used 20 synthetic texts repeated five times with new IDs. No incremental skip was used. After timing, the harness read back the stored IDs and checked count, order of the returned analyses, completeness and the pending queue. The total includes client construction, masking, prompting, network calls, parsing, validation, clustering, task generation and database publication. Startup, fixture creation, post-run verification, HTTP endpoints and UI rendering are outside that window. Provider-side cache state is unknown.

Before promotion, each run used the candidate order Lite → Flash → 3.6 Flash with the regular retry policy and a shared physical request cap. After promotion an offline comparison confirmed that all five unprofiled request payloads matched the corresponding compact profile calls. No further live calls were used. These two runs do not establish fallback-model quality or accuracy across all 100 IDs.

Private evidence is under `benchmark-results/final/compact-release-2026-12-21/`. The `run1` and `run2` directories contain JSON profiles and CSV exports. `requests.sqlite` counts dispatches, `verified.json` summarizes the checks. Historical results below include the 149.770 s miss, incomplete pilots and the 9.081 s standard-prompt run. The latter is excluded from the compact average.

## Compact prompt comparison · archived data only

All three runs used Gemini 3.5 Flash Lite with batch size 20 and concurrency 2. The compact option preserves the instructions, removes indentation and uses compact JSON with literal Unicode. The 100-review trial used the standard prompt. It cannot validate compact performance.

| Run | Prompt | Batch sizes | Input / output tokens | Total tokens | Elapsed |
|---|---|---|---:|---:|---:|
| quality20 | Standard | 20 + 10 | 2,683 / 1,908 | 4,591 | 3.119 s |
| compactQuality | Compact | 20 + 10 | 2,160 / 1,886 | 4,046 | 3.408 s |
| hundred20 | Standard | Five groups of 20 | 6,927 / 5,974 | 12,901 | 9.081 s |

The two 30-case quality tests timed analysis only. The 100-ID run included clustering, generation and persistence on a different workload. All three completed without retries or switches. The compact quality calls took 3.340 s and 1.668 s in parallel. Compared with quality20, compact used 19.49% fewer input tokens and 11.87% fewer total tokens. This observation shows no latency gain. The later 100-ID confirmation trials appear above.

## Experimental candidate · 18 December 2026

**100/100 in 9.035 s through task generation, 9.081 s including database publication.** This is one real Gemini 3.5 Flash Lite run, batch 20 with two workers, original prompt, five HTTP requests and zero pending IDs. The classification stage took 9.031 s. The candidate met the time limit in this run. This earlier timing does not apply to the compact release. The candidate missed one historical sentiment label and its completed human review flagged one unsupported claim. See [live results and decision](AI_FINAL_REPORT.md) and [quality comparison](ACCURACY_REPORT.md).

### Timing audit · 21 December 2026

D2 NFR-3 (p. 14) asks for classification of 100 reviews within 15 seconds. The saved run is valid evidence of that scenario for the tested candidate. Its 100 distinct IDs reuse 20 synthetic reviews five times. No separate cold-start criterion or repeated-run percentile is specified. A single sample does not guarantee repeatability.

| Boundary | Evidence |
|---|---|
| Start | The benchmark loaded fixtures, created a private SQLite database and seeded the project before timing. Python and application startup were outside the timer. Five fresh client setups were inside it. Network and provider cold-start state are unknown. |
| Reuse | Full project analysis, five successful 20-review requests, one attempt each, zero pending. No incremental skip or local inference-result cache. The cosine cache is limited to clustering within the run. No provider cache count was reported, so server-side cache behavior cannot be determined. |
| Classification | 9.031 s wall time including masking, prompt formation, client setup, parallel requests, parsing and validation. The summed request duration of 14.453 s overlaps across workers. |
| Compute and save | 9.035 s through clustering and task generation. Persistence took 45.36 ms. The coordinator measured 9.081 s including persistence and other overhead. The harness checked saved IDs and pending state after the timer. |
| Scope | Nine clusters and seven cards were returned. Import, authentication, HTTP endpoint handling, scheduler delay and rendering were outside the measurement. This preceded the final incremental, privacy and clustering changes. |

Checked against `backend/benchmark_ai.py`, `backend/services/profiling.py`, `backend/services/pending.py` and the local `benchmark-results/final/hundred20/` artifacts. The temporary database was designed to be discarded, so persistence evidence comes from the benchmark's recorded checks.

### Historical configuration comparison

| Observation | Former defaults, Flash first, 10×2 | Candidate, Lite pinned, 20×2 |
|---|---|---|
| Performance | 20-case pilot stalled on four HTTP 504 responses. The older 149.770 s run used a different retry policy. There is no current 100-case control. | 20/20 in 2.930 s, 50/50 in 6.857 s and 100/100 in 9.081 s. |
| HTTP failures in the December 18 speed trials | 4/4 dispatched in pilot10. The local stop guard blocked two planned fallback attempts. | 1/10 across lite20, fifty20 and hundred20. One 503 recovered on retry. |
| Separate quality runs | Two 504s in five calls on December 14, both recovered. | 0/2 in quality20. The compact trial is separate. |
| Recovery | Up to three retries with increasing delays, model switching, durable pending work and preservation of completed analyses. Full automatic failover was exercised offline. | Normal response validation and pending handling remained enabled. The pinned comparison excludes automatic switching to a different model. |
| Quality | Category 29/30, sentiment 30/30, automatic cause proxy 29/30, assisted review 30/30 for those old outputs. | Category 29/30, sentiment 29/30, proxy 30/30. 29/30 correct without unsupported claims, one hallucination flag. |

The speed-trial fractions describe selected observations with different time windows and stopping rules. They cannot estimate comparative provider reliability. Other Lite configurations had three more 503 responses. Across all eight December 18 trials the ledger records eight HTTP failures in 22 requests. The original prompt failed the human review because of one unsupported claim. The compact variant was evaluated separately. D2 imposes no 100% sentiment agreement threshold.

## Historical NFR-3 result · 14 December 2026 · Target not met

**The recorded 100-review run took 149.770 seconds against a 15-second limit.** AI analysis alone took 149.754 seconds. These historical measurements come from the project handover, using [benchmark_ai.py](backend/benchmark_ai.py) before the revised retry policy.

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

## A1 profiling update

The command `python -m backend.benchmark_ai --count 100` now defaults to an offline mock. The 149.770 s historical measurement was the baseline for A1. The current mock cannot validate NFR-3. See [A1 timing definitions, evidence and the proposed live protocol](AI_PROFILING.md). D4 subsequently exercised concurrent authenticated board reads on one endpoint. That load test does not time AI classification.
