"""Bounded ingestion driven by an explicit list of authoritative records."""

import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit, urlunsplit
from uuid import UUID
from xml.etree import ElementTree as ET

import requests
import yaml
from bs4 import BeautifulSoup
from pydantic import BaseModel, ConfigDict, Field, model_validator

from trustmed.ingestion.medlineplus import USER_AGENT, content_hash, parse_html
from trustmed.schemas import Document

NAMES = {"medlineplus": "MedlinePlus", "cdc": "CDC", "dailymed": "DailyMed"}
HOSTS = {"medlineplus": "medlineplus.gov", "cdc": "www.cdc.gov"}
SPL = {"s": "urn:hl7-org:v3"}


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: Literal["medlineplus", "cdc", "dailymed"]
    method: Literal["html", "spl_xml"]
    source_type: Literal["authoritative_medical"] = "authoritative_medical"
    enabled: bool = True
    url: str | None = None
    set_id: UUID | None = None
    domain: Literal["clinical", "drug", "lab"]
    topics: list[str] = Field(min_length=1)
    category: str | None = None

    @model_validator(mode="after")
    def check_source(self):
        if self.source == "dailymed":
            if self.method != "spl_xml" or not self.set_id or self.url:
                raise ValueError("DailyMed requires spl_xml and a SET ID")
        else:
            url = urlsplit(self.url or "")
            if (
                self.method != "html"
                or self.set_id
                or url.scheme != "https"
                or url.netloc.lower() != HOSTS[self.source]
                or url.query
                or url.fragment
                or not url.path
                or url.path == "/"
            ):
                raise ValueError("HTML records require a specific HTTPS page on the source host")
        return self

    @property
    def identifier(self):
        if self.set_id:
            return str(self.set_id)
        url = urlsplit(self.url)
        return urlunsplit(("https", url.netloc.lower(), url.path.rstrip("/"), "", ""))

    @property
    def fetch_url(self):
        if self.set_id:
            return f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{self.set_id}.xml"
        return self.url


class CorpusConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    entries: list[Entry] = Field(min_length=1, max_length=100)
    timeout: float = Field(default=20, gt=0, le=120)
    delay: float = Field(default=1, ge=0, le=60)


def load_manifest(path):
    return CorpusConfig.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))


def parse_record(entry, payload):
    if entry.source == "medlineplus":
        doc = parse_html(payload, entry.url)
        if doc is None:
            raise ValueError("No article content")
        return doc
    meta = {}
    if entry.source == "cdc":
        soup = BeautifulSoup(payload, "html.parser")
        main = soup.select_one("main, article")
        title = soup.find("h1")
        if main is None or title is None:
            raise ValueError("Missing CDC article or heading")
        for node in main.select("nav, aside, footer, script, style, form, .on-this-page"):
            node.decompose()
        text = main.get_text(" ", strip=True)
        title = title.get_text(" ", strip=True)
        url = entry.url
    else:
        root = ET.fromstring(payload)
        set_id = root.find("s:setId", SPL)
        if set_id is None or UUID(set_id.attrib.get("root", "")) != entry.set_id:
            raise ValueError("SPL SET ID mismatch")
        title = " ".join(root.findtext("s:title", default="", namespaces=SPL).split())
        parts = []
        for section in root.findall(".//s:structuredBody//s:section", SPL):
            heading = section.findtext("s:title", default="", namespaces=SPL)
            body = section.find("s:text", SPL)
            if body is not None:
                parts.extend((heading, " ".join(body.itertext())))
        text = " ".join(parts)
        url = f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={entry.set_id}"
        meta = {
            "spl_version": root.find("s:versionNumber", SPL).get("value")
            if root.find("s:versionNumber", SPL) is not None
            else None,
            "spl_effective_time": root.find("s:effectiveTime", SPL).get("value")
            if root.find("s:effectiveTime", SPL) is not None
            else None,
        }
    if not text.strip() or not title.strip():
        raise ValueError("Missing source content")
    digest = hashlib.sha256(entry.identifier.encode()).hexdigest()
    return Document(
        document_id=f"{entry.source}-{digest}",
        title=title,
        source_name=NAMES[entry.source],
        source_type=entry.source_type,
        raw_text=text,
        url=url,
        retrieved_at=datetime.now(timezone.utc),
        content_hash=content_hash(text),
        metadata=meta,
    )


def fetch(session, entry, timeout):
    # No discovery, redirects, or unbounded response bodies.
    with session.get(
        entry.fetch_url, timeout=timeout, allow_redirects=False, stream=True
    ) as response:
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}")
        payload = bytearray()
        for block in response.iter_content(65536):
            payload.extend(block)
            if len(payload) > 8 * 1024 * 1024:
                raise ValueError("Response exceeds 8 MiB")
        return bytes(payload)


def ingest_corpus(config, *, fetcher=fetch):
    documents, rows = [], []
    by_id, by_text = {}, {}
    attempted = False
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        for entry in config.entries:
            row = {
                "source_name": NAMES[entry.source],
                "source_type": entry.source_type,
                "identifier": entry.identifier,
                "url": entry.fetch_url,
                "enabled": entry.enabled,
                "domain": entry.domain,
                "topics": entry.topics,
                "category": entry.category,
                "method": entry.method,
                "included": False,
            }
            rows.append(row)
            if not entry.enabled:
                row["status"] = "disabled"
                continue
            identity = (entry.source, entry.identifier)
            try:
                if identity in by_id:
                    doc = by_id[identity]
                else:
                    if attempted and config.delay:
                        time.sleep(config.delay)
                    attempted = True
                    doc = parse_record(entry, fetcher(session, entry, config.timeout))
                norm_hash = content_hash(doc.raw_text)
                row.update(
                    document_id=doc.document_id,
                    title=doc.title,
                    url=doc.url,
                    content_hash=doc.content_hash,
                    normalized_hash=norm_hash,
                    retrieved_at=doc.retrieved_at.isoformat(),
                    word_count=len(doc.raw_text.split()),
                )
                prior = by_text.get(norm_hash)
                if prior:
                    row.update(status="duplicate", duplicate_of=prior.document_id)
                else:
                    row.update(status="included", included=True)
                    doc.metadata.update(
                        source_identifier=entry.identifier,
                        fetch_url=entry.fetch_url,
                        method=entry.method,
                        domain=entry.domain,
                        topics=entry.topics,
                        category=entry.category,
                    )
                    documents.append(doc)
                    by_text[norm_hash] = doc
                by_id[identity] = doc
            except (requests.RequestException, ET.ParseError, ValueError) as exc:
                row.update(status="failed", error=str(exc))
    return documents, rows
