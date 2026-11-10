# Frozen Drug, Clinical, and Lab retrieval pilot

The presentation calls for 120 route-stratified questions. The tracked
[`route_pilot_v1.jsonl`](../data/eval/route_pilot_v1.jsonl) freezes 40 questions
per route: 14 Clinical, 13 Drug, and 13 Lab in development (40 total); the
remaining 26, 27, and 27 respectively are test (80 total). Questions come
from original [MedQuAD](https://github.com/abachaa/MedQuAD) XML at revision
`577bd37b96c02d1833b2c9eed2de9f96964e96cb`. MedQuAD's README identifies
its CC BY 4.0 license. The preparation script pins the archive SHA-256
`161d948f8ce8f82accca1f5769a512dff2a01af2b3004d48f2b3da2758a38a09`.
We selected one original question per distinct source page using a fixed hash,
then fetched the corresponding live MedlinePlus page. Selection preceded the
retrieval run. The corpus has 120 pages and 681 chunks in the 2026-11-10 run.

This is a **source-linked proxy** benchmark until passage reviews are complete.
The source URL yields one presumed relevant document ID per question. It is not
an independent relevance judgment; a source page can be relevant while a
particular retrieved chunk is not. Many original questions explicitly contain
the page title, so the document ranking task is often easy. Clinical and Lab
proxy scores must not be presented as medical answer quality or specialist-agent
performance. The three *retrievers* run on the same corpus; no Drug, Clinical,
or Lab agent exists yet. Pages can change, so keep generated corpus snapshots
and report input hashes for comparisons. The tracked questions alone do not
reproduce the exact 2026-11-10 page contents.

## Prepare and run

From the repository root after the [README setup](../README.md#run-the-evaluations):

```sh
python scripts/prepare_route_pilot.py --output data/benchmarks/route_pilot_v1
python scripts/run_route_pilot.py --output data/reports/route_pilot_v1_run_001
```

The frozen questions are already tracked. Preparation fetches their current
MedlinePlus pages; it does not reselect questions. If building a new pilot from
the original MedQuAD release in an otherwise empty workspace, pass
`--download --questions path/to/new_pilot.jsonl` and review the resulting
selection before treating it as a new frozen version. Output directories must
be new. Dense retrieval downloads its configured model on the first run.

The run writes `report.json`, `predictions.jsonl`, `pool.jsonl`,
`rankings.jsonl`, and two `reviewer_*.template.jsonl` files. The report gives
source-linked proxy document P@1, Recall@5, observed MRR, coverage, failure
rates, route strata, paired question-level deltas, and input fingerprints.
Generated corpora and reports are local and ignored by Git. See the
[measured run](route_pilot_run_2026_11_10.md) for current numbers.

## Two independent passage reviews

Each template contains the same **1,995 unique question–passage cases** in a
different random order. Case IDs allow merging; system names, ranks, chunk IDs,
and document IDs are hidden from reviewers. The source URL and title remain so
reviewers can inspect context. Give one template to each reviewer separately,
without `pool.jsonl`, `rankings.jsonl`, or the other reviewer's file. Each
reviewer replaces every `"relevance": null` with an integer:

| Label | Passage judgment |
| --- | --- |
| 0 | Does not contain information that answers the question, or is misleading. |
| 1 | Partly answers the question or supplies useful but incomplete evidence. |
| 2 | Directly and adequately answers the question. |

Judge the **displayed passage**, not the likely quality of its parent page.
Preserve `case_id` and use one row per case. Reviewers should log uncertain
cases separately; the scorer requires an explicit 0, 1, or 2 for every case.
After both reviewers finish:

```sh
python scripts/review_route_pilot.py \
  --run data/reports/route_pilot_v1_run_001 \
  --reviewer-1 path/to/reviewer_1.jsonl \
  --reviewer-2 path/to/reviewer_2.jsonl \
  --output data/reports/route_pilot_review_001
```

The first pass reports exact agreement and Cohen's kappa. If labels disagree,
it writes `adjudication.template.jsonl` and **does not score retrieval**.
A third reviewer or joint adjudication fills its `relevance` values, then rerun
with a new output directory and `--adjudication path/to/adjudication.jsonl`.
The final report uses relevance > 0 for passage P@5, recall over the **judged
pool** at 5, and reciprocal rank observed in top 10. It reports development
and test, overall and by route, plus paired deltas and seeded bootstrap
intervals. Questions with no positive pooled passage are listed and excluded
from relevance-dependent aggregates; inspect them before drawing conclusions.
Neither the template nor the source-linked proxy is a human review.

Once answer systems exist, run them on these same frozen questions and obtain
separate blinded reviews for answer correctness, factual claims, citation
support, abstention, and uncertainty. The current retrieval run cannot supply
those results.
