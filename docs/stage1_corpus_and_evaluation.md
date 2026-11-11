# Stage 1: authoritative corpus and frozen evaluation workflow

This workflow uses the repository's cleanup and chunking tools. The development questions
and judgments come from the Milestones 4–12 baseline (`6524835`).

## Corpus

```text
Manifest -> MedlinePlus HTML  |
         -> CDC article HTML | -> Document JSONL -> cleanup -> Chunk JSONL
         -> DailyMed SPL XML |         |
                                       +-> provenance ledger + summary
```

Five documents cannot cover the range of topics or competing evidence encountered in
real retrieval. The manifest adds sources for type 1 diabetes, prevention, glucose and
kidney testing, hypoglycemia, and two prescribing labels. All three sources emit the
same Document contract: downstream code can consume the text, source, URL, and IDs
without knowing the original wire format. Source-specific details such as SET ID, label
version, effective time, domain and topic are retained as metadata. The existing
MedlinePlus command and pilot IDs are preserved.

The manifest caps the number of explicit records, serializes requests with a delay,
does not follow redirects, and bounds response sizes. Exact canonical identifiers and
normalized content hashes identify duplicates. The first matching document is included;
the ledger keeps excluded duplicate provenance and the retained document ID. No semantic
near-duplicate detection is used. Each failed or disabled entry remains visible.
DailyMed uses its [documented SPL endpoint](https://dailymed.nlm.nih.gov/dailymed/webservices-help/v2/spls_setid_api.cfm).
The selected record is the version served at fetch time; keep the local raw snapshot,
ledger and hashes to reproduce that corpus because upstream sources can change.

```powershell
python scripts/ingest_corpus.py
```

Outputs: raw expanded Document JSONL, corpus_manifest.jsonl, and a summary with source
counts, words, failed/duplicate counts, and input/output SHA-256. The command refuses
existing output paths and returns nonzero for a partial ingest. Choose fresh output
paths for another run. Local corpus files, manifests, vectors, caches, and logs stay
out of Git. The old pilot file remains unchanged.

Measured: 13/14 included (8 MedlinePlus, 3 CDC, 2 DailyMed), one CDC overview HTTP 403,
zero duplicates, 35,142 raw words. The later pipeline produced 34,999 cleaned words and
205 chunks. The 403 is recorded, not treated as an empty successful article.
The chunker retained some very short fragments; inspect passage quality before drawing
broader conclusions.

## Evaluation

For the integration-baseline audit, pending independent review, and validation-only
runner, see [the current validation review](validation_review_2026_11_10.md).

```text
Original 13 dev prompts and labels -> dev
New pending prompts                 -> validation / test
                         independent review -> new frozen version
                                  fingerprint verification -> benchmark report
```

Development is for debugging; validation is for choosing settings; test is for the
final comparison after settings are locked. Repeatedly tuning on test results teaches
the system about the test and inflates its apparent performance. A freeze records
exact split-file hashes, question counts and judgment/review counts. It detects edits
but does not make visible questions secret. Keep future held-out material restricted
from people doing tuning when needed.

v1 has 13 dev, 3 validation and 3 test questions. The 13 legacy questions and judgments
were copied without rewriting their wording; document titles were mapped to source IDs.
New prompts have no invented judgments. They remain pending, and score rejects
validation/test until all selected questions are reviewed. This is a local pilot,
not an external benchmark. The existing HealthSearchQA, PubMedQA, MedQA and MedMCQA
importers remain unchanged.

A teammate copies the three JSONL files to a new version directory, reviews source
documents/sections, adds their IDs and updates judgment_version and review_status
(pending, reviewed, or disputed). Keep notes separately without personal identifiers.
Use freeze --review-of to reject edits to question wording, IDs, source, domain or
split. Disputed records must be resolved before scoring. Never edit an existing
frozen manifest. Freeze review changes in a new version and verify it before scoring.

```powershell
python scripts/evaluate_release.py verify
python scripts/evaluate_release.py freeze --release data/eval/releases/v2 --version v2 --review-of data/eval/releases/v1
```

With the Milestones 4–12 stack available, run release preflight with --corpus, then
generate predictions with the existing evaluate_agent.py retrieve command against the
appropriate release split JSONL. Use evaluate_release.py score --split dev --corpus
CORPUS --predictions PREDICTIONS --output REPORT. The report includes the verified
evaluation version, release SHA-256, leakage findings and the existing corpus fingerprint
checks. Preflight checks every split; ordinary exact FAQ overlap remains REVIEW, and
explicit benchmark contamination remains FAIL.

The expanded run gave 1 REVIEW (q002 FAQ overlap), 0 FAIL. The BM25 development smoke
run completed 13/13, P@1 0.3077 and observed MRR 0.5897 against legacy judgments.
New articles have not been judged comprehensively, so the figures are a workflow
check, not a fair claim that expansion improved or worsened relevance. No validation
or test scoring was run. Local tests: 23 passed; isolated later stack: 84 passed.
Ruff lint/format and Git whitespace checks passed.

## Sol checkpoint

```text
Local: source code, ingestion, tests, small runs, evaluation
Sol:   verified environment -> tiny Slurm smoke job -> larger embedding batches
                                             -> vectors + row IDs + manifest
                                             -> retrieval experiments
```

A login node is for shell access and job submission. A Slurm job is a resource request
and program scheduled on a compute node. Embedding generation is a useful first batch
workload because chunk encodings are independent and can be computed in batches.
The future output will map each vector row to a chunk ID and document ID and record the
pinned model revision and chunk-file hash. Those mappings will let Dense and Hybrid
reuse vectors for exactly the same passages that BM25 searches as text. Sol supplies
compute and shared artifact storage; it does not add a TrustMedAI agent or runtime layer.

Verify the cluster configuration before choosing accounts, partitions, QoS, modules,
resources, environments or caches. No Sol job or batch embedding entry point was
created. Verify write access to /data/courses/class_cse57382398fall2026 before choosing
a project subdirectory. Verify a tiny job reaches COMPLETED and its vectors and row
metadata are readable, finite and aligned before creating a production embedding job.
