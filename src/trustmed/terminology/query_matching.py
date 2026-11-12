"""Exact phrase matching for terminology names and aliases."""

import re


def normalize_query(text):
    return " ".join(text.casefold().split())


def resolve_aliases(query, aliases):
    normalized = normalize_query(query)
    hits = [
        (match.start(), match.end(), ident)
        for ident, names in aliases
        for name in names
        for match in re.finditer(rf"(?<!\w){re.escape(normalize_query(name))}(?!\w)", normalized)
    ]
    return sorted(
        {
            ident
            for start, end, ident in hits
            if not any(a <= start and end <= b and (a, b) != (start, end) for a, b, _ in hits)
        }
    )
