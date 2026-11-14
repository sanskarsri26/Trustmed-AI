# Claim-level TrustScore

A factual claim is a statement a source can support or contradict. Each generated claim is scored separately so a strong citation for one statement cannot hide weak support for another.

```text
z = clip(
    0.20R + 0.20Q + 0.15A + 0.10T + 0.10L + 0.15C + 0.10E - 0.20F,
    0, 1
)
Answer TrustScore = 10 × mean(g(z_i))
```

The score measures the strength of the supplied evidence for generated claims. It does not estimate medical correctness, patient risk, or model confidence.

| Factor | Initial project rubric |
| --- | --- |
| R | Mean reputation over distinct supporting source families. MedlinePlus, CDC, and DailyMed receive 0.95. Other sources receive 0.5. |
| Q | Direct support receives 1. Partial support receives 0.5. Other states receive 0. |
| A | The smaller of distinct supporting families and distinct supporting documents, divided by three and capped at 1. Multiple citations to one family remain visible. |
| T | Mean passage recency. Age decreases linearly to zero over ten years, using the request date. Missing or future dates receive 0.5. |
| L | The best reciprocal rank among supporting passages. Retrieval scores stay in their original retrievers. |
| C | Full support from verified cited text receives 1. Partial support receives 0.5 as a fixed coverage proxy. Other states receive 0. |
| E | For n unique verified graph claim IDs, n / (n + 2). Lexical overlap contributes zero rules. |
| F | A comparable contradiction identified in a cited passage receives 1. Without an identified conflict, the factor is zero and the assessment records that broader contradiction checking remains unassessed. |

R through E use zero when supporting evidence is absent. The rubric and weights have a version and SHA-256 fingerprint. Factors outside the unit interval are rejected. Clipping bounds the weighted sum.

The logistic mapping uses development records with a unique claim ID, raw score, and reviewed binary support label. The fit uses a regularized slope and an unpenalized intercept, persists its fingerprint and sample count, and rejects artifacts fitted against another rubric. Validation and test records are rejected by the input contract.

Run `python -m scripts.fit_trustscore_calibration --input development_claims.jsonl --output calibration.json` with reviewed rows containing `claim_id`, `raw_z`, `support_label`, and `split`.

Use `split: "development"` for reviewed claims from the evaluation release's `dev` split. Include `query_id` when claim IDs repeat across queries. The fitting command emits development-only Brier score, log loss, support rates and calibration bins. Freeze the numeric artifact before applying it to held-out records. The final response exposes the calibrated answer score as `score_0_10`. For example, a mean calibrated support of 0.82 yields an Evidence TrustScore of 8.2/10. It describes evidence support under the fitted model.

The initial local fit uses 43 development claims, with 36 supported and 7 unsupported. The small, support-heavy set yields a narrow calibrated range of 0.782–0.842 on these claims. Refit when independently reviewed development labels or a larger, more balanced development set becomes available.

The committed development CSV contains internal evidence-review labels. The fitted JSON is a generated, Git-ignored artifact. From the repository root, reproduce it with the following commands. The fitted parameters and input fingerprint are deterministic. The fit timestamp reflects when you run the command.

```powershell
New-Item -ItemType Directory -Force data/calibration
python -m scripts.fit_trustscore_calibration --input data/evaluation/review/trustscore_dev_claims.csv --output data/calibration/trustscore_calibration_v1.json
```

Pass `--calibration data/calibration/trustscore_calibration_v1.json` when running the query CLI or starting the Voyager browser backend to use the fitted score. If independent review materially changes the labels, generate a new artifact from the updated development CSV.

When no fitted artifact is supplied, the system returns raw claim scores with a null answer score. An empty claim set returns `NO_FACTUAL_CLAIMS`. Unsupported claims remain in the denominator for each scored draft. When repair produces a new draft, its entire claim set is scored again and the initial breakdown remains in the audit output.
