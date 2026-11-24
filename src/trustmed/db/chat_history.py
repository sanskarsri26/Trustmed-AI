"""Private browser history and an atomic completed-turn adapter."""

import re
from uuid import uuid4

from trustmed.orchestration.understanding import understand

MAX_TITLE_LENGTH = 90
TITLE_WORDS = re.compile(r"[^\W_]+(?:[-’'][^\W_]+)*", re.UNICODE)
STOP_WORDS = set(
    "what are is how does do can could why when where me tell about the a an please and of".split()
)


def validated_title(value):
    if not isinstance(value, str) or not value.isprintable():
        raise ValueError("Invalid title")
    title = " ".join(value.split())
    if (
        not 1 <= len(title) <= MAX_TITLE_LENGTH
        or not 1 <= len(title.split()) <= 3
        or not 1 <= len(TITLE_WORDS.findall(title)) <= 3
    ):
        raise ValueError("Use a title with one to three words")
    return title


def conversation_title(query, terminology):
    entities = understand(query, terminology).resolved_entities
    if entities:
        name = entities[0].canonical_name
        name = {
            "Diabetes Mellitus, Type 2": "Type 2 Diabetes",
            "Hypertension": "High Blood Pressure",
            "HbA1c test": "Understanding A1C",
        }.get(name, name)
        words = name.split()
        if len(words) == 1 and "side effects" in query.casefold():
            words.extend(["Side", "Effects"])
        elif len(words) < 3 and re.search(r"\bcauses?\b", query, re.I):
            words.append("Causes")
        return " ".join(words[:3])
    words = [word for word in TITLE_WORDS.findall(query) if word.casefold() not in STOP_WORDS]
    return " ".join(word[:25].capitalize() for word in words[:3]) or "New Conversation"


class PendingChatTurn:
    """Use the existing memory interface, but publish only a completed response."""

    def __init__(self, store):
        self.store = store
        self.new_key = None
        self.turn = None

    def get_conversation(self, key):
        return self.store.get_conversation(key)

    def create_conversation(self):
        self.new_key = str(uuid4())
        return self.new_key

    def load(self, key):
        return ([], {}) if key == self.new_key else self.store.load(key)

    def save_turn(self, key, query, answer, context):
        self.turn = key, query, answer, context

    def complete(self, event, request_id, terminology):
        if self.turn is None or self.turn[0] != event["conversation_id"]:
            raise RuntimeError("No completed turn to persist")
        key, query, answer, context = self.turn
        self.store.save_turn(
            key,
            query,
            answer,
            context,
            create=key == self.new_key,
            display={"question": query, "event": event},
            request_id=request_id,
            title=conversation_title(query, terminology),
        )
