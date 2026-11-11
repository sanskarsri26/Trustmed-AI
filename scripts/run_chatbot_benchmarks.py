"""Consolidate 30 chatbot acceptance metrics and existing retrieval results in one Markdown file.

This scores captured chatbot observations; it does not invent a chatbot or call a model.
An absent --input writes explicit NOT_MEASURED results for the current retrieval-only project.
"""

import argparse
import ast
import json
import subprocess
from dataclasses import asdict
from importlib.util import find_spec
from pathlib import Path

import yaml

from trustmed.evaluation.chatbot_benchmarks import (
    LOAD_LEVELS,
    METRICS,
    BenchmarkRun,
    evaluate_chatbot,
)
from trustmed.evaluation.provenance import file_sha256, runtime_versions


def capability_audit(root):
    result = {}
    for name in ("agents", "orchestration", "verification", "trustscore"):
        paths = sorted((root / "src/trustmed" / name).glob("*.py"))
        statements = []
        for path in paths:
            for node in ast.parse(path.read_text()).body:
                if not (
                    isinstance(node, ast.Expr)
                    and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                ):
                    statements.append(type(node).__name__)
        result[name] = {
            "python_files": [str(p.relative_to(root)) for p in paths],
            "non_docstring_statements": statements,
            "placeholder_only": bool(paths) and not statements,
        }
    return result


def local_service_audit(root):
    compose = root / "docker-compose.yml"
    config = yaml.safe_load(compose.read_text()) if compose.exists() else {}
    packages = ("fastapi", "flask", "uvicorn", "langgraph", "ollama")
    return {
        "compose_services": sorted(config.get("services", {})),
        "compose_sha256": file_sha256(compose) if compose.exists() else None,
        "installed_service_packages": {name: find_spec(name) is not None for name in packages},
        "scope": "Local package/compose inventory only; no service endpoint or model was invented.",
        "database_is_chatbot": False,
    }
