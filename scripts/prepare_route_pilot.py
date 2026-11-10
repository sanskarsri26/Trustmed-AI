"""Freeze or replay a 120-question MedQuAD-derived Drug/Clinical/Lab retrieval pilot."""

import argparse
import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile

import requests

from trustmed.evaluation.benchmark_agent import read_records, validate_questions, write_records
from trustmed.ingestion.medlineplus import USER_AGENT, parse_html
from trustmed.jsonl import write_jsonl
from trustmed.preprocessing.chunking import chunk_document
from trustmed.preprocessing.text_cleanup import clean_document
from trustmed.retrieval.config import load_retrieval_config

REVISION = "577bd37b96c02d1833b2c9eed2de9f96964e96cb"
ARCHIVE_URL = f"https://github.com/abachaa/MedQuAD/archive/{REVISION}.zip"
ARCHIVE_SHA256 = "161d948f8ce8f82accca1f5769a512dff2a01af2b3004d48f2b3da2758a38a09"
LAB_FOCUS = re.compile(
    r"\b(?:test|tests|scan|screen|x-ray|mri|ct|biopsy|urinalysis|a1c|glucose|"
    r"cholesterol|creatinine|electrocardiogram|blood count)\b",
    re.I,
)
DEV_COUNTS = {"clinical": 14, "drug": 13, "lab": 13}
ROUTES = ("clinical", "drug", "lab")


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def canonical_url(value):
    parsed = urlparse(value)
    marker = "/medlineplus/"
    if marker not in parsed.path.lower():
        raise ValueError("MedQuAD URL is not a MedlinePlus page")
    suffix = parsed.path[parsed.path.lower().index(marker) + len(marker) :]
    return "https://medlineplus.gov/" + suffix


def candidates(archive):
    output = {route: [] for route in ROUTES}
    for name in archive.namelist():
        if not name.endswith(".xml"):
            continue
        if "11_MPlusDrugs_QA/" in name:
            route = "drug"
        elif "4_MPlus_Health_Topics_QA/" in name:
            route = "clinical"
        elif "10_MPlus_ADAM_QA/" in name:
            route = "lab"
        else:
            continue
        root = ET.fromstring(archive.read(name))
        focus = " ".join((root.findtext("Focus") or "").split())
        category = root.findtext("FocusAnnotations/Category") or ""
        if route == "clinical" and category != "Disease":
            continue
        if route == "lab" and not LAB_FOCUS.search(focus):
            continue
        try:
            source_url = canonical_url(root.attrib["url"])
        except (KeyError, ValueError):
            continue
        if route == "lab" and "/ency/article/" not in source_url:
            continue
        options = []
        for pair in root.findall("QAPairs/QAPair"):
            node = pair.find("Question")
            if node is None or not node.attrib.get("qid"):
                continue
            question = " ".join("".join(node.itertext()).split())
            if len(question.split()) < 4:
                continue
            options.append((node.attrib["qid"], node.attrib.get("qtype", ""), question))
        if not options:
            continue
        # Choose one original question per source page without looking at retrieval results.
        qid, qtype, question = min(options, key=lambda item: digest("573:" + item[0]))
        output[route].append(
            {
                "id": "route-pilot:" + name.split("/")[1].split("_")[0] + ":" + qid,
                "question": question,
                "route": route,
                "source_url": source_url,
                "medquad_qid": qid,
                "medquad_qtype": qtype,
                "focus": focus,
            }
        )
    for route in ROUTES:
        output[route].sort(key=lambda row: digest("573:" + row["source_url"]))
    return output


def fetch_document(session, url, timeout):
    response = session.get(url, timeout=timeout, allow_redirects=True)
    response.raise_for_status()
    final = urlparse(response.url)
    if final.scheme != "https" or final.hostname != "medlineplus.gov":
        raise ValueError("source redirect left medlineplus.gov")
    document = parse_html(response.text, response.url)
    if document is None or len(document.raw_text.split()) < 35:
        raise ValueError("empty or too-short source page")
    document.metadata["original_url"] = url
    return document


def prepare(args):
    if args.output.exists():
        raise ValueError("output directory already exists")
    config = load_retrieval_config(args.config)
    frozen = args.questions.exists()
    if frozen:
        questions = read_records(args.questions)
        validate_questions(questions)
        by_route = {route: [q for q in questions if q.get("route") == route] for route in ROUTES}
        if len(questions) != 120 or any(len(by_route[route]) != 40 for route in ROUTES):
            raise ValueError("frozen pilot must contain 40 questions per route")
    else:
        if not args.archive.exists():
            if not args.download:
                raise ValueError("MedQuAD archive missing; use --download")
            args.archive.parent.mkdir(parents=True, exist_ok=True)
            response = requests.get(ARCHIVE_URL, timeout=120)
            response.raise_for_status()
            args.archive.write_bytes(response.content)
        if hashlib.sha256(args.archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
            raise ValueError("MedQuAD archive SHA-256 differs from pinned revision")
        with ZipFile(args.archive) as archive:
            by_route = candidates(archive)

    raw_documents = []
    selected = {route: [] for route in ROUTES}
    seen_urls = set()
    failures = []
    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        for route in ROUTES:
            pool = by_route[route]
            for candidate in pool:
                if len(selected[route]) == 40:
                    break
                url = candidate["source_url"]
                if url in seen_urls:
                    continue
                if raw_documents:
                    time.sleep(args.delay)
                try:
                    document = fetch_document(session, url, args.timeout)
                except (requests.RequestException, ValueError) as exc:
                    failures.append({"route": route, "url": url, "reason": type(exc).__name__})
                    continue
                seen_urls.add(url)
                if frozen and candidate["relevant_document_ids"] != [document.document_id]:
                    raise ValueError(
                        "frozen source URL now resolves to a different document: " + url
                    )
                raw_documents.append(document)
                selected[route].append(candidate)
            if len(selected[route]) != 40:
                raise ValueError(
                    f"only {len(selected[route])}/40 {route} source pages were fetched"
                )

    if not frozen:
        questions = []
        for route in ROUTES:
            for index, candidate in enumerate(selected[route]):
                document = raw_documents[ROUTES.index(route) * 40 + index]
                questions.append(
                    {
                        **candidate,
                        "dataset": "curated",
                        "split": "dev" if index < DEV_COUNTS[route] else "test",
                        "source": "MedQuAD " + REVISION + "; MedlinePlus live page",
                        "relevant_document_ids": [document.document_id],
                        "judgment_status": "source_link_proxy_unreviewed",
                    }
                )
        validate_questions(questions)
    cleaned = [clean_document(document, config.cleanup) for document in raw_documents]
    chunks = [chunk for document in cleaned for chunk in chunk_document(document, config.chunking)]
    args.output.mkdir(parents=True)
    write_jsonl(raw_documents, args.output / "raw_documents.jsonl")
    write_jsonl(cleaned, args.output / "documents.jsonl")
    write_jsonl(chunks, args.output / "chunks.jsonl")
    write_records(questions, args.output / "questions.jsonl")
    write_records(failures, args.output / "fetch_failures.jsonl")
    manifest = {
        "protocol": "route-pilot-v1-source-link-proxy",
        "medquad_revision": REVISION,
        "medquad_archive_sha256": ARCHIVE_SHA256,
        "source_pages": len(cleaned),
        "chunks": len(chunks),
        "questions": len(questions),
        "splits": {split: sum(q["split"] == split for q in questions) for split in ("dev", "test")},
        "routes": {route: sum(q["route"] == route for q in questions) for route in ROUTES},
        "frozen_questions_sha256": None,
        "config_sha256": hashlib.sha256(args.config.read_bytes()).hexdigest(),
        "fetch_failures": failures,
    }
    if not frozen:
        args.questions.parent.mkdir(parents=True, exist_ok=True)
        write_records(questions, args.questions)
        print("Froze questions at", args.questions)
    manifest["frozen_questions_sha256"] = hashlib.sha256(args.questions.read_bytes()).hexdigest()
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        json.dumps(
            {key: value for key, value in manifest.items() if key != "fetch_failures"}, indent=2
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("data/benchmarks/medquad-pinned.zip"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--questions", type=Path, default=Path("data/eval/route_pilot_v1.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=20)
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()
    if args.delay < 0 or args.timeout <= 0:
        parser.error("delay must be nonnegative and timeout positive")
    try:
        prepare(args)
    except (OSError, ValueError, KeyError, ET.ParseError, requests.RequestException) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
