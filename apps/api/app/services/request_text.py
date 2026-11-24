"""Read a plain-language request into criteria the matcher can apply."""

import re

_STOP = {
    "a",
    "an",
    "and",
    "at",
    "by",
    "for",
    "from",
    "in",
    "into",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "our",
    "please",
    "that",
    "the",
    "this",
    "to",
    "we",
    "with",
}
_PRICE_WORDS = {"under", "below", "over", "above", "less", "more", "than", "least", "most", "max", "maximum", "min", "minimum", "price", "priced", "cost", "costs", "cheaper"}
_MAX_PRICE = re.compile(
    r"(?:under|below|less than|cheaper than|at most|max(?:imum)?)\s*\$?\s*(\d{1,7}(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_MIN_NUMBER = re.compile(
    r"(?:over|above|more than|at least|min(?:imum)?)\s*\$?\s*(\d{1,7}(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_ROUTE = re.compile(
    r"\bfrom\s+([a-z]+(?:\s+[a-z]+){0,3})\s+to\s+([a-z]+(?:\s+[a-z]+){0,3})",
    re.IGNORECASE,
)


def _number(raw: str) -> int | float:
    value = float(raw)
    return int(value) if value.is_integer() else value


def _place(value: str) -> str:
    parts = value.lower().split()
    while parts and parts[-1] in _PRICE_WORDS:
        parts.pop()
    return " ".join(parts)


def interpret(task: str, filters: dict | None) -> dict:
    """Merge an explicit filter set with numbers and words read from the sentence."""
    criteria = dict(filters or {})
    text = task or ""
    lowered = text.lower()
    if "max_price" not in criteria:
        found = _MAX_PRICE.search(lowered)
        if found:
            criteria["max_price"] = _number(found.group(1))
    if "min_annual" not in criteria and "min_price" not in criteria:
        found = _MIN_NUMBER.search(lowered)
        if found:
            amount = _number(found.group(1))
            if amount >= 10000:
                criteria["min_annual"] = amount
            else:
                criteria["min_price"] = amount
    route = _ROUTE.search(lowered)
    if route:
        origin = _place(route.group(1))
        destination = _place(route.group(2))
        if origin and "origin" not in criteria:
            criteria["origin"] = origin
        if destination and "destination" not in criteria:
            criteria["destination"] = destination
    if not criteria.get("keywords"):
        words = []
        for word in re.findall(r"[a-z][a-z'-]{2,}", lowered):
            if word in _STOP or word in _PRICE_WORDS or word in words:
                continue
            words.append(word)
        if words:
            criteria["keywords"] = words[:8]
    return criteria


def understood(task: str, filters: dict | None) -> str:
    criteria = interpret(task, filters)
    parts = []
    if criteria.get("max_price") is not None:
        parts.append(f"price at most {criteria['max_price']}")
    if criteria.get("min_price") is not None:
        parts.append(f"price at least {criteria['min_price']}")
    if criteria.get("min_annual") is not None:
        parts.append(f"pay at least {criteria['min_annual']}")
    if criteria.get("origin") and criteria.get("destination"):
        parts.append(f"from {criteria['origin']} to {criteria['destination']}")
    elif criteria.get("origin"):
        parts.append(f"from {criteria['origin']}")
    elif criteria.get("destination"):
        parts.append(f"to {criteria['destination']}")
    keywords = criteria.get("keywords") or []
    if keywords:
        parts.append("mentioning " + ", ".join(keywords))
    excluded = criteria.get("exclude") or []
    if excluded:
        parts.append("skipping " + ", ".join(str(item) for item in excluded))
    if not parts:
        return "Any demo result is kept, because this sentence names no price, route, or specific words."
    return "A demo result is kept only when it fits: " + "; ".join(parts) + "."
