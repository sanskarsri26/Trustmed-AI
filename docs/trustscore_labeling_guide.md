# TrustScore review guide

Review one factual claim at a time in `data/evaluation/review/trustscore_dev_claims.csv`. Use only the authoritative passages shown for the claim's cited E IDs. The passages, sources, and URLs are JSON objects keyed by citation ID. A cited ID missing from those objects is unavailable for support.

- **1 — Supported.** The cited authoritative evidence supports the whole claim at the same or weaker level of certainty. Check the population, comparison, units, and scope.
- **0 — Not supported.** The claim is unsupported, contradicted, materially incomplete, stronger than its evidence, or relies only on an invalid citation or an anecdotal P citation.

Judge evidence support for the exact wording. Leave `support_label` blank until you have reviewed the claim and use `reviewer_notes` for uncertainty or adjudication. The model verification state is reference information. Preserve query IDs, claim IDs, raw scores and split fields.

The routing, abstention, memory and patient-experience packets are separate reviews. Record expected roles independently from observed roles. Assess abstention using only supplied evidence. For memory, judge the interpretation of the follow-up. For anecdotes, check fidelity to P passages and flag generalizations. Blank review fields need a human judgment.

Fit on the frozen development package only. Use reviewed validation claims to evaluate the frozen artifact. Reserve test claims for final reporting.

```powershell
python -m scripts.fit_trustscore_calibration --input data/evaluation/review/trustscore_dev_claims.csv --output data/calibration/trustscore_calibration_v1.json
python -m scripts.fit_trustscore_calibration --input REVIEWED_VALIDATION.csv --evaluate data/calibration/trustscore_calibration_v1.json
```

Create the output directory first if needed. Both commands report artifact metadata, input fingerprint, class counts, Brier score, log loss, and bins. The fitting command requires a fully labeled development file with both classes and refuses to overwrite an artifact. Development diagnostics describe fit quality on the training data.
