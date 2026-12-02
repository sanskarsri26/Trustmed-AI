"""Applicability of retrieved drug-product evidence to an adverse-effect question."""

import re
from dataclasses import dataclass

from trustmed.latency import timed
from trustmed.schemas.entity import EntityType
from trustmed.terminology.query_matching import resolve_aliases

ADVERSE_EFFECT = re.compile(r"\b(?:side[- ]effects?|adverse (?:effects?|reactions?))\b", re.I)
PRODUCT_TERMS = re.compile(
    r"\b(?:hcl|hydrochloride|usp|tablets?|capsules?|solution|injection|oral|"
    r"extended.release|fixed.dose|combination|and|with)\b",
    re.I,
)
COMBINATION = re.compile(r"\b(?:combination|fixed.dose|combined|together)\b|/", re.I)
SEPARATE_PRODUCTS = re.compile(r"\b(?:versus|vs|difference between|compare)\b", re.I)


@dataclass(frozen=True)
class MedicationIdentity:
    ingredients: frozenset[str]

    def applies_to(self, wanted, comparing):
        if comparing:
            return len(self.ingredients) == 1 and self.ingredients <= wanted
        return self.ingredients == wanted


def named_ingredients(text, aliases):
    return frozenset(resolve_aliases(text, aliases.items()))


def labeled_product(label, aliases):
    """Accept a complete product label with recognized names and dosage-form syntax."""
    names = named_ingredients(label, aliases)
    if not names or (len(names) == 1 and COMBINATION.search(label)):
        return None
    remainder = label.casefold()
    for alias in sorted(
        {name for group in aliases.values() for name in group}, key=len, reverse=True
    ):
        remainder = re.sub(rf"(?<!\w){re.escape(alias.casefold())}(?!\w)", "", remainder)
    remainder = PRODUCT_TERMS.sub("", remainder)
    if re.fullmatch(r"[\s(),/.-]*", remainder):
        return MedicationIdentity(names)
    return None


REPORT_LIMIT = re.compile(
    r"\b(?:reports?|reporting|anecdotes?|experiences?)\b.{0,240}?"
    r"\b(?:cannot|can't|does not|do not|doesn't|insufficient to|unable to)\b"
    r".{0,100}?\b(?:caus\w*|causal relationship)\b",
    re.I | re.S,
)


def drug_aliases(terminology):
    aliases = {}
    for (kind, alias), (_, concept) in terminology.concepts.items():
        if kind == EntityType.TREATMENT_OR_INTERVENTION:
            aliases.setdefault(concept["name"], []).append(alias)
    for name, group in aliases.items():
        if name.casefold() not in group:
            group.append(name.casefold())
    return aliases


def product_matches(text, wanted, aliases, comparing):
    named = named_ingredients(text, aliases)
    return bool(named) and MedicationIdentity(named).applies_to(wanted, comparing)


def requested_products(query, understanding):
    if not ADVERSE_EFFECT.search(query):
        return set()
    return {
        entity.canonical_name
        for entity in understanding.resolved_entities
        if entity.entity_type == EntityType.TREATMENT_OR_INTERVENTION
    }


def product_comparison(query, wanted):
    return (
        len(wanted) > 1 and not COMBINATION.search(query) and bool(SEPARATE_PRODUCTS.search(query))
    )


def experience_matches(text, wanted, aliases, comparing):
    names = named_ingredients(text, aliases)
    if len(wanted) > 1 and not comparing and not COMBINATION.search(text):
        return False
    if len(names) == 1 and re.search(r"\b(?:combination|fixed.dose)\b", text, re.I):
        return False
    return bool(names) and MedicationIdentity(names).applies_to(wanted, comparing)


@timed("medication.filter")
def applicable(passage, query, wanted, aliases, products=None):
    from trustmed.retrieval.experience import asks_about_anecdotal_causation

    if asks_about_anecdotal_causation(query):
        return bool(REPORT_LIMIT.search(passage.passage_text))
    if not wanted:
        return True
    section = passage.metadata.get("section_title") or ""
    if "combination products" in section.casefold():
        return False
    ingredients = (products or {}).get(passage.url)
    if ingredients:
        identity = MedicationIdentity(frozenset(ingredients))
    elif named_ingredients(passage.title or "", aliases):
        # A named but incomplete label must not be rescued by a mention in the body.
        identity = labeled_product(passage.title, aliases)
    else:
        # Some passages carry a product label in a section heading or a leading label.
        lead = re.split(
            r":|\s+(?:(?:can|may) cause|causes|is associated with)\b",
            passage.passage_text,
            maxsplit=1,
            flags=re.I,
        )[0]
        identity = labeled_product(section, aliases) or labeled_product(lead, aliases)
    return bool(identity and identity.applies_to(wanted, product_comparison(query, wanted)))
