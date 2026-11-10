"""Conservative Unicode lexical normalization; never changes stored passages."""

import re
import unicodedata

# Preserve decimals, slash measurements, and alphanumeric terms such as A1C/eGFR.
_TOKEN = re.compile(r"[^\W_]+(?:[./][^\W_]+)*", re.UNICODE)
_STOPWORDS = frozenset(
    "a an the is are was were be of for to in on and or what how does do".split()
)


def tokenize(text: str, *, lowercase: bool = True, remove_stopwords: bool = False) -> list[str]:
    text = unicodedata.normalize("NFKC", text)
    if lowercase:
        text = text.lower()
    tokens = _TOKEN.findall(text)
    return [t for t in tokens if not remove_stopwords or t.lower() not in _STOPWORDS]
