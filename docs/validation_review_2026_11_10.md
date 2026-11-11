# Integration evaluation review — 2026-11-10

**Update after snapshot handoff:** the source review is frozen in
[`releases/v2`](../data/eval/releases/v2/README.md), and validation has been run.
See the [validation report](validation_v1_run_2026_11_10.md) for the current
results. Test remains unscored. The initial audit and handoff instructions below
are retained as a historical record.

**Initial status: source review pending; validation and test unscored.** The exact expanded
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

## Evaluation code findings and implementation

The existing development runner does not select frozen validation questions.
The generic frozen-release bridge also dropped section labels and did not
support graded document judgments. The new validation runner addresses those
measurement gaps without modifying any retriever:

- Only verified, reviewed validation records cross the retrieval boundary.
  Test records are checked for release integrity and corpus leakage only.
- One set of predictions supplies document and section results. Errors remain
  in all-query denominators, and successful-only views are separate.
- Sections are identified by document ID and **complete section path**. A path
  such as `Parent / Child` is one retrieved section, not two synthetic ranks.
  This intentionally differs from legacy development section scoring, which
  splits headings on ` / ` and matches document titles.
  After source inspection, missing titles are represented by one `[unsectioned]`
  region per document, so relevant untitled passages are not silently omitted.
- P@1/3/5, Recall@1/3/5, observed MRR and nDCG@1/3/5 are reported at both levels.
  nDCG is binary unless reviewed positive grades are supplied. Precision uses
  K as denominator even if fewer than K unique results exist.
- Paired question bootstrap deltas use seed 573 and 1,000 resamples by default.
  Failures contribute zero. With three validation questions, these descriptive
  intervals cannot establish population-level superiority or clinical safety.
- Full chunk depth follows the existing development adapter. **Hybrid's
  implementation expands its fusion candidate depth with requested top_k**;
  the effective depth is recorded. A full-depth benchmark therefore does not
  characterize its default top-five call with 20 candidates. Coordinate any
  future change in that protocol before comparing configurations.
- Reports include split/manifest and input hashes, corpus fingerprint,
  retrieval configuration, pinned model revision, encoder metadata, saved
  vector hashes when supplied, runtime versions, Git revision and dirty status,
  bootstrap seed, predictions, failures, and a copy of runtime/evaluator source.

The new runner requires a frozen source-review ledger bound to exact corpus
and chunk SHA-256. It runs leakage preflight before initializing a model.
FAIL blocks execution; REVIEW requires a frozen acknowledgment of the exact
findings and a rationale, and remains labeled REVIEW in the report. PASS
only means these limited checks found no issue, not proof against semantic
or pretraining leakage. NFCorpus remains entirely separate.

## Resume with the retained snapshot

Read every document/section for the six held-out questions without obtaining
rankings. Resolve the issues above and create a new review-only bundle, such
as `data/eval/releases/v2`, preserving dev bytes and question identities. Use
`judgment_version: validation-v1` and `test-v1` for the reviewed splits.
Do not edit the existing v1 files or manifest.

Add `review.json` to the new bundle before freezing. Its structure is:

```json
{
  "reviewer": "Actual reviewer identifier; state AI if applicable",
  "method": "Corpus-wide review performed before inspecting system rankings",
  "corpus_sha256": "SHA-256 of exact cleaned Document JSONL bytes",
  "chunks_sha256": "SHA-256 of exact Chunk JSONL bytes",
  "questions": {
    "validation-001": {
      "status": "reviewed",
      "rationale": "Actual decision and adjudication notes",
      "evidence": [{"document_id": "actual ID", "section_title": "actual full path"}],
      "unresolved_disputes": []
    }
  }
}
```

Include real decisions for **all six** validation/test questions. The runner
requires decisions for every validation question; it does not certify the
quality or independence of a review. The manifest hashes the ledger so later
edits invalidate verification. For corpus leakage REVIEW, also include
`accepted_leakage_findings` with the exact preflight findings and a nonempty
`leakage_rationale` describing why source overlap is acceptable.

```sh
.venv/bin/python scripts/evaluate_release.py freeze \
  --release data/eval/releases/v2 --version v2 --review-of data/eval/releases/v1
.venv/bin/python scripts/run_validation_benchmark.py \
  --release data/eval/releases/v2 \
  --corpus data/cleaned/expanded_documents.jsonl \
  --chunks data/chunks/expanded_chunks.jsonl \
  --seed 573 --bootstrap-samples 1000 \
  --output data/reports/validation_v1_run_001
```

Optionally add `--embeddings data/embeddings/expanded-psavjani-841469` after
obtaining the verified artifacts. The runner accepts no test-split option.
Do not invoke the generic test scorer until retrieval/system choices are frozen.
Retain input snapshots with the report; hashes alone cannot reconstruct them.

Verification of this change uses synthetic offline fixtures, not held-out
TrustMedAI questions. The local PostgreSQL integration test requires a database
connection and was skipped; no live database parity result is claimed here.

Final local checks: **109 passed, 1 skipped**; repository Ruff lint/format and
Git whitespace checks pass. Invoking the new runner against the original
pending v1 release rejects scoring before any model initialization or output
directory creation.
