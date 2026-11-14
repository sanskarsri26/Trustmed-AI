"""Export the union of top-five chunk candidates for frozen development review."""

import argparse
import csv
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from trustmed.evaluation.benchmark_agent import read_records
from trustmed.evaluation.retrieval_metrics import normalize_title


def export_candidates(benchmark, judgments_file, output, diagnostics, baseline=None):
    queries = {row["id"]: row for row in read_records(benchmark / "questions.jsonl")}
    judgments = {row["id"]: row for row in read_records(judgments_file)}
    if queries.keys() != judgments.keys() or any(row["split"] != "dev" for row in queries.values()):
        raise ValueError("Expected the frozen development set")
    candidates, frequencies, redundancy = {}, {}, {}
    competition = {}
    for version, directory in (("baseline", baseline), ("expanded", benchmark)):
        if directory is None:
            continue
        for prediction in read_records(directory / "predictions.jsonl"):
            system, query_id = prediction["system"], prediction["question_id"]
            query = queries[query_id]
            gold = judgments[query_id]
            titles = {normalize_title(title) for title in gold["relevant_documents"]}
            sections = {
                (
                    normalize_title(section["document_title"]),
                    normalize_title(section["section_title"]),
                )
                for section in gold["relevant_sections"]
            }
            evidence = prediction["evidence"][:5]
            comparisons = competition.setdefault(query_id, {}).setdefault(system, {})
            comparisons[version] = [
                {
                    "rank": rank,
                    "title": item["title"],
                    "chunk_id": item["chunk_id"],
                    "section": item.get("metadata", {}).get("section_title"),
                    "passage_text": item["passage_text"],
                }
                for rank, item in enumerate(evidence, 1)
            ]
            if version == "expanded":
                frequencies.setdefault(system, Counter()).update(e["source_name"] for e in evidence)
                stats = redundancy.setdefault(system, Counter())
                for a, b in combinations(evidence, 2):
                    left = set(a["passage_text"].casefold().split())
                    right = set(b["passage_text"].casefold().split())
                    stats["pairs"] += 1
                    stats["same_document"] += a["document_id"] == b["document_id"]
                    stats["lexical_jaccard_ge_0_8"] += len(left & right) / len(left | right) >= 0.8
            for rank, item in enumerate(evidence, 1):
                key = (query_id, item["chunk_id"])
                title = normalize_title(item["title"])
                section = item.get("metadata", {}).get("section_title") or ""
                section_matches = any(
                    (title, normalize_title(name)) in sections for name in section.split(" / ")
                )
                label = (
                    "frozen_section_match"
                    if section_matches
                    else ("frozen_document_match" if title in titles else "unjudged")
                )
                candidate = candidates.setdefault(
                    key,
                    {
                        "query_id": query_id,
                        "query": query["question"],
                        "chunk_id": item["chunk_id"],
                        "document_id": item["document_id"],
                        "source": item["source_name"],
                        "title": item["title"],
                        "section": section,
                        "passage_text": item["passage_text"],
                        "retriever_ranks": {},
                        "existing_judgment": label,
                        "expanded_relevance_label": "",
                        "reviewer_notes": "",
                    },
                )
                candidate["retriever_ranks"][f"{version}/{system}"] = rank
    if not candidates:
        raise ValueError("No review candidates")
    with output.open("x", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(next(iter(candidates.values()))))
        writer.writeheader()
        for _, candidate in sorted(candidates.items()):
            candidate["retriever_ranks"] = json.dumps(candidate["retriever_ranks"], sort_keys=True)
            writer.writerow(candidate)
    with diagnostics.open("x", encoding="utf-8") as handle:
        json.dump(
            {
                "candidates": len(candidates),
                "source_counts": frequencies,
                "source_percent": {
                    name: {
                        source: 100 * count / sum(counts.values())
                        for source, count in counts.items()
                    }
                    for name, counts in frequencies.items()
                },
                "redundancy": redundancy,
                "competition": {key: competition[key] for key in ("q001", "q011", "q013")},
            },
            handle,
            indent=2,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", required=True, type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument(
        "--judgments", type=Path, default=Path("data/eval/dev_retrieval_judgments_v2.jsonl")
    )
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--diagnostics", required=True, type=Path)
    args = parser.parse_args()
    export_candidates(args.benchmark, args.judgments, args.output, args.diagnostics, args.baseline)


if __name__ == "__main__":
    main()
