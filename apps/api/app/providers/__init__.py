import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from xml.etree import ElementTree

from app.core.errors import AppError
from app.core.http_guard import guarded_get
from app.providers.demo_rows import DEMO_ROWS
from app.services.matching import normalize_url
from app.services.request_text import interpret

FIXED = datetime(2026, 11, 20, 15, 0, tzinfo=timezone.utc)
OLD = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


@dataclass
class SearchHit:
    title: str
    summary: str
    url: str
    source: str
    published_at: datetime | None = None
    metadata: dict = field(default_factory=dict)

    @property
    def normalized_url(self) -> str:
        return normalize_url(self.url)

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(self.normalized_url.encode("utf-8")).hexdigest()


def _hit(**kwargs) -> SearchHit:
    return SearchHit(**kwargs)


MOCK_CATALOG: dict[str, list[SearchHit]] = {
    "job-hunter": [
        _hit(
            title="Senior platform engineer",
            summary="Remote full-time role for a senior platform engineer. Annual compensation 160000.",
            url="https://example.com/jobs/platform-engineer",
            source="mock",
            published_at=FIXED,
            metadata={"annual_comp": 160000, "employment_type": "full-time", "arrangement": "remote", "location": "remote"},
        ),
        _hit(
            title="Platform engineer intern",
            summary="Summer intern program for platform engineering.",
            url="https://example.com/jobs/platform-intern",
            source="mock",
            published_at=FIXED,
            metadata={"annual_comp": 40000, "employment_type": "intern", "arrangement": "remote", "location": "remote"},
        ),
        _hit(
            title="Retail associate",
            summary="On-site hourly retail work.",
            url="https://example.com/jobs/retail",
            source="mock",
            published_at=OLD,
            metadata={"annual_comp": 32000, "employment_type": "full-time", "arrangement": "on-site", "location": "austin"},
        ),
    ],
    "real-estate": [
        _hit(
            title="3 bedroom house in Austin",
            summary="House with a yard in Austin. Asking price 450000.",
            url="https://example.com/homes/austin-3br",
            source="mock",
            published_at=FIXED,
            metadata={"price": 450000, "bedrooms": 3, "region": "austin"},
        ),
        _hit(
            title="Studio downtown",
            summary="Small studio in Austin for 900000.",
            url="https://example.com/homes/studio",
            source="mock",
            published_at=OLD,
            metadata={"price": 900000, "bedrooms": 0, "region": "austin"},
        ),
    ],
    "shopping": [
        _hit(
            title="Acme Model X headphones",
            summary="Acme Model X headphones in stock for 120.",
            url="https://example.com/shop/acme-model-x",
            source="mock",
            published_at=FIXED,
            metadata={"price": 120, "product": "acme model x"},
        ),
        _hit(
            title="Acme Model X headphones deluxe",
            summary="Deluxe bundle priced at 400.",
            url="https://example.com/shop/acme-deluxe",
            source="mock",
            published_at=FIXED,
            metadata={"price": 400, "product": "acme model x"},
        ),
    ],
    "research-monitor": [
        _hit(
            title="Agents in production",
            summary="A report on multi-agent monitoring and evaluation.",
            url="https://example.com/research/agents-2026#section",
            source="mock",
            published_at=FIXED,
            metadata={},
        ),
        _hit(
            title="Unrelated sports recap",
            summary="Last night's match report.",
            url="https://example.com/sports/recap",
            source="mock",
            published_at=OLD,
            metadata={},
        ),
    ],
    "travel-watch": [
        _hit(
            title="Austin to Denver flight",
            summary="Austin to Denver economy fare at 180.",
            url="https://example.com/travel/aus-den",
            source="mock",
            published_at=FIXED,
            metadata={"price": 180, "origin": "austin", "destination": "denver"},
        )
    ],
    "custom-research": [
        _hit(
            title="Lab notes on agent budgets",
            summary="Notes covering agent budgets and quotas.",
            url="https://example.com/notes/budgets",
            source="mock",
            published_at=FIXED,
            metadata={},
        )
    ],
}


class SearchError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__("source_failed", message, 502)


class MockSearchSource:
    name = "mock"

    def search(self, agent_type: str, query: str) -> list[SearchHit]:
        if "force-source-failure" in (query or "").lower():
            raise SearchError("The mock source was asked to fail.")
        hits = MOCK_CATALOG.get(agent_type)
        if hits is None:
            hits = _demo_hits(agent_type)
        found = list(hits)
        request_hit = _request_hit(agent_type, query)
        if request_hit is not None:
            found.append(request_hit)
        if not found:
            raise SearchError("This template has no search source yet.")
        return found


def _request_hit(agent_type: str, query: str) -> SearchHit | None:
    text = (query or "").strip()
    if not text:
        return None
    criteria = interpret(text, {})
    metadata = {"demo": True, "from_request": True}
    details = [f"Demo fixture for this request, not a live listing."]
    if criteria.get("origin") and criteria.get("destination"):
        details.append(f"Route {criteria['origin']} to {criteria['destination']}.")
        metadata["origin"] = criteria["origin"]
        metadata["destination"] = criteria["destination"]
    if criteria.get("max_price") is not None:
        price = max(1, int(float(criteria["max_price"]) * 0.8))
        metadata["price"] = price
        details.append(f"Sample price {price}.")
    elif criteria.get("min_price") is not None:
        price = int(float(criteria["min_price"]))
        metadata["price"] = price
        details.append(f"Sample price {price}.")
    if criteria.get("min_annual") is not None:
        metadata["annual_comp"] = criteria["min_annual"]
        details.append(f"Sample pay {criteria['min_annual']}.")
    digest = hashlib.sha256(f"{agent_type}:{text.lower()}".encode("utf-8")).hexdigest()[:16]
    return _hit(
        title=text[:120],
        summary=" ".join(details),
        url=f"https://example.com/demo/request/{digest}",
        source="mock",
        published_at=FIXED,
        metadata=metadata,
    )


def _demo_hits(agent_type: str) -> list[SearchHit]:
    rows = DEMO_ROWS.get(agent_type) or []
    hits = []
    for index, (title, summary) in enumerate(rows, start=1):
        hits.append(
            _hit(
                title=title,
                summary=f"{summary} Demo fixture, not a live listing.",
                url=f"https://example.com/demo/{agent_type}/{index}",
                source="mock",
                published_at=FIXED,
                metadata={"demo": True},
            )
        )
    return hits


def parse_rss(xml_text: str, source_name: str = "rss") -> list[SearchHit]:
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise SearchError("The feed XML could not be parsed.") from exc
    hits: list[SearchHit] = []
    for item in root.iter():
        if item.tag.lower().rsplit("}", 1)[-1] not in {"item", "entry"}:
            continue
        title = _child_text(item, "title")
        summary = _child_text(item, "description") or _child_text(item, "summary")
        link = _child_text(item, "link")
        if not link:
            link_el = _child(item, "link")
            link = (link_el.get("href") if link_el is not None else "") or ""
        if not title or not link:
            continue
        hits.append(
            SearchHit(
                title=title,
                summary=summary,
                url=link,
                source=source_name,
                published_at=None,
                metadata={},
            )
        )
    return hits


def _child(node, name: str):
    for child in list(node):
        if child.tag.lower().rsplit("}", 1)[-1] == name:
            return child
    return None


def _child_text(node, name: str) -> str:
    child = _child(node, name)
    return (child.text or "").strip() if child is not None and child.text else ""


class RssSearchSource:
    name = "rss"

    def __init__(self, client=None, resolver=None) -> None:
        self.client = client
        self.resolver = resolver

    def fetch(self, url: str) -> list[SearchHit]:
        response = guarded_get(url, resolver=self.resolver, client=self.client)
        if response.status_code >= 400:
            raise SearchError(f"Feed request failed with status {response.status_code}.")
        return parse_rss(response.text)


def hits_from_metadata(hit: SearchHit) -> dict:
    data = {
        "title": hit.title,
        "summary": hit.summary,
        "url": hit.url,
        "published_at": hit.published_at,
    }
    data.update(hit.metadata)
    return data


def dump_hit(hit: SearchHit) -> str:
    return json.dumps({"title": hit.title, "url": hit.url, "source": hit.source})
