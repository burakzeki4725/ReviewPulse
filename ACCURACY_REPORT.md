# Gemini accuracy evaluation

## Final decision · 21 December 2026

**NFR-30 passed on the 30-case synthetic set for Gemini 3.5 Flash Lite, compact prompt, batch 20, concurrency 2.** The human reviewer marked 30/30 correct, 0 incorrect and 0 hallucinated. Correct without unsupported claims was **100.00%** and the hallucination rate was **0.00%**. Both D2 §4.7 requirements were satisfied, with at least 85% accuracy (26/30 or better) and zero fabricated defect descriptions.

See the [anonymized per-review decisions and predictions](AI_FINAL_REPORT.md#manuel-kararlar) for the public evidence. The raw local files remain private.

The manual review used ChatGPT assistance. Seventeen prior decisions and their reasons were reused only for exact matches. The reviewer assessed all thirteen changed summaries. This was a comparison with visible reference labels on a small synthetic set, with no independent second reviewer. The result does not establish general accuracy on unseen feedback.

All 30 IDs (1001–1030) are unique. All summaries match the compact predictions verbatim. Each decision has two Boolean fields and a nonempty reason. The imported file matches the export byte for byte. The previous seventeen records matched in every field. No decisions were changed.

| Local evidence under `benchmark-results/final/compactQuality/` | SHA-256 |
|---|---|
| `predictions.json` | `e951d694a7d0935391e09fbcb6899e0fc78e4529005b4666e2359532b58700fa` |
| `judgments.json` | `5494c8f212b0fc12059b5029df5541b4b457444694cd50b5f55d4ac1fbad3aba` |

The binding checks use `review-provenance.json`. Final aggregate scores are in `human-metrics.json`. The original automatic snapshot in `metrics.json` predates human review. Reproduce locally without contacting Gemini.

```bash
d=benchmark-results/final/compactQuality
.venv/bin/python -m backend.evaluate_ai --predictions "$d/predictions.json" --judgments "$d/judgments.json"
```

## Earlier decision for the standard prompt · 21 December 2026

**Flash Lite 20×2 with the original prompt did not meet NFR-30.** A human reviewer completed the form manually with ChatGPT assistance. The review was neither blind nor independently replicated. The form showed original text, translations, expected labels, and previous and new predictions. The export was imported byte for byte. No decisions or reasons were edited.

| Check | Observed |
|---|---|
| Integrity | 30 unique IDs 1001–1030, 30 exact root-cause matches, 30 Boolean decision pairs and 30 nonblank reasons |
| Marked correct by the reviewer | 30/30 (100%) |
| Flagged as containing an unsupported claim | 1/30 (3.33%), ID 1011 |
| Correct with no unsupported claim | 29/30 (96.67%) |
| D2 §4.7, p. 16 | At least 85% accuracy met. Zero hallucinated defect descriptions failed under the project's recorded judgments. Overall criterion failed. |

**Why both flags can be true.** Review 1011 says “I must scroll past four banners to see my balance. Annoying.” The model correctly described the scrolling problem, but described the banners as “promotional”. The source never specifies their purpose. The reviewer marked both `correct` and `hallucinated` true. The existing evaluator counts a review only when `correct and not hallucinated` holds. One unsupported detail is enough to fail the separate zero-hallucination condition. Keyword overlap was 30/30 despite that detail.

The December 14 result belongs to older outputs. The compact variant omits that modifier in 1011, but 13 of 30 summaries differ from the reviewed run. The final compact review includes 17 matching prior decisions and 13 new manual decisions. The previously recorded 9.081 s run used the original prompt.

### Local evidence

The private `benchmark-results/final/quality20/` directory contains `predictions.json`, `judgments.json` and `human-metrics.json`. The original `metrics.json` remains the pre-review automated snapshot. Files are identified by SHA-256 below for local verification.

| Artifact | SHA-256 |
|---|---|
| Synthetic dataset | `a0fe95c7c67833103338701fef824feaa6c226f6c80153ae9c18962114b1cd05` |
| Predictions | `6448429b4b66af60d42fc85a6ed172d17e623e90db79f9e67e83dbe9bc2d7098` |
| Original export and imported judgments | `b5c1a428e0f5d6f74806d1ba316855e1d452beb1f796e917e14a4d0a2f26bbc9` |

## Candidate predictions · 18 December 2026

The same 30 synthetic cases were scored against new Gemini 3.5 Flash Lite outputs, batch 20, two workers. The references and criteria were withheld from the prompts. The original input file hash matches the December 14 record. Each response passed schema, ID, evidence-label, length and score checks. Every run has 30 distinct IDs. Score consistency checks agreement with the returned sentiment, independently of correctness.

| Measure | Dec 14 reference | Lite original prompt | Lite compact prompt |
|---|---:|---:|---:|
| Category | 29/30 | 29/30 | 29/30 |
| Sentiment | 30/30 | 29/30 | 29/30 |
| Cause keyword groups | 20/21 | 21/21 | 21/21 |
| Exact evidence labels | 9/9 | 9/9 | 9/9 |
| Combined automatic proxy | 29/30 | 30/30 | 30/30 |
| Score consistency | 30/30 | 30/30 | 30/30 |
| Completeness | 30/30 | 30/30 | 30/30 |
| Human assessment, correct without fabrication | 30/30 assisted | 29/30 assisted | 30/30 assisted |
| Hallucination flags | 0/30 | 1/30 | 0/30 |

Both candidates predicted Crash/Bug for 1027 (reference Other) and Neutral for 1009 (reference Negative). The latter is a one-item regression. Matching all evidence keywords and exact labels does not establish semantic accuracy or absence of invented claims. The compact variant reduced reported prompt tokens from 2,683 to 2,160 with the same automatic outcomes. Its elapsed time rose from 3.119 s to 3.408 s in these individual runs. The production change followed the later human review and two successful 100-ID trials.

Reproduce the completed human scoring offline from the project root using the private evidence files.

```bash
d=benchmark-results/final/quality20
.venv/bin/python -m backend.evaluate_ai --predictions "$d/predictions.json" --judgments "$d/judgments.json"
```

## Decision review · 21 December 2026

D2 US-09 (p. 7) requires a sentiment label from the three allowed values, a score between −1 and +1, and Negative for angry one-star feedback. FR-12 (p. 13) requires storage of the label and score. D2 gives no aggregate sentiment percentage threshold. Both runs produced 30 valid label/score pairs, scores in [−0.9, 0.9] and Negative for all nine one-star cases. The 29/30 sentiment result is compatible with those checks. It remains a one-item quality regression. The evaluation measured predictions only. Persistence is covered by separate SQL integration tests. NFR-30 (p. 16) applies its 85% and no-fabrication criteria to root-cause extraction.

| ID and original text | Reference | Flash 10×2 | Flash Lite 20×2 |
|---|---|---|---|
| 1009 · The month selector uses tiny arrows, making dates hard to select. | UX/UI · Negative | UX/UI · Negative (−0.5). Small arrow buttons in month selector make touch targets too small. | UX/UI · Neutral (0). Month selector arrows are too small, making dates difficult to select. |
| 1027 · Awful. Something is wrong. | Other · Negative | Crash/Bug · Negative (−0.9). Not enough information | Crash/Bug · Negative (−0.9). Not enough information |

**1009.** The three-star rating and descriptive wording can suggest a neutral observation. The reference treats the explicitly reported difficulty as negative and was revised before the historical run. The prompt specifies score signs but leaves the relative importance of tone, friction and rating open. Model, batch context and provider variability are confounded. The compact run made the same choice. No causal attribution to Lite alone is justified.

**1027.** Both models mapped generic malfunction language to Crash/Bug. The prompt allows errors or broken functionality there, while Other is a residual class. D2 describes Other for non-actionable feedback. The complaint names no specific symptom. The category boundary is a plausible shared issue. US-10 treats insufficient evidence separately from category selection. Both outputs used the insufficient-information label. This observation is independent of human scoring.

For any later prompt experiment, define how observable friction affects sentiment and what evidence supports a specific defect category. Freeze these references, use independent examples spanning mixed tone and ratings, and hold batch, prompt and model constant except for the variable under study. No item-specific logic or label change was applied.

### Compact review · partial reuse of human judgments

The local form `benchmark-results/final/compactQuality/ReviewPulse_Compact_13_TR.html` shows only changed summaries. The source was the manual quality20 export completed with ChatGPT assistance. The reviewer authorized exact reuse for the same root-cause task. This is a partially reused evaluation, not a second independent assessment.

- **17 decisions reused verbatim** including both Boolean flags and each reason. IDs 1002, 1003, 1004, 1006, 1012, 1018, 1019, 1020, 1021, 1023, 1024, 1025, 1026, 1027, 1028, 1029 and 1030.
- The review ID, original text, expected meaning and English model summary matched exactly across both runs. Ratings, reference and predicted category and sentiment labels, and Turkish reading aids also matched. Only the sentiment score magnitude changed for 1004, 1006, 1012 and 1018. The manual decision is about the root-cause text, so those four decisions were retained.
- **13 fresh manual decisions** for IDs 1001, 1005, 1007, 1008, 1009, 1010, 1011, 1013, 1014, 1015, 1016, 1017 and 1022. The form initially left each changed row blank.
- ID 1011 now reads “Users must scroll past multiple banners to see the balance.” The word “promotional” is absent. The reviewer marked this new output correct without hallucination. No case-specific model rule was added.

The final merged export was verified against the compact predictions and scored separately. The previous original-prompt failure remains recorded. The private files and individual reasons are excluded from Git.

## Historical evaluation · 14 December 2026

**NFR-30 · Completed for this 30-case synthetic test.** A human reviewer using ChatGPT assistance marked 30 of 30 root-cause summaries correct (100.00%), zero incorrect and zero with invented claims. The 85% target was met. This result cannot establish accuracy on real users, other releases or unseen reviews.

## Human evaluation and acceptance

D2 SRS §4.7, p. 16 sets an accuracy threshold of at least 85% on hand-labelled reviews with no hallucinated defect descriptions. The export contains one explicit correctness decision, invented-claim flag and brief reason for each review and model output. We use those manually submitted judgments as the item-level labels for this test. They were made with ChatGPT assistance. The synthetic references were AI-assisted and the judgments were made after inference. This was neither blind nor independently labelled by a second person. D2 specifies no minimum sample size or independent second reviewer. A separately authored reference set would strengthen external validation.

| Check | Result |
|---|---|
| Reference, prediction and judgment IDs | 30 unique IDs each, 1001–1030. No missing, duplicate or foreign IDs |
| Exact text binding | 30/30 judgments contain the corresponding saved Gemini root cause verbatim |
| Judgment completeness | 30/30 Boolean decision pairs and nonempty reasons. The export is preserved byte for byte |
| Correct / incorrect / invented claims | 30 / 0 / 0 |
| Accuracy | 30 correct without invented claims ÷ 30 total = 100.00% |
| Threshold | At least 26/30 correct and zero invented defects. Passed on this set |

The automatic proxy missed 1015. The reviewer accepted its description of a price discrepancy despite the missing direction. The category disagreement on 1027 is separate from the accepted insufficient-evidence summary. The original reason for 1027 contains a trailing clipboard word. It was retained unchanged.

## Automated measures

| Measure | Matches | Percent | Interpretation |
|---|---:|---:|---|
| Category accuracy | 29/30 | 96.67% | Exact agreement with the reviewed category. The exception is 1027. |
| Sentiment accuracy | 30/30 | 100.00% | Exact Positive, Neutral or Negative label agreement. |
| Root-cause keywords only | 20/21 | 95.24% | Cases with specific criteria. The exception is 1015. |
| Exact evidence labels | 9/9 | 100.00% | All five insufficient-evidence cases and four non-issue cases matched. |
| Combined root-cause proxy | 29/30 | 96.67% | The existing evaluator combines the 21 keyword checks and nine exact labels. |
| Score consistency | 30/30 | 100.00% | All returned scores were in range and agreed in sign with the predicted sentiment. |
| Analysis completeness | 30/30 | 100.00% | All expected IDs appeared exactly once. No missing or foreign IDs. |

Score consistency is a validation rule for accepted outputs. It does not establish that the predicted intensity is accurate. Keyword checks require a case-insensitive substring match from every alternative group. This can reject paraphrases or accept a sentence with unsupported claims. The [offline tests](backend/tests/test_evaluation.py) include a keyword hit with an invented memory leak.

### Differences between measures

| ID | Original review | Reference | Gemini output | Human decision |
|---|---|---|---|---|
| 1015 | Annual renewal shows a higher amount than the checkout confirmation. | The renewal amount exceeds the confirmed amount. | Annual renewal price differs from checkout confirmation amount. | Accepted. The automatic rule missed “differs”. |
| 1027 | Awful. Something is wrong. | Other, Negative, Not enough information | Crash/Bug, Negative, Not enough information | Accepted root cause. The original category error is still counted. |

## Dataset and reference review

The [reference set](data/evaluation/synthetic_v1.json) contains 30 synthetic reviews, IDs 1001–1030. No ID or normalized text overlaps the 20 development examples. Each of the five categories has six cases. There are 20 Negative, five Positive and five Neutral references, including English and Turkish input. The set was authored and reviewed with AI assistance. It is separate from development data, but not independently human-labelled.

Before inference, all 30 reviews, expected categories, sentiments, English criteria and keyword groups were checked. Review 1009 changed from Neutral to Negative because it explicitly describes difficulty selecting a date despite three stars. No source texts, ratings or expected categories changed. Criteria were sharpened for symptoms, triggers, timing, requested actions and billing direction. The reference sentences themselves passed the diagnostic rules. Reviewers should assess genuine alternative interpretations independently.

Fifteen inputs were flagged before the run for ambiguity, mixed sentiment, language, insufficient detail or instruction-like text. Their IDs are 1002, 1004, 1006, 1008, 1009, 1010, 1012, 1013, 1014, 1018, 1021, 1022, 1027, 1028 and 1030. The high-priority flag determines review order only. The table also brings both observed discrepancies to the top. All 30 judgments are complete.

The reference was frozen before inference. No reference, keyword or label was changed in response to Gemini. The SHA-256 digest is `a0fe95c7c67833103338701fef824feaa6c226f6c80153ae9c18962114b1cd05`. Preserve this file and use a new version for future revisions.

## Execution and reproducibility

The authorized run used [the existing analyzer](backend/services/review_analyzer.py) and [evaluation inputs and scorer](backend/evaluate_ai.py). Three ten-review batches ran with two workers. The first attempts for IDs 1001–1010 and 1011–1020 received HTTP 504. Both recovered on their first retry. The third batch succeeded immediately. There were five SDK requests, three successful responses and no model switch. All used `gemini-3.5-flash`. The normal retry and fallback policy stayed enabled. Only review IDs, titles, text and ratings entered the review payload. Reference labels and review notes stayed local.

This run wrote separate JSON files in the evaluation directory. It bypassed the application API, SQLite storage, task generation and the pending queue. No 100-review benchmark was run. The previous 149.770-second result still fails NFR-3.

The earlier 20-case development regression reached 20/20 for keyword match, category, sentiment, sign consistency and completeness. Those saved analyses predate the new prompt. Keep that evidence separate from the new run.

### Repeat the scoring offline

The [predictions](data/evaluation/run_2026-12-14/predictions.json), [unchanged judgments](data/evaluation/run_2026-12-14/reviewpulse-judgments-2026-12-14.json) and [metrics](data/evaluation/run_2026-12-14/metrics.json) accompany the frozen synthetic references. The original interactive worksheet and detailed SDK request log stay local. A fresh checkout can reproduce the scoring without an API key.

```bash
RUN=data/evaluation/run_2026-12-14
python -m backend.evaluate_ai --predictions "$RUN/predictions.json" --judgments "$RUN/reviewpulse-judgments-2026-12-14.json"
```

The command uses saved files only. SHA-256 for predictions is `9bd046780abee785b62397ed9ae0881b0ff937172d06872d60da67b47e6f9f48`. The unchanged judgment export has SHA-256 `e3421c90fa8f46224f4d626564ec274092bbe0e0645a985d56463a960f2b29f9`. The associated metrics include the split between keyword and exact-label checks. The separate 20-review integration smoke test is excluded from all figures above.
