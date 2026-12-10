"""Short, profile-specific notes. Existing user edits are preserved on upgrade."""
from __future__ import annotations

import json
from pathlib import Path

PERSONAL_PATH = Path(__file__).parent / "personal.json"
ALLOWED = {"nickname": 40, "alias": 40, "custom_message": 900}

# Exact earlier built-ins are migrated once; genuinely customised text is left alone.
LEGACY_DEFAULT_MESSAGES = {
    "her": (
        "I hope you know I'm really glad I got to know you. You have a way of making an ordinary day feel a little better, "
        "and I notice that more than I probably say.\n\n"
        "তোমার জন্য মন থেকে অনেক ভালো কিছু চাই। নিজের স্বপ্নগুলো নিয়ে এগিয়ে যেও, "
        "আর নিজের যত্ন নিতে ভুলে যেও না। Happy birthday, Saida."
    ),
    "friend": (
        "Piash, I'm lucky to have you as my best friend. Thanks for being around for the random conversations, "
        "the laughs, and the times when a friend actually matters. Hope the year ahead treats you well. "
        "Happy birthday, bro."
    ),
}

V17_LEGACY_MESSAGES = {
    "her": (
        "Saida, I'm glad we got to know each other. I like talking with you, and I notice "
        "the little things you say even when I don't always have a clever reply. I hope "
        "this year brings you plenty of moments that make you genuinely happy.\n\n"
        "নিজের যত্ন নিও, আর নিজের স্বপ্নগুলো নিয়ে এগিয়ে যেও। তোমার জন্য অনেক ভালো কিছু কামনা করি।"
    ),
    "friend": (
        "Piash, I'm genuinely glad you're my best friend. Life is more fun with the random "
        "conversations, the jokes and all the chaos. Here's to more good memories and a "
        "year that goes easy on you, bro."
    ),
}

DEFAULTS: dict[str, dict[str, str]] = {
    "her": {
        "nickname": "Saida Jannat",
        "alias": "Saida",
        "custom_message": (
            "Saida, I don't always find the right words at the right time, but I do notice "
            "the thoughtful things you say and the way you put feelings into words. I'm "
            "glad our paths crossed. I hope the year ahead brings you good people, peaceful "
            "days and plenty of reasons to smile.\n\n"
            "নিজের যত্ন নিও। তোমার জন্য মন থেকে ভালো চাই।"
        ),
    },
    "friend": {
        "nickname": "Piash Talukdar",
        "alias": "Cloudline",
        "custom_message": (
            "Piash, you're one of the people who makes ordinary days more fun. I appreciate "
            "having you as my best friend. Here's to more random chats, anime recommendations, "
            "art ideas and good memories. Happy birthday, bro."
        ),
    },
}


def load_personal(profile_key: str, path: Path = PERSONAL_PATH) -> dict[str, str]:
    defaults = dict(DEFAULTS.get(profile_key, {})) if path == PERSONAL_PATH else {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        section = data.get(profile_key, {})
    except (OSError, ValueError, AttributeError):
        return defaults
    if not isinstance(section, dict):
        return defaults
    cleaned = defaults
    for key, limit in ALLOWED.items():
        value = section.get(key)
        if isinstance(value, str) and value.strip():
            if key == "custom_message" and value.strip() in {
                LEGACY_DEFAULT_MESSAGES.get(profile_key),
                V17_LEGACY_MESSAGES.get(profile_key),
            }:
                continue
            cleaned[key] = value.strip()[:limit]
    return cleaned
