# AI integration regression report

Güncel bütünleşik sonuçlar ve test kapsamı [final doğrulama raporunda](FINAL_VALIDATION.md) yer alır. Aşağıdaki kayıtlar önceki test koşularına aittir.

**14 December 2026** · Local feature branch based on dev `a4ef4b9`. Python 3.14.3, Node.js 26.15.0, npm 11.21.3, Next.js 15.5.29. Automated regression used temporary databases and blocked or mocked provider clients. A separately authorized live run is documented below. No new 100-review benchmark was run.

## Results

| Check | Observed result |
|---|---|
| Backend dependencies and compilation | pip check and compileall passed |
| Full pytest suite | 72 passed, including the 61 existing tests adapted to the integrated demo and 11 additional cases |
| AI service subset | 49 passed across clustering, task generation, fallback, timeout, retry, validation, evidence, privacy and offline pipeline tests |
| API and storage subset | 20 passed across startup, status updates, duplicates, cluster expansion, pending recovery and integration cases |
| Evaluation subset | 3 tests included in the full run. The separate offline dataset check validated 30 cases |
| Backend statement coverage | 448 of 448 executable statements, 100.00% under [.coveragerc](.coveragerc). Tests, test setup, evaluation and benchmark scripts are excluded. Frontend coverage and branch coverage were not measured |
| Frontend | TypeScript passed before and after the production build. Next generated 7 of 7 static pages |
| Chrome | All four groups in [browser_smoke.py](backend/tests/browser_smoke.py) passed against the production frontend and an isolated FastAPI server |
| Local preview | HTTP 200 on health, docs, reviews, tasks, analyses and pending. Eight OpenAPI paths. A fresh database showed 20 reviews, zero tasks, zero analyses and an idle queue |

The subset counts partition the same 72 tests. Browser checks run separately. The new backend cases cover six allowed preflights, a rejected origin, rollback on ambiguous matches, retry across restart, exact-match precedence and no cards from insufficient evidence.

### Mock browser evidence

1. Board, Reviews and Analytics loaded empty states. All 20 reviews were unprocessed and no provider call occurred on navigation.
2. Mock responses passed through the real parser. The loading action was disabled. The summary showed 20 inputs, 20 analyses, one cluster and one task. A move to Resolved survived refresh. Reviews showed category, sentiment, score and possible cause. Analytics computed 7 negative results out of 20 and zero open critical cards.
3. A simulated outage returned 503 on a second full run. The board retained its resolved card. IDs 11–20 were pending. The UI hid old values for those IDs and computed the negative percentage from 5 of 10 current rows.
4. Retry submitted exactly IDs 11–20. Analytics refreshed to 20 results while open. The queue emptied and a further full run still showed one resolved card. Board had no horizontal overflow at 390 px. No uncaught page errors occurred.

These figures are fixture assertions. They do not measure real provider quality. The earlier 100-review run took 149.770 s against a 15 s target, so NFR-3 remains unmet. The live run below used different inputs from the 30-case evaluation.

## Live integration evidence · one authorized submission

Chrome clicked Analyze Reviews once. The button entered its disabled loading state and displayed success after one HTTP 200 response in approximately 8.11 seconds. Two ten-review requests to `gemini-3.5-flash` succeeded on their first attempts. There were no retries or model switches. This observation is specific to 20 inputs and cannot replace the NFR-3 benchmark.

| Surface | Result |
|---|---|
| API and storage | 20 distinct analyses, all with a valid category, signed score, sentiment and nonempty cause. Saved results and tasks matched the response after backend restart. The previous 20 pending IDs cleared, leaving an idle queue and disabled retry |
| Clusters | Seven groups in input order. IDs 1–5, 6–9, 10, 11–13, 14–16, 19 and 20. Praise IDs 17 and 18 were excluded |
| Board | Four cards for the groups of at least three. Independently recomputed severity points 6, 5, 3 and 1 produced Critical, Critical, Moderate and Low. All 15 linked IDs resolve |
| Reviews | The browser matched all 20 review texts, categories, sentiments, displayed scores and root causes to the API |
| Analytics | 20 processed, 2.5 mean rating, 15 negative (75%), 5 positive, 0 neutral, 2 open critical tasks. Counts by category were 7 Crash/Bug, 4 UX/UI, 4 Billing/Subscription, 3 Feature Request and 2 Other |
| Status | A move to In Progress survived reload and a separate API read. The test restored the original To Do state and verified the four saved cards |
| Duplicate prevention | Two additional offline publications of the same results in disposable SQLite preserved IDs 1–4, one changed status, 20 unique analyses and four cards. No additional provider call |
| Failure handling | Mocked HTTP 503, partial saves, retry during navigation and restored pending results were verified separately. No provider failure occurred in the live run |

### Review 10 and navigation grouping

The first Gemini batch ended with review 10, whose generated cause was “Navigation menu is confusing.” Reviews 11–13 in the second batch each had “Navigation menu design makes it difficult to find pages and features.” All four were UX/UI. The [clusterer](backend/services/clustering.py) compares normalized word counts in these generated summaries. The vectors contain three and nine distinct terms. Only “navigation” and “menu” overlap. Cosine similarity is 2 / √27 = **0.384900**, below the **0.40** threshold. Reviews 11–13 matched each other at 1.0. ID 10 stayed alone and contributed no task link. A batch boundary coincided with the wording change. Its causal role is unknown.

The original six-group replay used earlier summaries. The current seven-group result illustrates sensitivity to paraphrases. Keep the threshold unchanged pending offline tests with both related paraphrases and unrelated same-category cases. Lowering it may also merge unrelated issues.

## NFR-30 · Completed on the 30-case synthetic set

The [human evaluation](ACCURACY_REPORT.md) used ChatGPT assistance. All 30 judgments exactly matched their review IDs and saved prediction texts. There were 30 correct, zero incorrect and zero invented claims. Human accuracy was 100.00% against an 85% target. Automated keyword checks passed 20/21, exact evidence labels 9/9 and the combined proxy 29/30. The finding is limited to this run. No independent second review was performed or specified by D2 §4.7. Keep these local records separate from the application database and the 20-review smoke test.

## Dependency and credential checks

| Check | Evidence |
|---|---|
| Original frontend audit | Both full and production-only npm audits flagged three packages. Next.js 15.5.3 was critical. Its transitive PostCSS and sharp were high severity |
| Scope | The [Next.js advisory](https://nextjs.org/blog/CVE-2025-66478) describes potential remote code execution through React Server Components, CVSS 10.0. This project uses App Router. The [affected ranges](https://github.com/advisories/GHSA-9qr9-h5gf-34mp) include 15.5.3 |
| Patch trial | [Next.js 15.5.29](https://github.com/vercel/next.js/releases/tag/v15.5.29) alone removed the critical finding. PostCSS and sharp remained high, with a moderate finding propagated to Next.js |
| Approved feature patch | Next.js 15.5.29 with Next-scoped PostCSS 8.5.35 and sharp 0.35.6 overrides. React and React DOM remained 19.1.0. Clean npm ci, dependency tree, TypeScript before and after build, 7/7 static pages and all four Chrome scenarios passed. npm audit and npm audit --omit=dev each found zero known vulnerabilities |
| Backend | pip-audit found no known issues in 43 pinned packages from the feature virtual environment, including test tooling. pip check passed |
| Secrets | An ignored, separate mode-0600 root .env supplies the backend. Example files contain no real key. Scans of Git candidates, reachable blobs and frontend build output found no configured key. The original environment, database and source backup remained unchanged |

Audit findings are a snapshot. Review the scoped overrides when upgrading Next.js and recheck native sharp support on other target platforms. The frontend patch applies only to the integration clone. Keep the original unpatched prototype private.

## Reproduce offline

Install the dependencies in [README](README.md). Use the clone’s own virtual environment and run from its root.

```bash
python -m pip check
python -m compileall -q backend
python -m pytest -q
python -m coverage run -m pytest -q
python -m coverage report
python -m backend.evaluate_ai
```

For browser tests, use installed Google Chrome and optional Python Playwright 1.66.0. Keep port 8001 free for the test process and port 3001 free for Next. Stop the integration preview before rerunning this procedure. Leave any separate starter servers alone. In terminal 1 run the following commands.

```bash
cd frontend
npm ci --ignore-scripts --no-fund --no-audit
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8001
./node_modules/.bin/tsc --noEmit --incremental false
npm run build
./node_modules/.bin/tsc --noEmit --incremental false
npm run start -- --hostname 127.0.0.1 --port 3001
```

In terminal 2 run the following from the repository root with the virtual environment active.

```bash
python -m pip install playwright==1.66.0
python -m backend.tests.browser_smoke
```

The smoke script owns the temporary API, patches the SDK constructor, blocks unrelated browser origins and removes the temporary database on exit. It requires the production build to target port 8001. The normal preview starts separately using the README backend command.

## Limits and handoff

- No authentication, multi-project isolation, production migrations, scheduled import or asynchronous job flow was exercised. See [integration guide](INTEGRATION_GUIDE.md).
- The benchmark, direct provider scripts and live evaluation option remain separate from pytest. Run them only with explicit quota approval. The 30-case reference fixture is independent of the 20-review demo.
