# Reviewed local pilot: validation-v1 and test-v1

This review-only bundle preserves the question identities and splits in
`../v1`. Development bytes are unchanged. Validation and test judgments were
finalized from the supplied integration snapshot before validation retrieval.

| Split | Judgment version | Questions | Positive documents | Positive section units |
| --- | --- | ---: | ---: | ---: |
| validation | validation-v1 | 3 | 8 | 16 |
| test | test-v1 | 3 | 8 | 27 |

`review.json` names the reviewer/method, assigns all 13 documents a 0/1/2
relevance grade for each held-out question, cites supporting snapshot passages,
and records interpretation decisions. This is **one AI source review**; no
human review, clinical consensus, or inter-rater agreement is claimed. The
initial v1 records had no held-out relevance judgments to verify. The review
is independent of validation retrieval outputs.

Positive grades: 1 = useful partial/contextual evidence, 2 = direct adequate
evidence under the recorded interpretation. Binary P/R/MRR use grades > 0.
nDCG uses exponential gains `2**grade - 1`. Document grade is the maximum
positive section grade. All other snapshot section units are assigned 0.

Section units use the exact document ID and full stored section path. Missing
titles form one `[unsectioned]` region per document. Some source extraction
headings are broad or misleading. A region-level hit does not establish that
the retrieved chunk itself supports the answer; see the cited chunk IDs and
review notes for the actual supporting passages.

The ambiguous validation-002 wording is interpreted as **recognition** of a
severe/worsening episode, not evidence that ordinary early symptoms predict
severity. Test prevention and kidney-testing topics overlap development;
these questions cannot establish independent-topic generalization. The small
sample and single reviewer limit the strength of every comparison.

The full-release corpus preflight remains **REVIEW** for an exact FAQ heading
overlap in development q002. The reviewer disposition is frozen in
`review.json`. No exact question containment was found for validation/test;
this does not rule out paraphrase or pretraining leakage.

Frozen release fingerprint:
`cc05344b28a47a4b70c7cea5d87664383bd11281741f4fc47b7f2f7f0658c84f`.

Corpus and chunks must match the exact byte hashes in `review.json`. The raw
snapshot matches its supplied provenance summary. Cleanup and chunking were
reproduced in memory and match all supplied records; no input was rewritten.
The original corpus-config hash matches this checkout's YAML with CRLF line
endings. Both original and current file hashes are documented in the audit.

Run `python scripts/evaluate_release.py verify --release data/eval/releases/v2`
to check the frozen manifest. Follow the validation-only command in
`docs/validation_review_2026_11_10.md`. Test is reviewed and frozen **but must
remain unscored until retrieval and system choices are finalized**. The
validation runner has no test option. NFCorpus stays a separate benchmark.
