"""Offline exact alias matching for the reviewed diabetes demo concepts."""

from pathlib import Path

import yaml

from trustmed.schemas.entity import EntityType
from trustmed.terminology.extraction import stable_id


class CuratedTerminology:
    def __init__(self, path: Path, fallback=None):
        payload = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
        self.release = payload["version"]
        self.medication_products = payload.get("medication_products", {})
        self.excluded = set(payload.get("external_lookup_exclusions", ()))
        if fallback is None:
            payload.pop("external_lookup_exclusions", None)
        self.version = stable_id("curated-v1", payload)
        self.fallback = fallback
        self.concepts = {}
        for row in payload["concepts"]:
            kind = EntityType(row["type"])
            candidate = {k: v for k, v in row.items() if k not in {"type", "aliases", "system"}}
            for alias in row["aliases"]:
                key = (kind, " ".join(alias.casefold().split()))
                if key in self.concepts:
                    raise ValueError(f"Duplicate curated alias: {alias}")
                self.concepts[key] = (row["system"], candidate)

    def normalize(self, mention):
        alias = " ".join(mention.text.casefold().split())
        system, candidate = self.concepts.get((mention.mapped_entity_type, alias), (None, None))
        if not candidate and self.fallback and alias not in self.excluded:
            try:
                return self.fallback.normalize(mention)
            except RuntimeError as exc:
                # The terminology client raises sanitized service errors.
                return {
                    "system": None,
                    "release": self.release,
                    "normalizer": self.version,
                    "status": "UNRESOLVED",
                    "method": "external_lookup_failed",
                    "candidates": [],
                    "api_version": None,
                    "failure": str(exc),
                }
        return {
            "system": system,
            "release": self.release,
            "normalizer": self.version,
            "status": "MATCHED" if candidate else "UNRESOLVED",
            "method": "curated_exact_alias",
            "candidates": [candidate] if candidate else [],
            "api_version": None,
        }
