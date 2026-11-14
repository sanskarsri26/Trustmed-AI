"""Fit TrustScore calibration from reviewed development claims."""

import argparse
import csv
import json
from pathlib import Path

from trustmed.jsonl import read_jsonl
from trustmed.trustscore.scoring import Calibration, CalibrationRecord, calibration_diagnostics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path, help="Fit and save a new artifact")
    action.add_argument(
        "--evaluate", type=Path, help="Evaluate an existing artifact without fitting"
    )
    args = parser.parse_args()
    if args.output and args.input.resolve() == args.output.resolve():
        parser.error("Use different input and output paths")
    from trustmed.trustscore.scoring import EvaluationCalibrationRecord

    record_type = EvaluationCalibrationRecord if args.evaluate else CalibrationRecord
    try:
        if args.input.suffix.lower() == ".csv":
            with args.input.open(encoding="utf-8-sig", newline="") as handle:
                rows = [
                    record_type.model_validate(
                        {key: row[key] for key in record_type.model_fields if key in row}
                        | {
                            "support_label": {"0": 0, "1": 1}.get(
                                row.get("support_label", "").strip()
                            )
                        }
                    )
                    for row in csv.DictReader(handle)
                ]
        else:
            rows = list(read_jsonl(args.input, record_type))
        splits = {row.split for row in rows}
        if len(splits) != 1 or len({(row.query_id, row.claim_id) for row in rows}) != len(rows):
            raise ValueError
        fit = Calibration.load(args.evaluate) if args.evaluate else Calibration.fit(rows)
        diagnostics = calibration_diagnostics(fit, rows)
        if args.output:
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(fit.model_dump_json(indent=2) + "\n")
    except (OSError, ValueError):
        parser.error("Use a valid artifact and unique reviewed claims from one permitted split.")
    print(
        json.dumps(
            {
                "split": rows[0].split,
                "artifact": fit.model_dump(mode="json"),
                **diagnostics,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
