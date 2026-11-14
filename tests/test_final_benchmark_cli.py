import json
import subprocess
import sys


def test_report_cli_preserves_inputs_and_refuses_overwrite(tmp_path):
    questions, predictions, output = (
        tmp_path / name for name in ("q.jsonl", "p.jsonl", "out.json")
    )
    questions.write_text(json.dumps({"id": "q"}) + "\n")
    predictions.write_text(json.dumps({"system": "s", "question_id": "q"}) + "\n")
    command = [
        sys.executable,
        "-m",
        "scripts.report_final_benchmark",
        "--questions",
        str(questions),
        "--predictions",
        str(predictions),
        "--systems",
        "s",
        "--output",
        str(output),
    ]
    subprocess.run(command, check=True, capture_output=True)
    before = output.read_bytes()
    assert json.loads(before)["systems"]["s"]["coverage"]["successful"] == 1
    assert subprocess.run(command, capture_output=True).returncode != 0
    assert output.read_bytes() == before
