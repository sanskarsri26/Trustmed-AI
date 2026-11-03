"""Generate canonical benchmark records from the original development judgments."""

import argparse

from trustmed.evaluation.benchmark_agent import read_records, write_records
from trustmed.evaluation.dev_bridge import convert_dev_questions
from trustmed.jsonl import read_jsonl
from trustmed.schemas import Document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", default="data/eval/dev_retrieval_questions.jsonl")
    parser.add_argument("--corpus", default="data/cleaned/medlineplus_documents.jsonl")
    parser.add_argument("--output", default="data/eval/generated/dev_benchmark.jsonl")
    args = parser.parse_args()
    from pathlib import Path

    if Path(args.output).resolve() in {Path(args.questions).resolve(), Path(args.corpus).resolve()}:
        parser.error("Output must not overwrite input")
    write_records(
        convert_dev_questions(
            read_records(args.questions), list(read_jsonl(args.corpus, Document))
        ),
        args.output,
    )


if __name__ == "__main__":
    main()
