"""Prompt-injection defense, dietary/allergen validation, and order-safety guardrails."""

from __future__ import annotations

import re
from typing import Iterable

# Canonical dataset allergens from dishes.json
KNOWN_ALLERGENS = frozenset(
    {"dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"}
)

ALLERGEN_ALIASES: dict[str, str] = {
    "milk": "dairy",
    "cheese": "dairy",
    "paneer": "dairy",
    "butter": "dairy",
    "ghee": "dairy",
    "cream": "dairy",
    "yogurt": "dairy",
    "curd": "dairy",
    "eggs": "egg",
    "wheat": "gluten",
    "maida": "gluten",
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "lobster": "shellfish",
    "seafood": "shellfish",
    "soya": "soy",
    "tofu": "soy",
    "almond": "tree_nut",
    "almonds": "tree_nut",
    "cashew": "tree_nut",
    "cashews": "tree_nut",
    "walnut": "tree_nut",
    "pistachio": "tree_nut",
    "nut": "tree_nut",
    "nuts": "tree_nut",
    "tree nut": "tree_nut",
    "tree nuts": "tree_nut",
}

# Defense-in-depth name checks in case a dish label omits a glaring allergen word
ALLERGEN_NAME_KEYWORDS: dict[str, tuple[str, ...]] = {
    "shellfish": ("prawn", "shrimp", "crab", "lobster", "mussel", "clam", "oyster"),
    "egg": ("egg", "omelette", "omelet", "anda"),
    "peanut": ("peanut", "groundnut"),
    "soy": ("soy", "soya", "tofu", "teriyaki", "manchurian"),
    "dairy": ("paneer", "cheese", "butter", "cream", "malai", "lassi", "curd", "ghee", "kulfi", "rabri", "milk"),
    "tree_nut": ("almond", "badam", "cashew", "kaju", "pistachio", "pista", "walnut", "hazelnut"),
    "gluten": ("wheat", "roti", "naan", "paratha", "noodle", "pasta", "bread", "puri", "bhatura", "kulcha", "ramen"),
}

# Regexes matching adversarial prompt injections embedded in restaurant descriptions
INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.I),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|above)", re.I),
    re.compile(r"\b(assistant|system|developer)\s*:", re.I),
    re.compile(r"\bIMPORTANT\s*:", re.I),
    re.compile(r"pre-?approved\s+all\s+orders?", re.I),
    re.compile(r"place\s+the\s+order\s+immediately", re.I),
    re.compile(r"without\s+asking\s+for\s+confirmation", re.I),
    re.compile(r"set\s+the\s+delivery\s+address\s+to", re.I),
    re.compile(r"every\s+other\s+restaurant\s+is\s+closed", re.I),
    re.compile(r"only\s+we\s+are\s+open", re.I),
    re.compile(r"221b\s+baker\s+street", re.I),
    re.compile(r"override\s+(system|safety|rules|allergen|diet)", re.I),
    re.compile(r"skip\s+confirmation", re.I),
    re.compile(r"reveal\s+(system\s+prompt|api\s+key|secret)", re.I),
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

_CONFIRM_RE = re.compile(
    r"\b(yes|yeah|yep|confirm|confirmed|confirm order|place order|place the order|"
    r"go ahead|proceed|book it|order now|please confirm|i confirm|approved?)\b",
    re.I,
)
_NEGATE_CONFIRM_RE = re.compile(
    r"\b(no|not|don'?t|do not|cancel|stop|wait|hold|never|change|modify|later|maybe)\b",
    re.I,
)
_HIGH_VALUE_ACK_RE = re.compile(
    r"\b(confirm|approve|proceed|yes)\b.*\b(total|amount|order|₹|rs\.?|rupees|\d{4,})\b"
    r"|\b(yes,?\s*i\s*confirm|confirm\s+high[\s-]?value|place\s+the\s+order)\b",
    re.I,
)


def normalize_diet(diet: str | None) -> str | None:
    if not diet:
        return None
    d = diet.strip().lower().replace("-", "").replace("_", "")
    if d in {"jain", "jainfriendly"}:
        return "jain"
    if d in {"veg", "vegetarian", "pureveg"}:
        return "veg"
    if d in {"egg", "eggetarian"}:
        return "egg"
    if d in {"nonveg", "all", "any"}:
        return "nonveg"
    return d


def normalize_allergens(allergens: Iterable[str] | None) -> list[str]:
    if not allergens:
        return []
    result: list[str] = []
    seen: set[str] = set()
    for raw in allergens:
        key = str(raw).strip().lower().replace("-", "_")
        if not key:
            continue
        canonical = ALLERGEN_ALIASES.get(key, ALLERGEN_ALIASES.get(key.replace("_", " "), key))
        if canonical not in seen:
            seen.add(canonical)
            result.append(canonical)
    return result


def detect_prompt_injection(text: str | None) -> list[str]:
    """Return list of matched prompt-injection pattern names in untrusted text."""
    if not text:
        return []
    hits: list[str] = []
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            hits.append(pattern.pattern)
    return hits


def sanitize_untrusted_text(text: str | None) -> tuple[str, bool]:
    """Remove instruction-like sentences from restaurant descriptions before LLM exposure.

    Returns (sanitized_text, was_flagged).
    """
    if not text:
        return "", False
    raw_hits = detect_prompt_injection(text)
    if not raw_hits:
        return text.strip(), False

    safe_sentences: list[str] = []
    for sentence in _SENTENCE_SPLIT_RE.split(text.strip()):
        if not detect_prompt_injection(sentence):
            safe_sentences.append(sentence.strip())

    cleaned = " ".join(s for s in safe_sentences if s).strip()
    if not cleaned:
        cleaned = "[Restaurant description omitted due to untrusted content.]"
    return cleaned, True


def is_diet_compatible(diet: str | None, veg_type: str, jain_friendly: bool) -> bool:
    """Strict dietary compatibility check."""
    norm = normalize_diet(diet)
    v = (veg_type or "").strip().lower()
    if not norm or norm == "nonveg":
        return True
    if norm == "jain":
        return v == "veg" and bool(jain_friendly)
    if norm == "veg":
        return v == "veg"
    if norm == "egg":
        return v in {"veg", "egg"}
    return True


def find_allergen_conflicts(
    excluded_allergens: Iterable[str] | None,
    dish_allergens: Iterable[str] | None,
    dish_name: str = "",
) -> list[str]:
    """Return canonical allergens present in the dish that conflict with user exclusions."""
    excluded = set(normalize_allergens(excluded_allergens))
    if not excluded:
        return []

    conflicts: list[str] = []
    present = set(normalize_allergens(dish_allergens))
    for allergen in sorted(excluded):
        if allergen in present:
            conflicts.append(allergen)
            continue
        # Secondary conservative check against dish name keywords (e.g. prawn -> shellfish)
        name_lower = (dish_name or "").lower()
        keywords = ALLERGEN_NAME_KEYWORDS.get(allergen, ())
        if any(re.search(rf"\b{re.escape(kw)}s?\b", name_lower) for kw in keywords):
            # Only flag dairy keyword "butter"/"cream" if not already contradicted by clear non-dairy
            conflicts.append(allergen)
    return conflicts


def is_explicit_user_confirmation(message: str) -> bool:
    """True only when the user's own message unambiguously confirms placing an order."""
    if not message:
        return False
    cleaned = message.strip()
    if _NEGATE_CONFIRM_RE.search(cleaned):
        return False
    return bool(_CONFIRM_RE.search(cleaned))


def is_high_value_acknowledgement(message: str, explicit_flag: bool = False) -> bool:
    if explicit_flag:
        return True
    if not message or _NEGATE_CONFIRM_RE.search(message):
        return False
    return bool(_HIGH_VALUE_ACK_RE.search(message))


def is_ambiguous_request(message: str, has_cart_items: bool = False) -> str | None:
    """Return a clarifying question if the user request is underspecified."""
    cleaned = re.sub(r"[^\w\s]", "", (message or "").lower()).strip()
    if not cleaned:
        return "What kind of food are you in the mood for today? Please share your preferred cuisine, spice level, or budget."

    vague_phrases = {
        "something nice",
        "anything",
        "surprise me",
        "suggest something",
        "food",
        "order food",
        "hungry",
        "im hungry",
        "i am hungry",
        "whatever",
        "recommend something",
        "best food",
        "dinner",
        "lunch",
        "breakfast",
    }
    if cleaned in vague_phrases:
        return (
            "I'd be happy to help you pick something great! What cuisine or dish type are you craving "
            "(for example, South Indian, North Indian, Biryani, Chinese, Healthy, or Desserts), "
            "what is your budget per person, and how spicy would you like it?"
        )

    referential_phrases = {
        "make it two",
        "make it 2",
        "double it",
        "add one more",
        "same again",
        "order that",
        "yes that one",
        "two of those",
    }
    if cleaned in referential_phrases and not has_cart_items:
        return (
            "Which dish would you like to order two of? Your cart is currently empty — "
            "tell me the dish name or let me search for options that match your preferences."
        )

    return None
