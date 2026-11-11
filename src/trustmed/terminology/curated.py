"""Offline exact alias matching for the reviewed diabetes demo concepts."""

from pathlib import Path

import yaml

from trustmed.schemas.entity import EntityType
from trustmed.terminology.extraction import stable_id


class CuratedTerminology:
    def __init__(self, path: Path):
        payload = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
        self.release = payload["version"]
        self.version = stable_id("curated-v1", payload)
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
        return {
            "system": system,
            "release": self.release,
            "normalizer": self.version,
            "status": "MATCHED" if candidate else "UNRESOLVED",
            "method": "curated_exact_alias",
            "candidates": [candidate] if candidate else [],
            "api_version": None,
        }
