# Integration evaluation review — 2026-11-10

**Status: source review pending; validation and test unscored.** The exact expanded
corpus is missing locally. No reviewed `validation-v1` or `test-v1` release is
claimed. No retrieval configuration, corpus, storage, or embedding generation was
changed in this work.

The integration baseline is `4ab88fc`, an ancestor of this checkout's
`971d0fb` on `main`. The intervening work adds route-pilot preparation, scoring,
and documentation. That separate pilot's previously reported test scores are
not results for the local TrustMedAI held-out test in `releases/v1`.

## Artifact audit

The frozen v1 manifest verifies unchanged:
`9430ed7a6c380ee164355104920acae9a698c6323fe2c2a7f033a756fcc06f95`.
Validation and test each contain three pending questions and **zero** document
or section judgments. There are no existing disagreements between reviewers
to adjudicate; the initial relevance annotations still need to be made.

The supplied data directory was checked, including ignored files. It contains
only the old cleaned `medlineplus_documents.jsonl` and
`medlineplus_chunks.jsonl` for this local corpus. It does not contain:

- `data/cleaned/expanded_documents.jsonl` (13 documents at integration);
- `data/chunks/expanded_chunks.jsonl` (205 chunks at integration);
- the corpus provenance ledger and summary;
- the optional Sol embedding artifact directory.

Required handoff: the **retained** cleaned/chunk snapshot plus provenance
ledger/summary and their checksums. The raw snapshot is useful for inspecting
extraction issues. Saved Sol vectors are optional because on-demand encoding
is already supported. Re-fetching source pages would create a different
snapshot and cannot establish judgments for the integration corpus.

No leakage PASS/REVIEW/FAIL is assigned to the missing snapshot. A missing
input is an incomplete preflight, not evidence of contamination or its absence.

## Independent question review before viewing rankings

These are review issues and proposed interpretation rules, **not finalized
medical relevance labels**. The full corpus must be read without retriever
scores to identify all relevant documents and sections, including alternate
sources. A page title or topic match alone is insufficient.

| Question ID | Review issue / decision needed before freeze |
| --- | --- |
| validation-001 | Require evidence comparing both named tests. A section covering just one can be partially relevant, but generic diagnostic-test lists should not automatically receive a direct-answer grade. Inspect all diagnostic sources. |
| validation-002 | “Early signs” and “severe ... episode” create ambiguity about the target evidence. Record an explicit interpretation separating general warning signs from evidence addressing severity. If the wording cannot support a stable judgment, retain disputed status and exclude the whole validation release from scoring until resolved. Do not silently rewrite this frozen question. |
| validation-003 | This is a label-navigation question. Judge the actual regimen-change section and its evidence, rather than every insulin-related page. Record the exact full section path and label version from the retained snapshot. |
| test-001 | Judge evidence explaining the ratio's utility; a mention of testing alone is not necessarily sufficient. Shares a kidney-testing topic with dev q011: record topic overlap as REVIEW, not an exact duplicate or a claim of independent topic generalization. |
| test-002 | Strong topic overlap with dev q004 (prevention). Preserve question identity; document this limitation before freeze. No retrieval outputs should be generated to decide relevance. |
| test-003 | Require evidence about the named combination and the requested monitoring/precautions. Do not infer relevance solely from a single-component medication page. Inspect actual snapshot passages. |

Use 0 = irrelevant, 1 = useful partial evidence, 2 = direct sufficient evidence
if graded judgments are adopted. Every positive document/section needs a
source-linked rationale. Inspect the whole 13-document corpus rather than
only a retriever pool; pool-only recall would have a different denominator.
Record uncertain cases, initial judgments, resolution, reviewer identity
(AI review must be identified as AI), and evidence locations. No human or
second-reviewer agreement should be claimed without that review.

Cross-split topic reuse is not itself answer-key leakage, but it limits claims
about generalization. Preserve the existing wording/splits when making a
review-only release; revised questions require a separate dataset revision.
Development remains available for debugging and tuning only.
