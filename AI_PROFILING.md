# ReviewPulse A1 AI profiling

Base revision `2b62965` on dev. The [historical run](PERFORMANCE_REPORT.md) took **149.770 seconds** for 100 reviews before the retry policy changed. Its 149.754 seconds of analysis plus clustering and generation excluded persistence. NFR-3 was open at A1. The later compact release passed both recorded trials. No live model calls were made during A1.

## Final comparison options

The [final verification](PERFORMANCE_REPORT.md) selected Lite, compact formatting and 20×2. The default mock benchmark follows these settings. Use `--no-compact` for standard formatting. The example below pins one model for comparison. Omit `--model` for the production fallback order. Pinning disables cross-model fallback.

```bash
.venv/bin/python -m backend.benchmark_ai --count 20 --batch-size 20 --concurrency 2 --model gemini-3.5-flash-lite --compact
```

The live experiments used a separate local HTTP budget ledger. The generic CLI has no shared spending cap. Do not reuse the experiment approval or infer physical HTTP counts from SDK attempt counts when a transport guard is present.

## Reproduce a mock run

Use a separate command-line process from the repository root. The harness uses the existing backend dependencies. Never launch it inside the web server. It temporarily points its process at a private SQLite file, restores the previous database environment on exit and deletes the scratch directory. Results go under the ignored `benchmark-results/` directory unless `--output` selects another parent. Each run gets a new UTC directory.

```bash
source .venv/bin/activate
unset GEMINI_API_KEY GOOGLE_API_KEY DATABASE_URL
export PYTHON_DOTENV_DISABLED=1
python -m backend.benchmark_ai --provider mock --count 20 --batch-size 10 --concurrency 2
```

All twelve combinations in Bash or zsh

```bash
for n in 20 50 100; do
  for pair in 10:2 20:2 25:2 20:3; do
    python -m backend.benchmark_ai --provider mock --count "$n" \
      --batch-size "${pair%:*}" --concurrency "${pair#*:}" \
      --output benchmark-results/matrix || exit 1
  done
done
```

Use the CLI in a script or subshell for the full loop. A nonzero exit means incomplete work or a setup failure. A complete run can still miss a latency target. The measurement verdict lives in `nfr_3`. A failed batch uses the same partial-save and pending coordinator as the app. The report retains counts only. The temporary database is deliberately discarded after read-back. Production storage and recovery continue independently.

## Measurement boundaries

- `profile.json` includes the full summary and ordered batches with their individual attempts. `summary.csv`, `batches.csv` and `attempts.csv` expose those levels separately. The pair of batch number and attempt number identifies a call inside a run. Milliseconds use a monotonic clock. Request counts in a mock report refer to simulated calls.
- `wall.total_pipeline_ms` surrounds the project coordinator from before queue lookup through return or partial-save exception. Input generation, setup, seed, verification reads, teardown, exports, network access to the web app and rendering are outside the timer.
- `wall.compute_ms` covers pipeline computation before SQL writes in a fresh run. It matches the historical benchmark boundary most closely. `wall.analysis_ms` covers classification, including `batch_preparation_ms`, scheduling, request processing, retries and result collection. `clustering_ms` and `task_generation_ms` follow successful analysis. Missing stages on failure did not execute. `persistence_ms` includes the SQL transaction for publication or partial save.
- `worker_sums` adds work across parallel batches. `batch_wall_ms` is measured from worker entry through client close. Its sum may exceed elapsed wall time. Do not add the wall and worker columns. Client creation, input masking, serialized prompt preparation, provider round trips, JSON parsing, validation and retry sleeps are measured separately. The request duration includes SDK and transport overhead. It does not isolate server compute time.
- `pii_masking_ms` includes building the masked payload and redacting returned causes. Validation excludes timed output masking. `fallback_ms` is time inside attempts that actually used a secondary model, including their response processing. It overlaps attempt and request timings and excludes backoff. `retry_wait_ms` measures the actual sleep, not the nominal delay. The caller's normal defaults remain 10 reviews and two workers.
- Attempt data contains only configured model labels, status, timing, fallback flag, optional HTTP code, a fixed error category and available numeric usage counters. The mock records the requested model labels without contacting them. Absent token counts mean unknown. `tokens_reported` sums only the totals the provider returned. Compare `attempts_with_token_totals` with `attempt_count` before interpreting a sum. Never infer zero cost from missing telemetry.
- No raw prompts, reviews, responses, user identifiers, credentials or exception messages belong in the reports. The workload repeats the existing 20 synthetic fixtures with distinct IDs. At 50 or 100 it does not represent that many unique texts. The mock returns four artificial symptom groups for exercising storage and task generation. These labels cannot measure accuracy.

## Historical A1 offline evidence

The 128 original pytest node IDs are all present, with 25 added tests. Full regression passed **153/153**. Configured backend statement coverage was **1,047/1,064 (98.40%)**. The original D4 unit selection plus ten isolated profiling tests passed **85/85**, covering **748/1,064 (70.30%)**. This subset overlaps the full run. The new profiling module covered 54/54 statements in both runs. The unchanged .coveragerc excludes the benchmark CLI and test files from the denominator. The CLI is exercised by integration tests. Neither figure measures branch coverage or frontend behavior.

The mock matrix completed 12/12 configurations, 42 simulated calls, 680 saved rows across separate runs and zero pending rows. Each run generated four fixture tasks. All mock verdicts were `not_evaluated`. A separate fault-injection test saved ten completed records, queued the other ten and recovered only those ten in one subsequent batch. A fake-clock test isolated 14 seconds of scheduled waits from 1 second of simulated request time, including 0.75 seconds of secondary attempts. No timing in this section estimates Gemini speed.

| Count | 10 / 2 | 20 / 2 | 25 / 2 | 20 / 3 |
|---:|---:|---:|---:|---:|
| 20 | 2 | 1 | 1 | 1 |
| 50 | 5 | 3 | 2 | 3 |
| 100 | 10 | 5 | 4 | 5 |

Cells show simulated first attempts. The same counts are the no-retry request budget for a future live run. With three retries per batch the upper bound is four times each cell. A 20-review run with batch size 20 or 25 uses just one worker regardless of requested concurrency.

## Historical A1 experiment proposal

Live access requires separate authorization, a server-side key and both CLI options `--provider gemini` and `--allow-live`. No benchmark automatically escalates to live. Do not run the full matrix live by default. Check model access, remaining daily quota, request and token limits and the account's billing settings before each stage. Run the next stage only after reviewing results from the previous stage.

1. Start with 20 at 10/2 for a current control, then 20 at 20/2. Budget three initial calls, at most twelve. Inspect timeout, 429, 503/504, parse errors, missing IDs, fallback and token coverage. Stop further runs on quota pressure, data loss or unexpected spend.
2. If the pilot is clean, use 50 at 20/2 and 25/2. Budget five initial calls, at most twenty. Consider 20/3 only with spare rate capacity, adding three initial calls, at most twelve. Compare elapsed time, per-model latency and completion. More simultaneous requests can cause retries, and larger batches can increase the cost of malformed responses.
3. Check quality on the shortlisted configuration before spending quota on 100. Use the existing 30 cases and the procedure below. Budget two initial requests for batch size 20 or 25, three for 10. A concurrent control on the same dataset costs another three initial requests at 10/2 if separately approved.
4. Run one approved 100-review candidate. At 25/2 the estimate is four requests, at most sixteen. At 20/2 or 20/3 it is five, at most twenty. A new 10/2 control costs another ten, at most forty. For example, the two 20 pilots, two 50 trials, one 30-case check and one 100 at 25/2 cost 14 initial requests, at most 56. This excludes optional controls, extra model variants and repeated runs.
5. Require exactly 100 valid outputs with no pending IDs. Report classification time and compute time separately. The retained conservative benchmark verdict also requires the compute window to be within 15 seconds. Report persistence and total coordinator wall time separately. A single result is a sample. Keep model mix, retry counts, dataset version and subsequent variability alongside it.

For the entire 12-cell grid the bounds would be 42–168 SDK attempts if every batch is started. The SDK is configured for one attempt per application call. Early rejection can reduce counts. Rate limits, model availability and prices depend on the account and may change. Estimate cost per model using billed input and output tokens times the applicable rates, with cached and reasoning tokens treated according to that model's tariff. Never double count a total and its components. A precise currency amount cannot be derived from the mock.

### Quality check with the existing 30 cases

Use `backend.evaluate_ai.load_cases()` followed by `inputs(cases)`. These functions separate references from the provider payload. The standard evaluator CLI uses the production configuration. To evaluate a candidate in a separately authorized isolated process, wrap only `analyze_reviews(inputs(cases))` in `Profile(batch_size, concurrency).capture()` with the chosen numbers. Never use the four-group benchmark mock for quality. Save predictions separately in a new private evaluation directory, keeping the old reference, predictions and judgment files intact.

- Check unique IDs 1001–1030, completeness 30/30, category agreement against 29/30, sentiment against 30/30 and score consistency against 30/30. Inspect any regression by item, including category 1027.
- Run `python -m backend.evaluate_ai --predictions NEW_PREDICTIONS` offline. Keep the previous 20/21 keyword matches and 9/9 exact labels separate from human judgment. Inspect semantic equivalents such as case 1015.
- Obtain new decisions bound to the exact output texts. Score with the same command plus `--judgments NEW_JUDGMENTS`. Require at least 26 correct of 30 and zero invented defects for the synthetic NFR-30 criterion. The previous AI-assisted 30/30 human result is scoped to that set. Do not reuse old decisions for changed text or infer general performance.
- Keep the previous configuration if validation, PII masking, pending recovery, completeness or quality regresses. A faster response alone does not justify changing production defaults.
