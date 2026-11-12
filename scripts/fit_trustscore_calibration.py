"""Fit TrustScore calibration from reviewed development claims."""

import argparse
from pathlib import Path

from trustmed.jsonl import read_jsonl
from trustmed.trustscore.scoring import Calibration, CalibrationRecord


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Use different input and output paths")
    Calibration.fit(read_jsonl(args.input, CalibrationRecord)).save(args.output)


if __name__ == "__main__":
    main()
