"""
Natural Language Understanding module.
Rule-based extraction of travel intent from free-text prompts.
No external library required — uses Python's re module.

Extracted fields:
  - destination (str)
  - days (int)
  - budget (float)
  - preferences (list[str])
  - source (str)  — optional origin city
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional


# --------------------------------------------------------------------------- #
# Data class for structured intent
# --------------------------------------------------------------------------- #
@dataclass
class TravelIntent:
    destination: str = ""
    days: int = 2
    budget: float = 5000.0
    preferences: List[str] = field(default_factory=list)
    source: str = "Unknown"
    raw_prompt: str = ""
    confidence: float = 0.0


# --------------------------------------------------------------------------- #
# Keyword banks
# --------------------------------------------------------------------------- #
PREFERENCE_KEYWORDS = {
    "nature": ["nature", "wildlife", "forest", "hill", "trek", "hiking", "waterfall", "beach", "mountains"],
    "budget": ["cheap", "budget", "affordable", "low cost", "economy", "backpacker"],
    "luxury": ["luxury", "premium", "5 star", "five star", "resort", "spa"],
    "adventure": ["adventure", "trekking", "camping", "rafting", "climbing", "bungee"],
    "cultural": ["culture", "heritage", "temple", "museum", "history", "historical"],
    "food": ["food", "cuisine", "restaurant", "street food", "local food"],
    "family": ["family", "kids", "children", "child-friendly"],
}

COMMON_DESTINATIONS = [
    "Munnar", "Goa", "Manali", "Shimla", "Rishikesh", "Darjeeling", "Ooty",
    "Coorg", "Wayanad", "Kodaikanal", "Udaipur", "Jaipur", "Agra", "Delhi",
    "Mumbai", "Kolkata", "Chennai", "Bangalore", "Hyderabad", "Pune",
    "Mysore", "Hampi", "Alleppey", "Kochi", "Trivandrum", "Varanasi",
    "Amritsar", "Leh", "Ladakh", "Spiti", "Andaman", "Kasol", "Bir Billing",
]

DESTINATION_PREPOSITIONS = ["to", "in", "at", "visit", "visiting", "explore", "exploring"]


# --------------------------------------------------------------------------- #
# Core extraction functions
# --------------------------------------------------------------------------- #
def _extract_destination(text: str) -> str:
    """Try to find a destination using known cities, then fallback to preposition heuristic."""
    # 1. Check known destinations (case-insensitive)
    for dest in COMMON_DESTINATIONS:
        if dest.lower() in text.lower():
            return dest

    # 2. Preposition heuristic: grab 1-3 capitalised words after "to/in/at/..."
    pattern = r"(?:^|\s)(?:" + "|".join(DESTINATION_PREPOSITIONS) + r")\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})"
    match = re.search(pattern, text)
    if match:
        return match.group(1).strip()

    # 3. Capitalised words that aren't common travel words
    skip_words = {"Plan", "Trip", "Days", "Night", "Under", "Budget", "Rs", "Inr"}
    capitals = re.findall(r"\b([A-Z][a-z]{2,})\b", text)
    for word in capitals:
        if word not in skip_words:
            return word

    return "Unknown"


def _extract_days(text: str) -> int:
    """Extract number of days/nights from the prompt."""
    patterns = [
        r"(\d+)\s*[-]?\s*days?",
        r"(\d+)\s*[-]?\s*nights?",
        r"(\d+)\s*[-]?\s*day\s+trip",
        r"(\d+)\s*[-]?\s*night\s+trip",
        r"for\s+(\d+)\s+days?",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    return 2  # sensible default


def _extract_budget(text: str) -> float:
    """Extract budget amount from the prompt (handles ₹, Rs, INR, etc.)."""
    patterns = [
        r"(?:₹|rs\.?|inr)\s*(\d[\d,]*)",
        r"(\d[\d,]*)\s*(?:₹|rs\.?|inr)",
        r"under\s+(\d[\d,]*)",
        r"within\s+(\d[\d,]*)",
        r"budget\s+(?:of\s+)?(?:₹|rs\.?|inr)?\s*(\d[\d,]*)",
        r"(\d[\d,]*)\s*(?:rupees?|bucks?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount_str = match.group(1).replace(",", "")
            return float(amount_str)
    return 5000.0  # sensible default


def _extract_preferences(text: str) -> List[str]:
    """Detect preference tags from keyword matching."""
    found = []
    lower = text.lower()
    for tag, keywords in PREFERENCE_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            found.append(tag)
    return found


def _extract_source(text: str) -> str:
    """Try to detect source city (e.g. 'from Kochi')."""
    match = re.search(r"from\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", text)
    if match:
        return match.group(1).strip()
    return "Unknown"


def _compute_confidence(intent: TravelIntent) -> float:
    """Simple confidence score 0–1 based on fields extracted."""
    score = 0.0
    if intent.destination and intent.destination != "Unknown":
        score += 0.4
    if intent.days != 2:  # non-default means we actually parsed it
        score += 0.2
    if intent.budget != 5000.0:
        score += 0.2
    if intent.preferences:
        score += 0.1
    if intent.source != "Unknown":
        score += 0.1
    return round(score, 2)


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def extract_intent(prompt: str) -> TravelIntent:
    """
    Parse a free-text travel prompt and return a structured TravelIntent.

    Example:
        extract_intent("Plan a 2-day trip to Munnar under ₹5000")
        → TravelIntent(destination='Munnar', days=2, budget=5000.0, ...)
    """
    intent = TravelIntent(raw_prompt=prompt)
    intent.destination = _extract_destination(prompt)
    intent.days = _extract_days(prompt)
    intent.budget = _extract_budget(prompt)
    intent.preferences = _extract_preferences(prompt)
    intent.source = _extract_source(prompt)
    intent.confidence = _compute_confidence(intent)
    return intent
