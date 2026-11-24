"""Deterministic matching.

Relevance is the percent of supplied criteria that passed. It is not a probability.
A hard failure rejects the row even when other criteria match. Missing numbers are
reported and also reject the row when that filter was requested.
"""

from datetime import datetime, timedelta
from urllib.parse import urlsplit

from app.core.security import as_utc


def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    host = (parts.hostname or "").lower()
    if parts.port and not (
        (parts.scheme == "http" and parts.port == 80) or (parts.scheme == "https" and parts.port == 443)
    ):
        host = f"{host}:{parts.port}"
    path = parts.path.rstrip("/") or "/"
    return f"{parts.scheme.lower()}://{host}{path}"


def _contains(text: str, words: list[str]) -> bool:
    return any(word.lower() in text for word in words if word)


def _check_text(text: str, filters: dict, key: str, matched: list[str], missed: list[str], hard: list[str]) -> None:
    expected = filters.get(key)
    if expected in (None, "", []):
        return
    values = expected if isinstance(expected, list) else [expected]
    if _contains(text, [str(item) for item in values]):
        matched.append(key)
    else:
        missed.append(key)
        hard.append(key)


def _check_number(value, filters: dict, key: str, bound: str, matched, missed, hard) -> None:
    limit = filters.get(key)
    if limit is None:
        return
    if value is None:
        missed.append(key)
        hard.append(key)
        return
    ok = value >= limit if bound == "min" else value <= limit
    if ok:
        matched.append(key)
    else:
        missed.append(key)
        hard.append(key)


def freshness(published_at: datetime | None, now: datetime) -> str:
    published = as_utc(published_at)
    if published is None:
        return "unverified"
    if now - published <= timedelta(days=14):
        return "current"
    return "stale"


def assess(filters: dict, hit: dict, now: datetime) -> dict:
    text = f"{hit.get('title', '')} {hit.get('summary', '')} {hit.get('location', '')}".lower()
    matched: list[str] = []
    missed: list[str] = []
    hard: list[str] = []
    excludes = [str(item) for item in (filters.get("exclude") or [])]
    for word in excludes:
        if word and word.lower() in text:
            hard.append(f"exclude:{word}")
    keywords = [str(item) for item in (filters.get("keywords") or []) if str(item).strip()]
    if keywords:
        missing = [word for word in keywords if word.lower() not in text]
        if not missing:
            matched.append("keywords")
        else:
            missed.append("keywords")
            hard.append("keywords")
    for key in ("employment_type", "arrangement", "location", "region", "product", "origin", "destination"):
        _check_text(text, filters, key, matched, missed, hard)
    bedrooms = filters.get("bedrooms")
    if bedrooms is not None:
        found = hit.get("bedrooms")
        if found is None:
            missed.append("bedrooms")
            hard.append("bedrooms")
        elif found >= bedrooms:
            matched.append("bedrooms")
        else:
            missed.append("bedrooms")
            hard.append("bedrooms")
    _check_number(hit.get("annual_comp"), filters, "min_annual", "min", matched, missed, hard)
    _check_number(hit.get("price"), filters, "min_price", "min", matched, missed, hard)
    _check_number(hit.get("price"), filters, "max_price", "max", matched, missed, hard)
    criteria = len(matched) + len(missed)
    relevance = 0 if criteria == 0 else round(100 * len(matched) / criteria)
    if hard:
        status = "rejected"
    elif criteria == 0 or relevance >= 50:
        status = "match"
    else:
        status = "partial"
    return {
        "matched": matched,
        "missed": missed,
        "rejected_reasons": hard,
        "relevance": relevance,
        "status": status,
        "freshness": freshness(hit.get("published_at"), now),
    }
