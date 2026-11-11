"""Extract mentions and optionally normalize and persist canonical graph records."""

import argparse
import json
import os
from pathlib import Path

from trustmed.jsonl import read_jsonl
from trustmed.knowledge_graph.build import build_records
from trustmed.schemas import Chunk
from trustmed.terminology.curated import CuratedTerminology
from trustmed.terminology.extraction import extract
from trustmed.terminology.normalization import Terminology


def persist(session, records):
    from trustmed.db.knowledge import claims, entities, mentions, normalizations
    from trustmed.db.repositories import import_snapshot

    return import_snapshot(
        session,
        {
            mentions: [
                {k: v for k, v in row.items() if k != "document_id"} for row in records["mentions"]
            ],
            entities: records["entities"],
            normalizations: records["normalizations"],
            claims: records["claims"],
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("file", "postgres"), default="file")
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/expanded_chunks.jsonl"))
    parser.add_argument("--corpus-release", default="expanded-841469")
    parser.add_argument(
        "--output", type=Path, default=Path("data/entities/entity_mentions_v1.jsonl")
    )
    parser.add_argument("--config", type=Path, default=Path("configs/entities.yaml"))
    parser.add_argument("--bc5cdr", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--normalize", action="store_true")
    mode.add_argument("--curated", type=Path, help="Use a reviewed offline terminology map")
    parser.add_argument("--umls-release", help="Opt into UMLS with a fixed release and local key")
    parser.add_argument("--cache", type=Path, default=Path("data/entities/cache"))
    parser.add_argument("--rps", type=float, default=2)
    parser.add_argument("--term", action="append", help="Restrict normalization to these terms")
    args = parser.parse_args()
    sidecars = {
        name: args.output.with_name(f"{args.output.stem}.{name}.jsonl")
        for name in ("entities", "normalizations", "claims")
    }
    outputs = [args.output, *(sidecars.values() if args.normalize or args.curated else [])]
    if any(path.exists() for path in outputs):
        parser.error("Output exists. Choose a fresh output path.")
    if args.umls_release and (not args.normalize or not args.term):
        parser.error("Use --normalize and one or more --term arguments for UMLS validation.")
    try:
        nlp = None
        if args.bc5cdr:
            import spacy

            nlp = spacy.load("en_ner_bc5cdr_md")
        terminology = None
        if args.curated:
            terminology = CuratedTerminology(args.curated)
        elif args.normalize:
            key = os.getenv("TRUSTMED_UMLS_API_KEY") if args.umls_release else None
            if args.umls_release and not key:
                raise ValueError("Set TRUSTMED_UMLS_API_KEY locally before enabling UMLS.")
            terminology = Terminology(
                args.cache, key=key, umls_release=args.umls_release, rps=args.rps
            )
        if args.source == "postgres":
            from trustmed.db.loading import load_verified_chunks
            from trustmed.db.repositories import CorpusRepository
            from trustmed.db.session import session_factory

            with session_factory().begin() as session:
                chunks, _ = load_verified_chunks(CorpusRepository(session), args.corpus_release)
                records = analyze(chunks, args, nlp, terminology)
                persist(session, records)
        else:
            chunks = list(read_jsonl(args.chunks, Chunk))
            records = analyze(chunks, args, nlp, terminology)
        for name, path in {
            "mentions": args.output,
            **(sidecars if args.normalize or args.curated else {}),
        }.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                for row in records[name]:
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


def analyze(chunks, args, nlp, terminology):
    mentions = list(extract(chunks, args.config, nlp))
    if args.term:
        terms = {" ".join(term.casefold().split()) for term in args.term}
        selected = [m for m in mentions if " ".join(m.text.casefold().split()) in terms]
        records = build_records(chunks, selected, terminology)
        records["mentions"] = [m.model_dump(mode="json") for m in mentions]
        return records
    return build_records(chunks, mentions, terminology)


if __name__ == "__main__":
    main()
