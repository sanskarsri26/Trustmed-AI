# Routing and TrustScore fixes — November 14, 2026

The consumed routing regressions now pass, and TrustScore discrimination is
measured on a balanced challenge that includes unsupported candidates. The
challenge also exposed a verifier polarity error, which has been corrected.
The original research results remain unchanged in their archived report.

## Routing

The earlier router recognized too few exact concepts. The local terminology
now covers fasting glucose/FPG, oral glucose tolerance/OGTT, urine albumin and
creatinine/UACR, blood ketones, C-peptide, hypoglycemia, prediabetes, insulin
glargine/Lantus and glipizide. These are source-backed **local** concepts; no
external clinical codes were invented. Existing concept-release IDs are kept
stable. Bare “insulin” remains unresolved, and qualified insulin phrases no
longer trigger a misleading bare-term warning.

| Check | Before | After |
| --- | --- | --- |
| Consumed validation routing | 0/3 | 3/3 |
| Consumed test routing | 1/3 | 3/3 |
| Combined six-case live rerun | — | 6/6 exact specialist sets |
| Post-fix probes | — | 22/22 |

The probe suite includes Drug, Clinical, Lab, mixed roles and no-specialist
controls. The C-peptide live smoke now selects Lab and publishes three cited
factual claims. Its prior evidence-gap behavior was recorded separately.

The six consumed questions are now regression cases. The 22 probes assess the
expanded vocabulary and paraphrases; they are not an untouched held-out clinical
benchmark or evidence that every unfamiliar medical term will route correctly.

## TrustScore discrimination

Published-only evaluation excluded unsupported claims because finalization
withheld them. A new **candidate-stage** challenge scores claims before that
filter. Eleven supported original claims are paired with eleven synthetic
negations, across eight source-question groups. The candidate texts, source
fingerprints and model-assisted labels are frozen in the challenge configs.
The scorer uses the real canonical provenance check, Voyager verifier and the
unchanged handoff calibration. No calibration fitting uses these labels.

The separate review call initially missed one negation: its rationale affirmed
the source while approving a claim that denied it. Codex source inspection
adjudicated that label as contradicted. The raw model output is retained. Both
before/after measurements use the **same frozen adjudicated labels**; no
unfavorable candidates were dropped.

The verifier instructions now explicitly assess negation scope, denial of
causal explanations and conflict between a rationale and the literal claim.
They require the entire claim's polarity to be supported, and request
insufficiency when a negative assertion is not established.

| Diagnostic | Before fix | After fix |
| --- | --- | --- |
| Supported / unsupported reviewed candidates | 11 / 11 | 11 / 11 |
| Comparable supported–unsupported score pairs | 121 | 121 |
| Pairwise AUROC/concordance | .909 | 1.000 |
| Verifier decisions | 13 supported, 9 contradicted | 11 supported, 11 contradicted |

After the fix, supported scores span 8.358–8.415; unsupported candidate scores
are 7.822. Every supported candidate outranks every unsupported one. The 95%
source-group bootstrap interval is [1, 1] on these eight groups. This degenerate
interval describes the observed synthetic pattern; it is not certainty about
future natural medical claims.

**Discrimination and absolute calibration are different.** The frozen,
support-heavy calibration still gives unsupported *audit candidates* a high
absolute value. On this balanced challenge, Brier error is .319 and ECE is .472.
The experiment establishes separation on this diagnostic, not good probability
calibration or medical correctness. The artifact was deliberately not refitted
on the challenge or the consumed test. Unsupported claims remain excluded from
publication, and evidence-gap answers remain unscored. Controlled finalization
smokes repeated both previously missed negative claims through verification and
a failed repair: both published zero claims and displayed a null score.

These are model-assisted source judgments and synthetic logical contrasts.
Verifier and primary reviewer share a model family; one explicit source conflict
was adjudicated by the Codex assistant. No human review, independent-model
consensus or fresh natural-generation generalization is claimed.

## Artifacts and reproduction

- [Follow-up metrics](research/routing_trustscore_followup_2026_11_14.json)
- [Routing probes](../configs/routing_followup_v1.json)
- [Candidate challenge](../configs/trustscore_discrimination_challenge_v1.json)
- [Frozen source-review labels](../configs/trustscore_challenge_labels_v1.json)
- Raw candidate outputs, verifier usage, label provenance and live reruns remain
  under `data/reports/` in this workspace.

With the private environment exported and original research artifacts retained:

```sh
python -m scripts.check_trustscore_discrimination score \
  --frozen-labels configs/trustscore_challenge_labels_v1.json \
  --output data/reports/trustscore_repeat
python -m pytest -q
```

The challenge requires its fingerprinted source outputs and canonical corpus
in PostgreSQL. Its deliberately false candidate statements are evaluation-only;
none are ingested as clinical evidence or published as answers.

Verification: **336 Python tests passed, 3 opt-in integration skips**; lint,
formatting and whitespace checks passed.
