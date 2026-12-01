# Experimental evidence-strength policy

The consumer chat shows a 0–100 score for new grounded answers. It estimates the strength of the evidence available for this particular answer. It has no clinical safety, effectiveness or probability interpretation. The private patient review text is unnecessary for reproducing the policy tests.

## Policy and inputs

The policy runs after publication checks. Only the existing clinical verifier's directly supported E citations with canonical provenance enter claim quality. Its population, timing, uncertainty and condition checks are prerequisites. The existing source-specific anecdote verifier controls P publication. Retrieved-but-unused sources, graph rank, citation counts, conversation history and model confidence earn no credit. There are zero additional model calls or database queries for scoring.

The packaged [registry](../src/trustmed/trustscore/source_reputation.yaml) uses the canonical source names found in the current 59-document corpus. Its suitability columns below correspond to claim wording matched against configurable label and public-health patterns, with education as the default.

| Family | Reputation | Drug labeling | Public health | Education |
|---|---:|---:|---:|---:|
| DailyMed | .90 | 1 | .72 | .85 |
| CDC | .98 | .82 | 1 | .95 |
| MedlinePlus | .96 | .92 | .92 | 1 |
| Unregistered source | .50 | .70 | .70 | .70 |

DailyMed receives 1.00 reputation only with explicit verified document-type metadata for FDA-approved prescribing information. A title or DailyMed URL is insufficient. Druglib belongs to the P lane. Its clinical-strength contribution is capped at ten points.

For each verified citation, let **s = reputation × suitability × freshness**. A publication date within 3,652 days of the request date has freshness 1. Older dates receive .95. Missing or future dates receive .98 and a disclosure. This small heuristic concerns currency only. An old date does not establish that guidance is obsolete.

1. **Claim quality.** Start at .97 × the strongest s. For every pair with different registered families, document IDs, normalized passages and source identifiers, consider .97 × the stronger s + .03 × the weaker s. Take the maximum. More citations to the same document cannot accumulate credit. Provenance diversity is a proxy for independence. It cannot detect a common upstream study.
2. **Clinical component.** Multiply 100 × mean supported claim quality × relevance × gap factor × conflict factor. Relevant = 1, partially relevant = .5, irrelevant/abstention = 0. Missing relevance for published clinical content leaves the score unset. The gap factor is .75 for an explicit clinical evidence gap and 1 otherwise. Conflict factor is E/(E + distinct contradicted clinical units). E counts distinct supported clinical units. Clinical completeness is inferred from the existing finalizer's gap signals. It is not independently assessed recall.
3. **Patient component.** A scoped, published P observation receives ten policy points. Source support and clinical-strength weighting are separate. A rejected anecdote receives zero credit. A faithful individual report can be valuable to the reader at this low level of clinical strength.
4. **Composition.** Count one unit per distinct structured factual statement within each lane. Case, punctuation, whitespace and inline citation markers are normalized. Ignore formatting, disclaimers and prose length. U counts withheld units from the final clinical attempt. Withheld anecdote drafts appear in the separate experience audit. A mixed response that lacks supported patient reports carries a partial-relevance label and retains its clinical evidence score. Superseded repairs are excluded. Substantive paraphrases with different wording can still count separately.
5. **Overall.** Divide E, P and U by E + P + U to obtain their shares. Overall = E share × clinical component + P share × patient component. Unsupported share contributes zero. Computation uses full precision and rounds returned scores to two decimal places. No publishable facts yields a null score, including complete abstentions and patient requests with no publishable observations or clinical answer. A skipped patient lane carries no clinical penalty.

The stream retains its original `trust_score` object. The optional `trust_score_v2` sibling holds source-level factors, claim quality, composition, relevance, gaps and limitations. PostgreSQL saves the completed event. The consumer reads v2 when present and displays the saved v1 otherwise. Pre-grounding clarification responses can still use the original no-score contract. V1 clients continue to read their existing field.

## Offline comparison

From the repository root, with the local development artifacts available, run:

```text
python -m scripts.evaluate_trustscore_v2 data/reports/trustscore-frozen-v2-dev-audit.jsonl data/evaluation/review/trustscore_dev_claims.csv data/calibration/trustscore_calibration_v1.json
```

The runner joins the frozen claim wording, question ID and revision to the reviewed packet. It includes all 43 reviewed development candidates from 13 questions, including superseded candidates at this diagnostic stage. It compares **claim** scores, since the old packet lacks comparable answer relevance and completeness labels.

| Development candidate metric | V1 support × 100 | V2 evidence quality × 100 |
|---|---:|---:|
| Mean | 83.72 | 87.83 |
| Population standard deviation | .87 | 13.83 |
| Min–max | 78.22–84.15 | 0–93.16 |
| Mean, 36 supported labels | 83.84 | 90.02 |
| Mean, 7 unsupported labels | 83.11 | 76.59 |
| Pairwise AUROC, ties half credit | .488 | .619 |

V1's artifact contains slope .5054439625463937 and intercept 1.278608553593828. The positive intercept, shallow slope and 36/43 positive labels explain its narrow range. Its in-sample Brier score is .1344 and ten-bin ECE .0364. V2 weights are product choices. Reporting probability calibration error for them would be misleading. Reviewed unsupported cases still reach 91.26 under v2. Source reputation cannot correct an incorrect verifier judgment. Review independence is unestablished for the development packet. The [archived reserved evaluation](final_research_evaluation.md) used model-reviewed labels, with 8/8 published test claims supported and no negative pairs for discrimination. We did not tune on those questions or report them as fresh validation.

For the same fixture claim, the runner produces 91.26 clinical-only, 68.44 with a clinical gap, 45.63 with partial relevance, 22.81 alongside a contradiction, 50.63 with one verified anecdote, 37.09 with two, and 10.00 for the anecdote alone. Complete abstention and complete irrelevance with withholding produce no score. These controlled differences test policy behavior. They do not establish clinical validity.

## Local browser verification

| Question | Overall | Observed evidence |
|---|---:|---|
| What is type 2 diabetes? | 89.42 | Clinical only, E1/E2 |
| What are the common side effects of metformin? | 84.76 | Clinical only, E1/E2 |
| What do patients report about taking metformin? | 58.85 | Mixed response, clinical 85.78; patient 10.00; four E units, one P unit and one withheld unit. P2 opened the Druglib citation card. |
| What are the clinical side effects of metformin, and what do patients report? | 55.58 | First run, clinical 83.37. Both anecdotal candidates were withheld. |
| Same combined question, repeated on the final build | 57.25 | Clinical 83.37 and patient 10.00. Four clinical units, one verified Druglib observation (P3) and one withheld unit. The P3 source card opened. |
| What treatments are available for type 2 diabetes? | 51.33 | General diabetes management, relevant; clinical 68.44 with a reported gap, 25% withheld units. |

After refresh, the saved 58.85 response restored its original breakdown. Opening a different, pre-v2 conversation displayed its saved 8.4/10 and an unscored turn. The patient-only cap was exercised deterministically. The live experience prompt generated clinical material too.

The main remaining validation need is independently reviewed, answer-level relevance and coverage across more topics, with genuine negative examples. Further evaluation should test source independence, semantically duplicated claims, topical fit of patient observations and the heuristic claim-type patterns before changing these weights.
