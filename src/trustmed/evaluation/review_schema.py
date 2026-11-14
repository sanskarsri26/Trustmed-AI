"""Require every blinded annotation key, including irrelevant passages and false links."""

from copy import deepcopy


def keyed_schema(definition, item_schema, ids, *, omit=()):
    value = deepcopy(item_schema)
    for key in omit:
        value["properties"].pop(key)
        value["required"].remove(key)
    return {
        "type": "object",
        "properties": {key: deepcopy(value) for key in ids},
        "required": list(ids),
        "additionalProperties": False,
    }


def complete_review_schema(packet, kind, definition):
    definition = deepcopy(definition)
    if kind == "passage":
        keys = [p["passage_id"] for p in packet["reference_evidence"]]
        definition["properties"]["passages"] = keyed_schema(
            definition, definition["$defs"]["PassageGrade"], keys, omit=("passage_id",)
        )
    else:
        claims = [c["id"] for c in packet["claims"]]
        claim_schema = deepcopy(definition["$defs"]["ClaimReview"])
        choices = claim_schema["properties"]["cited_support"]["enum"]
        claim_schema["properties"]["cited_support"]["enum"] = (
            [v for v in choices if v != "not_applicable"]
            if packet["cited_evidence"]
            else ["not_applicable"]
        )
        definition["properties"]["claims"] = keyed_schema(
            definition, claim_schema, claims, omit=("claim_id",)
        )
        links = [f"L{i}" for i, _ in enumerate(emitted_links(packet), 1)]
        definition["properties"]["citation_links"] = keyed_schema(
            definition, definition["$defs"]["LinkReview"], links, omit=("claim_id", "evidence_id")
        )
    return definition


def emitted_links(packet):
    return [(c["id"], key) for c in packet["claims"] for key in c.get("citation_ids", [])]


def review_request_data(packet, kind):
    if kind == "passage":
        return packet
    return {
        **packet,
        "citation_links_to_review": [
            dict(link_id=f"L{i}", claim_id=claim, evidence_id=evidence)
            for i, (claim, evidence) in enumerate(emitted_links(packet), 1)
        ],
    }


def decode_review(data, packet, kind):
    data = deepcopy(data)
    if kind == "passage" and isinstance(data.get("passages"), dict):
        data["passages"] = [{"passage_id": key, **value} for key, value in data["passages"].items()]
    if kind == "answer":
        if isinstance(data.get("claims"), dict):
            data["claims"] = [{"claim_id": key, **value} for key, value in data["claims"].items()]
        if isinstance(data.get("citation_links"), dict):
            expected = {
                f"L{i}": (claim, evidence)
                for i, (claim, evidence) in enumerate(emitted_links(packet), 1)
            }
            if set(data["citation_links"]) != set(expected):
                raise ValueError("Incomplete keyed citation review")
            data["citation_links"] = [
                {"claim_id": expected[key][0], "evidence_id": expected[key][1], **value}
                for key, value in data["citation_links"].items()
            ]
    return data
