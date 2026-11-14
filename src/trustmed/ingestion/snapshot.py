"""Build immutable authoritative corpus snapshots from bounded source manifests."""

import json
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from trustmed.ingestion.corpus import NAMES, fetch, ingest_corpus
from trustmed.ingestion.medlineplus import USER_AGENT, content_hash
from trustmed.jsonl import read_jsonl, write_jsonl
from trustmed.preprocessing.chunking import CHUNKING_VERSION, chunk_document
from trustmed.retrieval.batch_embeddings import file_hash
from trustmed.schemas import Chunk, Document

INGESTION_VERSION = "authoritative-v2"
HOSTS = dict(zip(NAMES.values(), ("medlineplus.gov", "www.cdc.gov", "dailymed.nlm.nih.gov")))


def discover(config, limit):
    if limit < 1:
        raise ValueError("Document limit must be positive")
    entries = {}
    for entry in config.entries:
        if entry.enabled:
            if entry.source == "medlineplus" and not (
                urlsplit(entry.url).path.startswith("/lab-tests/")
                or urlsplit(entry.url).path.count("/") == 1
                and urlsplit(entry.url).path.endswith(".html")
            ):
                raise ValueError("MedlinePlus additions must be health topics or medical tests")
            entries.setdefault((entry.source, entry.identifier), entry)
    return list(dict(sorted(entries.items())).values())[:limit]


class PoliteFetch:
    def __init__(self):
        self.rules = {}

    def __call__(self, session, entry, timeout):
        url = entry.fetch_url
        origin = urlsplit(url).netloc
        if origin not in self.rules:
            robots = RobotFileParser()
            response = session.get(
                f"https://{origin}/robots.txt", timeout=timeout, allow_redirects=False
            )
            if response.status_code not in (200, 404, 410):
                raise ValueError(f"Cannot verify robots rules: HTTP {response.status_code}")
            robots.parse(response.text.splitlines() if response.status_code == 200 else [])
            self.rules[origin] = robots
        robots = self.rules[origin]
        if not robots.can_fetch(USER_AGENT, url):
            raise ValueError("Source robots rules disallow this request")
        request_rate = robots.request_rate(USER_AGENT)
        rate_delay = request_rate.seconds / request_rate.requests if request_rate else 0
        time.sleep(max(1, rate_delay, robots.crawl_delay(USER_AGENT) or 0))
        try:
            return fetch(session, entry, timeout)
        except ValueError as exc:
            if str(exc) not in {"HTTP 500", "HTTP 502", "HTTP 503", "HTTP 504"}:
                raise
        time.sleep(5)
        return fetch(session, entry, timeout)


def validate_records(documents, chunks):
    by_id = {doc.document_id: doc for doc in documents}
    if not documents or len(by_id) != len(documents):
        raise ValueError("Corpus must contain unique documents")
    if len({chunk.chunk_id for chunk in chunks}) != len(chunks):
        raise ValueError("Duplicate chunk IDs")
    hashes, urls = set(), set()
    for doc in documents:
        url = urlsplit(str(doc.url))
        digest = content_hash(doc.raw_text)
        key = (url.netloc, url.path.rstrip("/"), url.query)
        if (
            doc.source_type != "authoritative_medical"
            or not doc.retrieved_at
            or not doc.title.strip()
            or url.scheme != "https"
            or HOSTS.get(doc.source_name) != url.netloc
            or doc.content_hash != digest
            or digest in hashes
            or key in urls
        ):
            raise ValueError(f"Invalid or duplicate authoritative document: {doc.document_id}")
        hashes.add(digest)
        urls.add(key)
    if {chunk.document_id for chunk in chunks} != by_id.keys():
        raise ValueError("Document and chunk coverage differ")
    positions = set()
    for chunk in chunks:
        doc = by_id[chunk.document_id]
        if (chunk.source_name, chunk.source_type, chunk.url) != (
            doc.source_name,
            doc.source_type,
            doc.url,
        ):
            raise ValueError("Chunk and document provenance differ")
        position = (chunk.document_id, chunk.chunk_index)
        if (
            position in positions
            or chunk.metadata.get("content_hash") != content_hash(chunk.text)
            or chunk.metadata.get("parent_document_content_hash") != doc.content_hash
        ):
            raise ValueError("Invalid or duplicate chunk content or position")
        positions.add(position)


def build_snapshot(config, chunking, limit, output, previous=(), *, fetcher=None):
    entries = discover(config, limit)
    output = Path(output)
    if output.exists() or not entries:
        raise ValueError("Choose a fresh output directory and a nonempty candidate list")
    prior = {str(doc.url).rstrip("/"): doc for doc in previous}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".corpus-", dir=output.parent) as temp:
        stage = Path(temp) / "snapshot"
        stage.mkdir()
        candidates = [entry.model_dump(mode="json") for entry in entries]
        (stage / "candidates.json").write_text(json.dumps(candidates, indent=2), encoding="utf-8")
        bounded = config.model_copy(update={"entries": entries})
        incoming, rows = ingest_corpus(bounded, fetcher=fetcher or PoliteFetch())
        current = prior.copy()
        changes = {}
        for row in rows:
            if row["status"] == "failed":
                key = row["identifier"]
                if row["source_name"] == "DailyMed":
                    key = f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={key}"
                if row["error"] == "HTTP 410":
                    current.pop(key, None)
                    changes[key] = "REMOVED"
                else:
                    changes[key] = "UNAVAILABLE"
        for doc in incoming:
            key = str(doc.url).rstrip("/")
            old = prior.get(key)
            doc.metadata.update(ingestion_version=INGESTION_VERSION)
            if old is None:
                changes[key] = "NEW"
            elif old.content_hash == doc.content_hash:
                changes[key] = "UNCHANGED"
                continue
            else:
                changes[key] = "MODIFIED"
                doc.document_id = f"{doc.document_id}-{doc.content_hash}"
            current[key] = doc
        docs, seen = [], set()
        for key in sorted(current, key=lambda url: (url not in prior, url)):
            doc = current[key]
            if doc.content_hash in seen:
                changes[key] = "DUPLICATE"
                continue
            seen.add(doc.content_hash)
            docs.append(doc)
        docs.sort(key=lambda doc: doc.document_id)
        chunks = [chunk for doc in docs for chunk in chunk_document(doc, chunking)]
        validate_records(docs, chunks)
        write_jsonl(docs, stage / "documents.jsonl")
        write_jsonl(chunks, stage / "chunks.jsonl")
        (stage / "fetch.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
        files = {path.name: file_hash(path) for path in stage.iterdir()}
        manifest = {
            "corpus_version": output.name,
            "ingestion_version": INGESTION_VERSION,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source_counts": dict(Counter(doc.source_name for doc in docs)),
            "documents": len(docs),
            "chunks": len(chunks),
            "words": sum(len(doc.raw_text.split()) for doc in docs),
            "document_hashes": {doc.document_id: doc.content_hash for doc in docs},
            "chunking_version": CHUNKING_VERSION,
            "chunking": chunking.model_dump(),
            "corpus_fingerprint": files["chunks.jsonl"],
            "changes": changes,
            "files": files,
        }
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        stage.rename(output)
    return manifest


def validate_snapshot(root):
    root = Path(root)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    for name in ("documents.jsonl", "chunks.jsonl", "candidates.json", "fetch.json"):
        if file_hash(root / name) != manifest["files"][name]:
            raise ValueError(f"Corpus file hash mismatch: {name}")
    documents = list(read_jsonl(root / "documents.jsonl", Document))
    chunks = list(read_jsonl(root / "chunks.jsonl", Chunk))
    validate_records(documents, chunks)
    if (
        manifest["documents"] != len(documents)
        or manifest["chunks"] != len(chunks)
        or manifest["source_counts"] != dict(Counter(doc.source_name for doc in documents))
        or manifest["corpus_fingerprint"] != manifest["files"]["chunks.jsonl"]
        or manifest["document_hashes"] != {doc.document_id: doc.content_hash for doc in documents}
    ):
        raise ValueError("Corpus manifest disagrees with snapshot")
    return manifest
