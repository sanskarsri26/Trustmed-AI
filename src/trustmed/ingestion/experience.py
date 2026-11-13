"""Normalize bounded, explicitly supplied public discussion exports."""

import hashlib
import re
from datetime import datetime
from itertools import islice
from typing import Literal
from urllib.parse import urlsplit, urlunsplit

from bs4 import BeautifulSoup
from pydantic import Field

from trustmed.preprocessing.chunking import chunk_document
from trustmed.schemas import Document
from trustmed.schemas.common import Contract, Identifier, SourceType

Source = Literal["Mayo Clinic Connect", "Patient.info", "Synthetic fixture"]
HOSTS = {
    "Mayo Clinic Connect": {"connect.mayoclinic.org"},
    "Patient.info": {"patient.info", "community.patient.info"},
    "Synthetic fixture": {"example.test"},
}
TOPICS = ("type 2 diabetes", "metformin", "a1c", "hba1c", "blood glucose", "diabetes management")
CONTACT = re.compile(
    r"https?://\S+|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|"
    r"(?<!\w)@[\w.-]+|\b(?:\+?1[ .-])?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b|"
    r"\b\d{1,6}\s+(?:[\w.-]+\s+){1,5}(?:street|avenue|road|drive|lane|boulevard)\b",
    re.I,
)


class DiscussionPage(Contract):
    source: Source
    url: Identifier
    html: Identifier
    retrieved_at: datetime


class ExperienceImportConfig(Contract):
    topics: tuple[Identifier, ...] = TOPICS
    max_pages: int = Field(default=10, ge=1, le=50)
    max_posts_per_page: int = Field(default=8, ge=1, le=20)
    rate_delay_seconds: float = Field(default=2, ge=1)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_experiences(pages, config=None):
    config = config or ExperienceImportConfig()
    documents, seen = [], set()
    counts = dict(pages=0, duplicates=0, redactions=0, skipped_pages=0)
    for page in islice(pages, config.max_pages):
        counts["pages"] += 1
        url = urlsplit(page.url)
        if (
            url.scheme != "https"
            or url.netloc not in HOSTS[page.source]
            or not re.match(r"^/(?:discussion|forums/discuss|t)/", url.path)
        ):
            counts["skipped_pages"] += 1
            continue
        permalink = urlunsplit(("https", url.netloc, url.path.rstrip("/"), "", ""))
        soup = BeautifulSoup(page.html, "html.parser")
        title_element = soup.find("h1")
        title = (
            CONTACT.sub("[redacted]", title_element.get_text(" ", strip=True))
            if title_element
            else None
        )
        posts = soup.select("article[data-experience-post]", limit=config.max_posts_per_page)
        if not posts:
            counts["skipped_pages"] += 1
        for post in posts:
            body = post.select_one("[data-post-body]")
            if body is None:
                continue
            date = post.select_one("time[datetime]")
            try:
                published = datetime.fromisoformat(date["datetime"]) if date else None
            except ValueError:
                published = None
            for element in body.select("blockquote, nav, button, footer, script, style, a, time"):
                if element.name == "a" and "/profile" not in element.get("href", "").lower():
                    element.unwrap()
                else:
                    element.decompose()
            text, redactions = CONTACT.subn("[redacted]", body.get_text(" ", strip=True))
            counts["redactions"] += redactions
            if not text or text.casefold() in {"[deleted]", "[removed]"}:
                continue
            topics = [
                topic
                for topic in config.topics
                if re.search(r"\b" + re.escape(topic) + r"\b", f"{title or ''} {text}", re.I)
            ]
            if not topics:
                continue
            normalized = digest(" ".join(text.casefold().split()))
            if normalized in seen:
                counts["duplicates"] += 1
                continue
            seen.add(normalized)
            documents.append(
                Document(
                    document_id="experience-" + digest(f"{page.source}:{permalink}:{normalized}"),
                    source_name=page.source,
                    source_type=SourceType.PATIENT_EXPERIENCE,
                    title=title,
                    url=permalink,
                    raw_text=text,
                    retrieved_at=page.retrieved_at,
                    published_at=published,
                    content_hash=digest(text),
                    metadata={
                        "source_family": page.source,
                        "topics": topics,
                        "ingestion_version": "experience-export-v1",
                        "normalized_hash": normalized,
                        "evidence_kind": "anecdotal",
                    },
                )
            )
    chunks = [chunk for document in documents for chunk in chunk_document(document)]
    return documents, chunks, counts
