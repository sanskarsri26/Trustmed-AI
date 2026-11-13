"""Generate unpublished Sol drafts from JSONL grounding requests."""

import argparse
from pathlib import Path
from time import perf_counter

from trustmed.jsonl import read_jsonl
from trustmed.orchestration.grounding import GenerationError, QwenSolGenerator
from trustmed.schemas.common import Contract
from trustmed.schemas.grounding import GroundedDraft, GroundingRequest


class BatchRecord(Contract):
    query_id: str
    pipeline_version: str
    model_metadata: dict
    latency_seconds: float
    draft: GroundedDraft | None = None
    error: str | None = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--endpoint", default="http://127.0.0.1:8765")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Use different input and output files")
    generator = QwenSolGenerator(args.endpoint)
    failed = False
    with args.output.open("x", encoding="utf-8") as output:
        for request in read_jsonl(args.input, GroundingRequest):
            start = perf_counter()
            draft = error = None
            try:
                draft = generator.generate(request)
            except GenerationError as exc:
                failed, error = True, str(exc)
            record = BatchRecord(
                query_id=request.request_id,
                pipeline_version=request.pipeline_version,
                model_metadata=generator.metadata,
                latency_seconds=perf_counter() - start,
                draft=draft,
                error=error,
            )
            output.write(record.model_dump_json() + "\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
