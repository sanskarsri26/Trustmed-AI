"""Conservative RxNorm and UMLS lookup with a release-scoped disk cache."""

import json
import re
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests

from trustmed.schemas.entity import EntityType
from trustmed.terminology.extraction import stable_id


class Terminology:
    def __init__(self, cache, *, key=None, umls_release=None, rps=2):
        if not 0 < rps <= 2:
            raise ValueError("Request rate must be greater than zero and at most two per second")
        if key and not re.fullmatch(r"\d{4}[A-Z]{2}", umls_release or ""):
            raise ValueError("Specify a fixed UMLS release, such as 2025AB")
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.key = key
        self.release = umls_release
        self.interval = 1 / rps
        self.next_request = 0
        self.rx_version = None

    def request(self, url, params=None):
        for attempt in range(3):
            time.sleep(max(0, self.next_request - time.monotonic()))
            self.next_request = time.monotonic() + self.interval
            try:
                response = self.session.get(url, params=params, timeout=10, allow_redirects=False)
                if response.status_code == 429 or response.status_code >= 500:
                    time.sleep(2**attempt)
                    continue
                if response.status_code != 200:
                    raise RuntimeError(f"Terminology service returned HTTP {response.status_code}")
                return response.json()
            except (requests.Timeout, requests.ConnectionError):
                time.sleep(2**attempt)
            except (requests.RequestException, ValueError):
                raise RuntimeError("Invalid terminology service response") from None
        raise RuntimeError("Terminology service unavailable after three attempts")

    def rx(self, term):
        base = "https://rxnav.nlm.nih.gov/REST"
        ids = (
            self.request(f"{base}/rxcui.json", {"name": term, "search": 1})
            .get("idGroup", {})
            .get("rxnormId", [])
        )
        return [
            {
                "id": ident,
                "name": self.request(f"{base}/rxcui/{ident}/properties.json")["properties"]["name"],
            }
            for ident in sorted(set(ids))
            if ident.isdigit()
        ]

    def umls(self, term, kind):
        base = "https://uts-ws.nlm.nih.gov/rest"
        semantic = {
            EntityType.MEDICAL_CONDITION: "T047|T191|T046|T048",
            EntityType.CLINICAL_FINDING: "T033|T184",
            EntityType.LABORATORY_TEST: "T059|T060",
        }[kind]
        params = {
            "string": term,
            "searchType": "exact",
            "semanticTypes": semantic,
            "apiKey": self.key,
        }
        rows = self.request(f"{base}/search/{self.release}", params)["result"]["results"]
        hits = {}
        for row in rows:
            ident = row["ui"]
            if not re.fullmatch(r"C\d+", ident) or ident in hits:
                continue
            concept = self.request(
                f"{base}/content/{self.release}/CUI/{ident}", {"apiKey": self.key}
            )["result"]
            candidate = {
                "id": ident,
                "name": concept["name"],
                "semantic_types": [item["name"] for item in concept.get("semanticTypes", [])],
            }
            if kind == EntityType.LABORATORY_TEST and len(rows) == 1:
                atoms = self.request(
                    f"{base}/content/{self.release}/CUI/{ident}/atoms",
                    {"apiKey": self.key, "sabs": "SNOMEDCT_US", "pageSize": 100},
                )["result"]
                codes = {
                    atom["code"].rsplit("/", 1)[-1]
                    for atom in atoms
                    if atom.get("rootSource") == "SNOMEDCT_US" and atom.get("code")
                }
                candidate["snomedct_us"] = sorted(code for code in codes if code.isdigit())
            hits[ident] = candidate
        return list(hits.values())

    def normalize(self, mention):
        kind = mention.mapped_entity_type
        term = " ".join(mention.text.casefold().split())
        system, version, candidates = None, None, []
        if kind == EntityType.TREATMENT_OR_INTERVENTION or mention.raw_label == "CHEMICAL":
            system = "RxNorm"
            if self.rx_version is None:
                self.rx_version = self.request("https://rxnav.nlm.nih.gov/REST/version.json")
            version = self.rx_version["version"]
        elif self.key and kind in (
            EntityType.MEDICAL_CONDITION,
            EntityType.CLINICAL_FINDING,
            EntityType.LABORATORY_TEST,
        ):
            system, version = "UMLS", self.release
        api_version = self.rx_version.get("apiVersion") if system == "RxNorm" else None
        if system:
            key = stable_id("1", system, version, api_version, kind, term)
            path = self.cache / (key + ".json")
            if path.exists():
                candidates = json.loads(path.read_text(encoding="utf-8"))
            else:
                candidates = self.rx(term) if system == "RxNorm" else self.umls(term, kind)
                with NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=self.cache, delete=False
                ) as stream:
                    temp = Path(stream.name)
                    json.dump(candidates, stream)
                try:
                    temp.replace(path)
                finally:
                    temp.unlink(missing_ok=True)
        status = {0: "UNRESOLVED", 1: "MATCHED"}.get(len(candidates), "AMBIGUOUS")
        return {
            "mention_id": mention.mention_id,
            "system": system,
            "release": version,
            "normalizer": "1",
            "status": status,
            "method": "exact_or_normalized" if system else None,
            "candidates": candidates,
            "api_version": api_version,
        }
