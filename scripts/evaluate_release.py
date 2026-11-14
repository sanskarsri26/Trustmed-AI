"""Freeze/verify evaluation data or score a verified split with the benchmark evaluator."""

import argparse
import json
from pathlib import Path

from trustmed.evaluation.releases import (
    SPLITS,
    freeze_release,
    select_for_scoring,
    verify_release,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("freeze", "verify", "preflight", "score", "audit"))
    parser.add_argument("--release", type=Path, default=Path("data/eval/releases/v1"))
    parser.add_argument("--version", default="v1")
    parser.add_argument("--review-of", type=Path, help="Prior frozen release for review-only edits")
    parser.add_argument("--split", choices=SPLITS, default="dev")
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "audit":
            from trustmed.evaluation.benchmark_agent import fingerprint, read_records
            from trustmed.evaluation.system_audit import summarize_audits

            if not args.predictions or not args.output:
                parser.error("audit requires --predictions and a fresh --output")
            records = read_records(args.predictions)
            report = {
                "scope": "engineering observations; verification decisions are not human labels",
                "audit_fingerprint": fingerprint(records),
                **summarize_audits(records),
            }
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as handle:
                json.dump(report, handle, indent=2, allow_nan=False)
                handle.write("\n")
            return
        if args.command == "freeze":
            print(
                json.dumps(
                    freeze_release(args.release, args.version, review_of=args.review_of), indent=2
                )
            )
            return
        manifest, rows = verify_release(args.release)
        if args.command == "verify":
            print(json.dumps(manifest, indent=2))
            return
        if not args.corpus:
            parser.error("--corpus is required for preflight and score")
        try:
            from trustmed.evaluation.benchmark_agent import (
                EvaluationAgent,
                check_leakage,
                read_records,
            )
        except ModuleNotFoundError as exc:
            if exc.name != "trustmed.evaluation.benchmark_agent":
                raise
            raise ValueError("Requires the Milestones 10â€“12 benchmark evaluator") from exc
        corpus = read_records(args.corpus)
        questions = [q.benchmark_record() for q in rows]
        leakage = check_leakage(questions, corpus)
        if args.command == "preflight":
            print(json.dumps({"release": manifest, "leakage": leakage}, indent=2))
            return
        if not args.predictions or not args.output:
            parser.error("score requires --predictions and a fresh --output")
        selected = select_for_scoring(rows, args.split)
        ids = {d["document_id"] for d in corpus}
        missing = {d for q in selected for d in q.relevant_document_ids} - ids
        if missing:
            raise ValueError(f"Judged documents absent from corpus: {sorted(missing)}")
        report = EvaluationAgent().evaluate(
            [q.benchmark_record() for q in selected], read_records(args.predictions), corpus
        )
        report["evaluation_release"] = manifest
        report["release_leakage"] = leakage
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, allow_nan=False)
            handle.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
