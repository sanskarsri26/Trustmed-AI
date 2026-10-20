"""Bounded, sequential ingestion of explicitly configured MedlinePlus pages."""

import hashlib
import logging
import time
from collections.abc import Iterator
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

from trustmed.config import MedlinePlusConfig
from trustmed.schemas import Document

logger = logging.getLogger(__name__)
USER_AGENT = "TrustMedAI-CoursePrototype/0.1 (educational; small configured URL batches)"


def normalize_whitespace(text: str) -> str:
    return " ".join(text.split())


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize_whitespace(text).encode("utf-8")).hexdigest()


def parse_html(html: str, url: str) -> Document | None:
    soup = BeautifulSoup(html, "html.parser")
    title_node = soup.find("h1") or soup.title
    title = normalize_whitespace(title_node.get_text(" ", strip=True)) if title_node else None
    # MedlinePlus topic summaries are preferred over the surrounding link directory.
    main = soup.select_one("#topic-summary")
    if main is None:
        main = soup.select_one("article, main, #mplus-content, #content")
    if main is None:
        return None
    for node in main.select("nav, header, footer, script, style, aside, form, noscript"):
        node.decompose()
    text = normalize_whitespace(main.get_text(" ", strip=True))
    if not text:
        return None
    digest = content_hash(text)
    return Document(
        document_id="medlineplus-" + hashlib.sha256(url.encode("utf-8")).hexdigest(),
        source_name="MedlinePlus",
        source_type="authoritative_medical",
        title=title,
        url=url,
        raw_text=text,
        retrieved_at=datetime.now(timezone.utc),
        content_hash=digest,
        metadata={"parser": "medlineplus-html-v1"},
    )


def ingest(config: MedlinePlusConfig, limit: int | None = None) -> Iterator[Document]:
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive")
    if not config.enabled:
        return
    urls = config.urls if limit is None else config.urls[:limit]
    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        for index, url in enumerate(urls):
            if index:
                time.sleep(config.delay)
            try:
                # Redirects are deliberately not followed to keep fetches on configured URLs.
                response = session.get(url, timeout=config.timeout, allow_redirects=False)
                response.raise_for_status()
                if 300 <= response.status_code < 400:
                    logger.warning("Skipping redirect: %s", url)
                    continue
                document = parse_html(response.text, url)
                if document is None:
                    logger.warning("Skipping empty or unsupported page: %s", url)
                    continue
                document.metadata["http_status"] = response.status_code
                yield document
            except requests.RequestException as exc:
                logger.warning("Failed to fetch %s: %s", url, exc)
