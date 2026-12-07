import json
import logging
from typing import Dict, List, Tuple

from openai import OpenAI

from config import settings
from schemas import VALID_CATEGORIES

logger = logging.getLogger(__name__)

KEYWORD_RULES: Dict[str, Tuple[str, ...]] = {
    "Income": (
        "payroll",
        "salary",
        "direct deposit",
        "freelance",
        "consulting",
        "payout",
        "retainer",
        "dividend",
        "interest earned",
        "bonus",
        "reimbursement",
        "refund",
    ),
    "Food": (
        "grocery",
        "groceries",
        "trader joe",
        "whole foods",
        "starbucks",
        "coffee",
        "chipotle",
        "sweetgreen",
        "panera",
        "ramen",
        "restaurant",
        "dining",
        "nobu",
        "cafe",
        "bakery",
        "pizza",
        "burger",
        "lunch",
        "dinner",
        "breakfast",
        "doordash",
        "ubereats",
        "grubhub",
        "kroger",
        "safeway",
        "aldi",
    ),
    "Shopping": (
        "amazon",
        "target",
        "apple store",
        "macbook",
        "uniqlo",
        "walmart",
        "best buy",
        "costco",
        "ikea",
        "nordstrom",
        "nike",
        "apparel",
        "jacket",
        "clothing",
        "electronics",
        "supply",
        "supplies",
        "mall",
        "shopify",
        "etsy",
    ),
    "Transportation": (
        "metro",
        "transit",
        "uber",
        "lyft",
        "taxi",
        "gas",
        "shell",
        "chevron",
        "exxon",
        "bp ",
        "fuel",
        "parking",
        "toll",
        "flight",
        "airline",
        "delta",
        "united",
        "amtrak",
        "train",
        "shuttle",
        "bus",
        "car wash",
    ),
    "Bills & Utilities": (
        "electric",
        "power",
        "water",
        "gas bill",
        "internet",
        "fiber",
        "comcast",
        "verizon",
        "at&t",
        "t-mobile",
        "wireless",
        "mobile",
        "phone",
        "rent",
        "mortgage",
        "utility",
        "utilities",
        "insurance",
        "trash",
        "sewer",
    ),
    "Entertainment": (
        "spotify",
        "netflix",
        "hulu",
        "disney",
        "amc",
        "imax",
        "movie",
        "cinema",
        "theatre",
        "theater",
        "steam",
        "playstation",
        "xbox",
        "nintendo",
        "game",
        "concert",
        "ticketmaster",
        "audible",
        "youtube",
    ),
    "Healthcare": (
        "pharmacy",
        "cvs",
        "walgreens",
        "rite aid",
        "dental",
        "dentist",
        "clinic",
        "hospital",
        "doctor",
        "medical",
        "health",
        "urgent care",
        "optometry",
        "vision",
        "vitamin",
        "therapy",
        "prescription",
        "copay",
    ),
}


def categorise_rule_based(description: str, tx_type: str) -> str:
    """Classify a transaction deterministically using merchant and keyword rules."""
    if tx_type == "income":
        return "Income"

    desc_lower = f" {description.lower().strip()} "
    for category, keywords in KEYWORD_RULES.items():
        if category == "Income":
            continue
        if any(keyword in desc_lower for keyword in keywords):
            return category

    return "Other"


def _classify_ambiguous_with_openai(descriptions: List[str]) -> Dict[str, str]:
    """Use OpenAI gpt-4o-mini as a fallback to categorise ambiguous descriptions."""
    if not descriptions or not settings.has_valid_openai_key:
        return {}

    unique_descriptions = list(dict.fromkeys(descriptions))
    allowed = [c for c in VALID_CATEGORIES if c != "Income"]

    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        prompt = (
            "Classify each expense transaction description into exactly one of these categories: "
            f"{', '.join(allowed)}.\n"
            "Return ONLY a JSON object mapping each exact input description to its chosen category.\n"
            f"Descriptions: {json.dumps(unique_descriptions)}"
        )
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": "You are a precise financial transaction classifier. Output valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
        )
        raw_content = response.choices[0].message.content or "{}"
        parsed = json.loads(raw_content)
        result: Dict[str, str] = {}
        for desc in unique_descriptions:
            candidate = parsed.get(desc)
            if isinstance(candidate, str) and candidate in allowed:
                result[desc] = candidate
        return result
    except Exception as exc:
        logger.warning("OpenAI categorisation fallback failed, retaining 'Other': %s", exc)
        return {}


def categorise_batch(items: List[Tuple[str, str]]) -> List[str]:
    """
    Categorise a batch of (description, tx_type) pairs.

    Applies fast rule-based matching first and uses OpenAI fallback only for
    ambiguous expenses that initially map to 'Other'.
    """
    categories = [categorise_rule_based(desc, tx_type) for desc, tx_type in items]

    ambiguous_indices = [
        idx for idx, cat in enumerate(categories) if cat == "Other" and items[idx][1] == "expense"
    ]
    if ambiguous_indices and settings.has_valid_openai_key:
        ambiguous_descs = [items[idx][0] for idx in ambiguous_indices]
        ai_mapping = _classify_ambiguous_with_openai(ambiguous_descs)
        for idx in ambiguous_indices:
            desc = items[idx][0]
            if desc in ai_mapping:
                categories[idx] = ai_mapping[desc]

    return categories
