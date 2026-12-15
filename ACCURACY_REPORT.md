# Gemini accuracy evaluation · 14 December 2026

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
