"""Resolve conversational references without forwarding raw history."""

import re

from trustmed.orchestration.medication_scope import ADVERSE_EFFECT, COMBINATION, product_comparison
from trustmed.orchestration.understanding import understand
from trustmed.retrieval.experience import asks_about_anecdotal_causation, requests_experiences
from trustmed.schemas.grounding import PriorAnswerContext

TYPED_REFERENCES = {
    "condition": "MedicalCondition",
    "disease": "MedicalCondition",
    "medication": "TreatmentOrIntervention",
    "drug": "TreatmentOrIntervention",
    "test": "LaboratoryTest",
}
REFERENCE = re.compile(
    rf"\b(?:(?:this|that)\s+(?P<kind>{'|'.join(TYPED_REFERENCES)})|the other one|it|its|them)\b",
    re.I,
)
CORRECTION = re.compile(r"^(?:actually[, ]+)?i meant ([a-z][a-z -]{0,48})[.!]?$", re.I)
COMPARISON = re.compile(r"\b(?:compare|versus|vs\.?|difference between)\b", re.I)
MEDICATION_SWITCH = re.compile(
    r"^(?:now[, ]+)?(?:switch(?:ing)? (?:from [^?!.;,]+? )?to|"
    r"change (?:the topic )?to|new (?:drug|medication) called)\s+",
    re.I,
)
REPORTED = re.compile(r"\b(?:i think|i suspect|causes?|causing)\b", re.I)
OBJECT_FOLLOWUP = re.compile(
    r"^why does (?P<entity>it|[a-z][a-z0-9 -]{0,48}) "
    r"(?:cause|do) (?P<object>them|that)\??$",
    re.I,
)
ASSERTION = re.compile(
    r"(?P<subject>[a-z][a-z0-9 -]{0,48}?) "
    r"(?:(?:definitely|can|may|might) )?(?P<verb>causes?|involves?|damages?) "
    r"(?P<object>[a-z][a-z0-9 ,/-]{0,64})[.!]?",
    re.I,
)
MULTIPLE = re.compile(r"[,/]|\b(?:and|or)\b", re.I)
ADDITIONAL = re.compile(
    r"\b(?:what else|anything else|tell me more|more about|another|besides that|"
    r"other things|what other)\b",
    re.I,
)
ELLIPTICAL = re.compile(
    r"^(?:and\s+)?(?:what else|anything else|tell me more|more about that|besides that)"
    r"[?.!]*$",
    re.I,
)
TOPIC_RETURN = re.compile(
    r"^going back to (?P<topic>[^,?.!]+)(?:[,.:]\s*(?P<question>.+))?[?!.]?$", re.I
)
IMPLICIT_FOLLOWUPS = (
    (
        re.compile(r"^what are (?:some |the )?(?:common )?symptoms[?!.]*$", re.I),
        "MedicalCondition",
        "What are the symptoms of {topic}?",
    ),
    (
        re.compile(
            r"^what (?:are (?:some |the )?(?:common )?complications|"
            r"(?:common )?complications (?:can|may|could) (?:occur|develop|arise))[?!.]*$",
            re.I,
        ),
        "MedicalCondition",
        "What complications can occur with {topic}?",
    ),
    (
        re.compile(
            r"^what are (?:(?:some|the|common|documented|known) )*"
            r"(?:side effects|adverse reactions|adverse effects)[?!.]*$",
            re.I,
        ),
        "TreatmentOrIntervention",
        "What are the side effects of {topic}?",
    ),
    (
        re.compile(r"^what have (?:patients|people|users|others) experienced[?!.]*$", re.I),
        None,
        "What have people experienced with {topic}?",
    ),
    (
        re.compile(
            r"^what side effects do (?:patients|people|users) report experiencing[?!.]*$", re.I
        ),
        "TreatmentOrIntervention",
        "What side effects do people report experiencing with {topic}?",
    ),
    (
        re.compile(r"^are those reports clinically proven[?!.]*$", re.I),
        None,
        "Are those reports about {topic} clinically proven?",
    ),
)


def switch_target(query):
    switch = MEDICATION_SWITCH.match(query.strip())
    if switch:
        target = re.split(
            r"[?!.;,]|\bfrom\b", query.strip()[switch.end() :], maxsplit=1, flags=re.I
        )
        return target[0].strip()
    return None


def unresolved_medication_switch(query, terminology):
    target = switch_target(query)
    return bool(target) and not understand(target, terminology).resolved_entities


def unresolved_medication_request(query, terminology):
    if unresolved_medication_switch(query, terminology):
        return True
    target = re.search(
        rf"{ADVERSE_EFFECT.pattern}\s+(?:of|from|with)\s+([^?.!]+)$",
        query.strip().rstrip("?!."),
        re.I,
    )
    return bool(
        target
        and not REFERENCE.search(target[1])
        and not understand(target[1], terminology).resolved_entities
    )


def additional_answer_context(raw_query, resolved_query, history, context, terminology):
    """Carry just the last answer on the same topic for an explicit request for more."""
    active = context.get("ACTIVE_ENTITY", [])
    if (
        not ADDITIONAL.search(raw_query)
        or len(active) != 1
        or context.get("AMBIGUOUS_TOPIC")
        or MEDICATION_SWITCH.search(raw_query)
        or active[0].get("unresolved")
    ):
        return resolved_query, None
    explicit = understand(raw_query, terminology).resolved_entities
    if explicit and {entity.entity_id for entity in explicit} != {active[0]["entity_id"]}:
        return resolved_query, None
    prior = next((row for row in reversed(history) if row["role"] == "ASSISTANT"), None)
    if prior is None:
        return resolved_query, None
    answer = re.sub(r"\[[EP][1-9][0-9]*\]", "", prior["content"]).strip()[:1500].strip()
    if not answer:
        return resolved_query, None
    if ELLIPTICAL.fullmatch(raw_query.strip()):
        earlier = next(
            (
                row["content"]
                for row in reversed(history)
                if row["role"] == "USER"
                and any(
                    item.entity_id == active[0]["entity_id"]
                    for item in understand(row["content"], terminology).resolved_entities
                )
            ),
            active[0]["canonical_name"],
        )
        resolved_query = f"{raw_query.rstrip('?.!')} about: {earlier}"
    return resolved_query, PriorAnswerContext(
        assistant_message_id=str(prior["message_id"]), text=answer
    )


class MemoryRetriever:
    def __init__(self, store, terminology):
        self.store = store
        self.terminology = terminology

    def retrieve_context(self, conversation_id):
        return self.store.load(conversation_id)

    def resolve_object_followup(self, query, history, context):
        followup = OBJECT_FOLLOWUP.fullmatch(query.strip())
        if followup is None:
            return None
        previous = next((row for row in reversed(history) if row["role"] == "USER"), None)
        prior = ASSERTION.fullmatch(previous["content"].strip()) if previous else None
        if not prior:
            return query, "UNRESOLVED_REFERENCE", {}
        subject, obj = (prior[name].strip() for name in ("subject", "object"))
        if MULTIPLE.search(subject) or MULTIPLE.search(obj) or context.get("AMBIGUOUS_TOPIC"):
            return query, "AMBIGUOUS_REFERENCE", {}
        explicit = followup["entity"]
        mentioned = understand(subject, self.terminology).resolved_entities
        if len(mentioned) > 1:
            return query, "AMBIGUOUS_REFERENCE", {}
        if not mentioned and subject.casefold() not in self.terminology.excluded:
            return query, "UNRESOLVED_REFERENCE", {}
        name = mentioned[0].canonical_name if mentioned else subject
        if explicit.casefold() not in {"it", subject.casefold(), name.casefold()}:
            return query, "UNRESOLVED_REFERENCE", {}
        verb = "damage" if prior["verb"].lower().startswith("damage") else "cause"
        return (
            f"Why does {name} {verb} {obj}?",
            "MEMORY",
            {
                "entity_bindings": {explicit: name},
                "object_bindings": {followup["object"]: obj},
                "source_message_ids": [previous["message_id"]],
                "source": "USER_STATEMENT",
            },
        )

    def resolve(self, query, context):
        target = switch_target(query)
        if target:
            focus = understand(target, self.terminology).resolved_entities
            if not focus:
                return query, "EXPLICIT"
            if len(focus) == 1:
                remainder = re.split(r"[.!;,]\s*", query, maxsplit=1)
                question = remainder[1].strip() if len(remainder) > 1 else ""
                if question:
                    scoped = REFERENCE.sub(
                        lambda match: f"{target}'s" if match[0].lower() == "its" else target,
                        question,
                    )
                    return (
                        scoped if scoped != question else f"{question} (about {target})"
                    ), "EXPLICIT"
                return f"Tell me about {target}.", "EXPLICIT"
        explicit = understand(query, self.terminology)
        returning = TOPIC_RETURN.fullmatch(query.strip())
        if returning:
            topic = returning["topic"].strip()
            focus = understand(topic, self.terminology).resolved_entities
            remainder = returning["question"]
            if len(focus) == 1 or topic.casefold() == "diabetes":
                if not remainder:
                    return f"Tell me about {topic}.", "EXPLICIT"
                if not REFERENCE.search(remainder):
                    return query, "EXPLICIT"
                scoped, status = self.resolve(
                    remainder,
                    {
                        "ACTIVE_ENTITY": [
                            {
                                "canonical_name": topic,
                                "entity_type": (
                                    focus[0].entity_type if focus else "MedicalCondition"
                                ),
                            }
                        ]
                    },
                )
                if status == "MEMORY":
                    return scoped[0].upper() + scoped[1:], "EXPLICIT"
                return query, status
        matches = list(REFERENCE.finditer(query))
        evidence_comparison = bool(
            ADVERSE_EFFECT.search(query)
            and COMPARISON.search(query)
            and requests_experiences(query)
        )
        implicit = next(
            (
                (kind, prefix)
                for pattern, kind, prefix in IMPLICIT_FOLLOWUPS
                if pattern.fullmatch(query.strip())
            ),
            None,
        )
        if explicit.resolved_entities:
            drugs = {
                e.canonical_name
                for e in explicit.resolved_entities
                if e.entity_type == "TreatmentOrIntervention"
            }
            if (
                matches
                and len(explicit.resolved_entities) > 1
                and not (
                    len(drugs) == len(explicit.resolved_entities) and COMBINATION.search(query)
                )
            ):
                return query, "AMBIGUOUS_REFERENCE"
            return query, "EXPLICIT"
        proof = asks_about_anecdotal_causation(query)
        if not (matches or implicit or evidence_comparison or proof):
            return query, "INDEPENDENT"
        active = context.get("ACTIVE_ENTITY", [])
        if proof and not matches and not active:
            return query, "INDEPENDENT"
        if len(active) > 1 or context.get("AMBIGUOUS_TOPIC"):
            return query, "AMBIGUOUS_REFERENCE"
        if len(active) != 1 or any(
            match[0].lower() in {"the other one", "them"} for match in matches
        ):
            return query, "UNRESOLVED_REFERENCE"
        entity = active[0]
        if entity.get("unresolved"):
            return query, "UNRESOLVED_REFERENCE"
        name = entity["canonical_name"]
        if implicit:
            kind, template = implicit
            if kind is not None and entity.get("entity_type") != kind:
                return query, "UNRESOLVED_REFERENCE"
            label = "type 2 diabetes" if name == "Diabetes Mellitus, Type 2" else name
            return template.format(topic=label), "MEMORY"
        if any(
            entity.get("entity_type") != TYPED_REFERENCES[match["kind"].lower()]
            for match in matches
            if match["kind"]
        ):
            return query, "UNRESOLVED_REFERENCE"
        resolved = REFERENCE.sub(
            lambda match: f"{name}'s" if match[0].lower() == "its" else name, query
        )
        if not matches and (evidence_comparison or proof):
            resolved = f"{resolved.rstrip('?.!')} (about {name})?"
        return resolved, "MEMORY"

    def extract(self, query, understood, resolution):
        explicit = understand(switch_target(query) or query, self.terminology)
        values = {}
        entities = [entity.model_dump(mode="json") for entity in explicit.resolved_entities]
        returning = TOPIC_RETURN.fullmatch(query.strip())
        if returning and resolution == "EXPLICIT":
            focus = understand(returning["topic"], self.terminology).resolved_entities
            if len(focus) == 1:
                entities = [focus[0].model_dump(mode="json")]
            elif returning["topic"].strip().casefold() == "diabetes":
                entities = [
                    {
                        "canonical_name": "diabetes",
                        "entity_id": None,
                        "entity_type": "MedicalCondition",
                    }
                ]
        correction = CORRECTION.fullmatch(query.strip())
        unresolved_alternative = bool(
            entities
            and MULTIPLE.search(query)
            and any(
                re.search(rf"\b{re.escape(term)}\b", query, re.I)
                for term in self.terminology.excluded
            )
        )
        if correction and not entities:
            # Preserve an explicitly corrected surface label without claiming normalization.
            entities = [{"canonical_name": correction[1].strip(), "entity_id": None}]
        drugs = {
            entity["canonical_name"]
            for entity in entities
            if entity.get("entity_type") == "TreatmentOrIntervention"
        }
        topic_names = [entity["canonical_name"] for entity in entities]
        if (
            len(drugs) > 1
            and len(drugs) == len(entities)
            and COMBINATION.search(query)
            and not unresolved_alternative
        ):
            entities = [
                {
                    "canonical_name": f"{'/'.join(sorted(drugs))} combination",
                    "entity_id": None,
                    "entity_type": "TreatmentOrIntervention",
                    "ingredients": sorted(drugs),
                }
            ]
        if unresolved_medication_request(query, self.terminology):
            entities = [{"unresolved": True}]
            topic_names = []
        comparing_topics = product_comparison(query, drugs) or (
            COMPARISON.search(query) and not requests_experiences(query) and not drugs
        )
        if entities or correction or (resolution != "MEMORY" and comparing_topics):
            values["ACTIVE_ENTITY"] = entities
            values["ACTIVE_TOPIC"] = topic_names
            values["AMBIGUOUS_TOPIC"] = unresolved_alternative or bool(
                comparing_topics and len(entities) < 2
            )
            values["REFERENCE_BINDING"] = None
            values["USER_STATED_CONTEXT"] = None
        if understood is not None:
            values["PRIOR_INTENT"] = [intent.value for intent in understood.intent_labels]
        if resolution == "MEMORY":
            values["REFERENCE_BINDING"] = {
                "entity_ids": [entity.entity_id for entity in understood.resolved_entities]
                if understood
                else []
            }
        if REPORTED.search(query) and explicit.resolved_entities:
            values["USER_STATED_CONTEXT"] = {"source": "USER_STATEMENT"}
        return values
