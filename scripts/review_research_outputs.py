"""Prepare blinded review packets, then run resumable model-assisted source review."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from trustmed.evaluation.benchmark_agent import fingerprint, read_records, write_records
from trustmed.evaluation.research_review import SourceJudge


def prepare(root, output):
    if output.exists():
        raise ValueError("Use a new packet directory")
    dev = Path("data/reports/final_matched_schema_20261114")
    questions = {q["id"]: {**q, "split": "dev"} for q in read_records(dev / "questions.jsonl")}
    questions.update({q["id"]: q for q in read_records(root / "answers/questions.jsonl")})
    predictions = read_records(dev / "predictions.jsonl") + read_records(
        root / "answers/predictions.jsonl"
    )
    retrieval = read_records(root / "retrieval/predictions.jsonl")
    by_query = {key: {} for key in questions}
    for row in predictions + retrieval:
        for passage in row.get("evidence", [])[:5]:
            by_query[row["question_id"]][passage["chunk_id"]] = passage
    audit = json.loads(Path("data/eval/releases/v2/review.json").read_text())
    mapping, answer_packets, passage_packets = [], [], []
    for key, q in sorted(questions.items()):
        chunks = sorted(by_query[key], key=lambda chunk: fingerprint([573, key, chunk]))
        refs = [
            {
                name: passage.get(name)
                for name in ("chunk_id", "source_name", "title", "url", "passage_text")
            }
            for chunk in chunks
            for passage in [by_query[key][chunk]]
        ]
        for i, ref in enumerate(refs, 1):
            ref["passage_id"] = f"R{i}"
        pid = fingerprint(["passage", key])[:24]
        common = {"question": q["question"], "reference_evidence": refs}
        if key in audit["questions"]:
            common["interpretation"] = audit["questions"][key]["rationale"]
        passage_packets.append({"packet_id": pid, **common})
        mapping.append(
            {
                "packet_id": pid,
                "kind": "passage",
                "question_id": key,
                "split": q["split"],
                "chunk_ids": {ref["passage_id"]: ref["chunk_id"] for ref in refs},
            }
        )
        for row in sorted(
            (r for r in predictions if r["question_id"] == key), key=lambda r: r["system"]
        ):
            aid = fingerprint(["answer", key, row["system"], fingerprint(row)])[:24]
            packet = {
                "packet_id": aid,
                **common,
                "answer_text": row.get("answer_text", ""),
                "claims": row.get("claims", []),
                "cited_evidence": [
                    {
                        name: p.get(name)
                        for name in (
                            "evidence_id",
                            "chunk_id",
                            "source_name",
                            "title",
                            "url",
                            "passage_text",
                        )
                    }
                    for p in row.get("evidence", [])
                ],
            }
            answer_packets.append(packet)
            mapping.append(
                {
                    "packet_id": aid,
                    "kind": "answer",
                    "question_id": key,
                    "split": q["split"],
                    "system": row["system"],
                    "prediction_sha256": fingerprint(row),
                    "prediction_failed": bool(row.get("error")),
                }
            )
    output.mkdir(parents=True)
    write_records(questions.values(), output / "questions.jsonl")
    write_records(predictions, output / "predictions.jsonl")
    write_records(mapping, output / "private_mapping.jsonl")
    write_records(answer_packets, output / "answer_packets.jsonl")
    write_records(passage_packets, output / "passage_packets.jsonl")
    (output / "manifest.json").write_text(
        json.dumps(
            {
                "scope": "Model-assisted only, accepted by user. No human review claimed.",
                "answer_packets": len(answer_packets),
                "passage_packets": len(passage_packets),
                "prediction_sha256": fingerprint(predictions),
                "mapping_sha256": fingerprint(mapping),
                "blind_fields": [
                    "system",
                    "TrustScore",
                    "pipeline_verification",
                    "latency",
                    "model",
                ],
                "reference_limit": (
                    "Shared pooled evidence; uncorroborated does not imply medically false."
                ),
            },
            indent=2,
        )
        + "\n"
    )


def judge(packets_dir, workers):
    from trustmed.orchestration.voyager import VoyagerGroundedGenerator

    generator = VoyagerGroundedGenerator()
    reviewer = SourceJudge(generator)
    jobs = [("passage", p) for p in read_records(packets_dir / "passage_packets.jsonl")]
    jobs += [("answer", p) for p in read_records(packets_dir / "answer_packets.jsonl")]
    journal = packets_dir / "review_attempts.jsonl"
    previous = read_records(journal) if journal.exists() else []
    done = {row["packet_id"]: row for row in previous if not row.get("error")}
    for kind, packet in jobs:
        if packet["packet_id"] in done and done[packet["packet_id"]][
            "packet_sha256"
        ] != fingerprint(packet):
            raise ValueError("Previously reviewed packet changed")

    def run(kind, packet):
        try:
            return {**reviewer.review(packet, kind), "kind": kind}
        except Exception as exc:
            return {
                "packet_id": packet["packet_id"],
                "packet_sha256": fingerprint(packet),
                "kind": kind,
                "error": type(exc).__name__,
                "method": "model",
            }

    pending = [(kind, packet) for kind, packet in jobs if packet["packet_id"] not in done]
    for attempt in (1, 2):
        if not pending:
            break
        failed = []
        with ThreadPoolExecutor(max_workers=workers) as executor, journal.open("a") as handle:
            futures = {
                executor.submit(run, kind, packet): (kind, packet) for kind, packet in pending
            }
            for future in as_completed(futures):
                kind, packet = futures[future]
                row = {**future.result(), "attempt": attempt}
                handle.write(json.dumps(row, allow_nan=False) + "\n")
                handle.flush()
                if row.get("error"):
                    failed.append((kind, packet))
                else:
                    done[row["packet_id"]] = row
                print(
                    json.dumps(
                        {"kind": kind, "packet_id": row["packet_id"], "error": row.get("error")}
                    ),
                    flush=True,
                )
        pending = failed
    latest = {row["packet_id"]: row for row in read_records(journal)}
    # This is a derived view; the append-only attempt journal remains intact.
    (packets_dir / "reviews.jsonl").write_text(
        "".join(json.dumps(latest[key]) + "\n" for key in sorted(latest))
    )
    print(json.dumps({"expected": len(jobs), "successful": len(done), "failed": len(pending)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "judge"))
    parser.add_argument("--root", type=Path, default=Path("data/reports/research_final_20261114"))
    parser.add_argument("--packets", type=Path, required=True)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=3)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.root, args.packets)
    else:
        judge(args.packets, args.workers)


if __name__ == "__main__":
    main()
