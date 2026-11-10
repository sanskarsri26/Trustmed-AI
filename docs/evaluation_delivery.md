# Evaluation implementation and delivery record

## Subsequent local benchmark work (2026-11-10)

The earlier status below is a historical delivery record. The current checkout now
also includes an executable 13-question retrieval development run and a
checksum-verified BEIR NFCorpus test importer and runner. See
[run_retrieval_benchmark.md](run_retrieval_benchmark.md) and
[nfcorpus_benchmark.md](nfcorpus_benchmark.md). The external run measures article
retrieval with official graded qrels; answer-generation and clinical-review
benchmarks remain pending because those systems and judgments do not exist yet.

## Implemented

- Offline EvaluationAgent with dataset/split reports, per-question diagnostics,
  metric coverage, seeded bootstrap intervals, and input fingerprints.
- Local benchmark converters for HealthSearchQA, PubMedQA, MedQA, and original
  1-based MedMCQA records, plus curated cases.
- BM25/dense retrieval adapter and import/retrieve/score commands.
- Retrieval, answer-label, reviewed claim/citation, conflict, abstention,
  source-type, confidence calibration, evidence correlation, and efficiency scores.
- Gold-field isolation, complete system/question grids, and limited leakage checks.

See [the evaluation guide](evaluation_agent.md) for metric definitions, formats,
benchmark scope, proposed experiment sizes, and commands.

## Validation

- 63 tests passed using Python 3.12, including 12 new evaluator tests.
- Ingestion tests were excluded because BeautifulSoup (`bs4`) is unavailable.
- CLI benchmark import and scoring were checked on synthetic records.
- CLI BM25 retrieval and scoring, including corpus fingerprint validation, passed
  an integration check on synthetic records.
- Existing model-dependent tests use fake encoders; no real dense model benchmark
  was run for this change.
- Ruff was unavailable and could not be installed because network access failed.
- Actual held-out benchmark runs, human/validated-judge annotations, and published
  performance results remain pending. Unit-test success is not medical validation.

## Publication status

The implementation is organized into exactly 20 local commits after the downloaded
main snapshot. The GitHub branch `feature/evaluation-agent` was created separately,
but these implementation commits have not been uploaded or merged.

Publication attempts failed because the connected GitHub account returned HTTP 404
for this private repository, and terminal Git could not resolve `github.com`.
Browser file uploads were also unavailable. No remote merge is claimed.

The local repository began from a downloaded archive, so its snapshot root is not
the real upstream commit. Do not force-push this local history or merge unrelated
histories. Transfer only the 20 implementation commits using the exported mail
patch against a normal authenticated clone. This preserves the real upstream
ancestry while keeping all 20 changes as individual commits.

## Apply and publish from an authenticated normal clone

Confirm the working tree is clean before starting. Review any upstream changes
since snapshot `22a400286ded72e532c2279ca38571081c010590`; resolve patch conflicts
without discarding other contributors' work.

```sh
git fetch origin
git switch --track origin/feature/evaluation-agent
git am /absolute/path/TrustMed_Evaluation_20_Commits.patch
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
git push origin feature/evaluation-agent
```

If that branch already exists locally, switch to it and verify it matches the
remote instead of using `--track` again. If `git am` reports a conflict, resolve
and use `git am --continue`, or use `git am --abort` to return to the initial state.
Install the project's existing development dependencies to run the full checks.
Formatting or review fixes can be folded into the final implementation commit
before the first push if exactly 20 feature commits must be retained.

Open a pull request from `feature/evaluation-agent` to `main`, review the diff,
and merge using **Create a merge commit** after checks pass. A squash merge would
collapse the requested commit history. Record the resulting PR URL, merge SHA,
and final check results here after publication succeeds.
