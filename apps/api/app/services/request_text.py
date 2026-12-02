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
    r"\b(?:under|below|less than|cheaper than|at most|maximum|max)\s+\$?(\d{1,7}(?:\.\d{1,2})?)\b",
    re.IGNORECASE,
)
_MIN_NUMBER = re.compile(
    r"\b(?:over|above|more than|at least|minimum|min)\s+\$?(\d{1,7}(?:\.\d{1,2})?)\b",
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


_PLACEHOLDER = re.compile(r"\[[^\]]+\]|enter city|zip code|search radius", re.IGNORECASE)
_COUNT = re.compile(r"(bedrooms?|bathrooms?)\b(?:[^0-9\n]{0,40})(\d+)", re.IGNORECASE)


def city_gap(task: str) -> str:
    """A long home brief with no real city would search the wrong place.

    A short sentence is used as written, so “apartment in Tampa” is enough.
    A placeholder such as [ENTER CITY…] is not a place.
    """
    text = (task or "").strip()
    if not text or _short_request(text):
        return ""
    lowered = text.lower()
    home = (
        "apartment" in lowered
        or "condo" in lowered
        or "condominium" in lowered
        or "house" in lowered
        or re.search(r"\bhomes?\b", lowered)
    )
    if not home:
        return ""
    place = re.search(r"location\s*[:|]\s*([^\n|]+)", text, re.IGNORECASE)
    if place:
        value = place.group(1).strip(" *|")
        if value and not _PLACEHOLDER.search(value):
            return ""
    return "Enter a city in the request. A placeholder such as [ENTER CITY…] is not a place."


def subject_words(query: str) -> list[str]:
    """Words that a saved page should share with the request."""
    skip = _STOP | _PRICE_WORDS | {"page", "https", "www", "through"}
    words = []
    for word in re.findall(r"[a-z][a-z'-]{3,}", (query or "").lower()):
        if word in skip or word in words:
            continue
        words.append(word)
    return words[:8]


def search_query(task: str, filters: dict | None = None) -> str:
    """Turn the saved request into the words that should be looked up.

    A short sentence is used as written. A long brief often starts with the
    template name, which searches for the product instead of apartments or
    flights. The lookup uses the subject and the counts, not that title.
    Origin, destination, and dates replace that sentence for a trip.
    """
    chosen = filters or {}
    origin = str(chosen.get("origin") or "").strip()
    destination = str(chosen.get("destination") or "").strip()
    depart = str(chosen.get("depart_on") or "").strip()
    back = str(chosen.get("return_on") or "").strip()
    if origin and destination:
        text = f"flights from {origin} to {destination}"
        if depart and back:
            text += f" on {depart} through {back}"
        elif depart:
            text += f" on {depart}"
        return text[:400]
    text = (task or "").strip()
    if not text or _short_request(text):
        return text[:400]
    lowered = text.lower()
    parts: list[str] = []
    dwellings = []
    if "apartment" in lowered:
        dwellings.append("apartments")
    if "condo" in lowered or "condominium" in lowered:
        dwellings.append("condominiums")
    if "house" in lowered or re.search(r"\bhomes?\b", lowered):
        dwellings.append("homes")
    if dwellings:
        parts.append(" ".join(dwellings) + " for sale")
    elif "flight" in lowered:
        parts.append("flights")
    for kind, count in _COUNT.findall(text):
        label = "bedroom" if kind.lower().startswith("bed") else "bathroom"
        piece = f"{int(count)} {label}"
        if piece not in parts:
            parts.append(piece)
    place = re.search(r"location\s*[:|]\s*([^\n|]+)", text, re.IGNORECASE)
    if place:
        value = place.group(1).strip(" *|")
        if value and not _PLACEHOLDER.search(value):
            parts.append(value)
    if not parts:
        return text[:400]
    return " ".join(parts)[:400]


def _short_request(text: str) -> bool:
    """A single sentence can set a price, a route, and required words.

    A multi-line brief is stored as written. Reading it like a sentence turns
    headings and list numbers into a price of 1 and a handful of title words.
    """
    compact = (text or "").strip()
    return bool(compact) and "\n" not in compact and len(compact) <= 280


def interpret(task: str, filters: dict | None) -> dict:
    """Merge an explicit filter set with numbers and words read from the sentence."""
    criteria = dict(filters or {})
    text = task or ""
    if not _short_request(text):
        return criteria
    lowered = text.lower()
    if "max_price" not in criteria:
        found = _MAX_PRICE.search(lowered)
        if found and _number(found.group(1)) >= 20:
            criteria["max_price"] = _number(found.group(1))
    if "min_annual" not in criteria and "min_price" not in criteria:
        found = _MIN_NUMBER.search(lowered)
        if found:
            amount = _number(found.group(1))
            if amount >= 10000:
                criteria["min_annual"] = amount
            elif amount >= 20:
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
    gap = city_gap(task)
    if gap:
        return gap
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
    if criteria.get("depart_on") and criteria.get("return_on"):
        parts.append(f"departing {criteria['depart_on']} and returning {criteria['return_on']}")
    elif criteria.get("depart_on"):
        parts.append(f"departing {criteria['depart_on']}")
    keywords = criteria.get("keywords") or []
    if keywords:
        parts.append("mentioning " + ", ".join(keywords))
    excluded = criteria.get("exclude") or []
    if excluded:
        parts.append("skipping " + ", ".join(str(item) for item in excluded))
    if not parts:
        if task and not _short_request(task):
            return "The brief is saved as written. Search looks up the subject in it, such as apartments or flights, and skips the template title."
        return "Any result is kept, because this sentence names no price, route, or specific words."
    return "A result is kept only when it fits: " + "; ".join(parts) + "."
