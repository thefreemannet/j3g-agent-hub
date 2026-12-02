"""Public web search.

Results are links and snippets from a search page. The hub does not open the
destination site, book, buy, or get past a login wall.
"""

import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, quote, urlencode, urlsplit

import httpx

from app.core.ssrf import validate_outbound_url
from app.providers import SearchError, SearchHit
from app.services.request_text import search_query, subject_words

_SEARCH = "https://lite.duckduckgo.com/lite/"
_LIMIT = 8
_SCAN = 30
_LOGIN = re.compile(r"\b(log[\s-]?in|sign[\s-]?in|sign[\s-]?up|register|onboarding|portal|crm)\b", re.IGNORECASE)
_LISTING = re.compile(r"\b(apartments?|condos?|condominiums?|homes?|houses?|listings?|bedrooms?|for sale)\b", re.IGNORECASE)
_LOGIN_PATH = ("/login", "/signin", "/sign-in", "/signup", "/sign-up", "/register", "/onboarding")


class _LiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hits: list[dict] = []
        self._mode = ""
        self._href = ""
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "a" and values.get("class") == "result-link":
            self._mode = "title"
            self._href = values.get("href", "")
            self._buf = []
        elif tag == "td" and values.get("class") == "result-snippet":
            self._mode = "snippet"
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if self._mode == "title" and tag == "a":
            title = " ".join("".join(self._buf).split())
            url = _result_url(self._href)
            if title and url:
                self.hits.append({"title": title[:300], "url": url, "summary": ""})
            self._mode = ""
        elif self._mode == "snippet" and tag == "td":
            snippet = " ".join("".join(self._buf).split())
            if self.hits and not self.hits[-1]["summary"]:
                self.hits[-1]["summary"] = snippet[:500]
            self._mode = ""

    def handle_data(self, data: str) -> None:
        if self._mode:
            self._buf.append(data)


def _result_url(href: str) -> str:
    raw = (href or "").strip()
    if raw.startswith("//"):
        raw = "https:" + raw
    if not raw:
        return ""
    parts = urlsplit(raw)
    target = parse_qs(parts.query).get("uddg", [""])[0]
    url = target or raw
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or not host:
        return ""
    if "ad_domain=" in url or "/y.js" in url or host.endswith("duckduckgo.com"):
        return ""
    return url


def parse_duckduckgo_lite(html: str) -> list[SearchHit]:
    parser = _LiteParser()
    parser.feed(html or "")
    hits: list[SearchHit] = []
    seen: set[str] = set()
    for item in parser.hits:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        hits.append(
            SearchHit(
                title=item["title"],
                summary=item["summary"] or item["title"],
                url=item["url"],
                source="web",
                published_at=None,
                metadata={"live": True},
            )
        )
        if len(hits) >= _SCAN:
            break
    return hits


def keep_result(title: str, summary: str, url: str, query: str) -> bool:
    """Drop login pages, and pages that do not share the request.

    A home request must look like a listing. Any other request must share
    one distinctive word, or two when the request has several.
    """
    path = urlsplit(url).path.lower()
    if any(piece in path for piece in _LOGIN_PATH):
        return False
    title_text = title or ""
    if _LOGIN.search(title_text):
        return False
    if "agent hub" in title_text.lower() and not _LISTING.search(title_text):
        return False
    blob = f"{title_text} {summary}"
    looking_for_home = _LISTING.search(query or "")
    if looking_for_home:
        return bool(_LISTING.search(blob))
    words = subject_words(query)
    if not words:
        return True
    found = sum(1 for word in words if word in blob.lower())
    need = 1 if len(words) <= 2 else 2
    return found >= need


def _place_slug(place: str) -> str:
    return "-".join(place.strip().split())


def _month_day_year(iso_date: str) -> str:
    year, month, day = iso_date.split("-")
    return f"{month}/{day}/{year}"


def hotel_links(destination: str, depart: str = "", return_on: str = "") -> list[SearchHit]:
    destination = (destination or "").strip()
    depart = (depart or "").strip()
    return_on = (return_on or "").strip()
    if not destination:
        return []
    if depart and return_on:
        question = f"Hotels in {destination} from {depart} to {return_on}"
    elif depart:
        question = f"Hotels in {destination} on {depart}"
    else:
        question = f"Hotels in {destination}"
    return [
        SearchHit(
            title=question,
            summary="Opens this stay and these dates. The agent does not book.",
            url="https://www.google.com/travel/hotels?q=" + quote(question),
            source="web",
            published_at=None,
            metadata={"live": True, "trip": True},
        )
    ]


def trip_links(origin: str, destination: str, depart: str = "", return_on: str = "") -> list[SearchHit]:
    """Links that open this route and these dates, not a generic homepage."""
    origin = (origin or "").strip()
    destination = (destination or "").strip()
    depart = (depart or "").strip()
    return_on = (return_on or "").strip()
    if not origin or not destination:
        return []
    if depart and return_on:
        question = f"Flights from {origin} to {destination} on {depart} through {return_on}"
        kayak = f"https://www.kayak.com/flights/{_place_slug(origin)}-{_place_slug(destination)}/{depart}/{return_on}"
        expedia_query = {
            "trip": "roundtrip",
            "leg1": f"from:{origin},to:{destination},departure:{_month_day_year(depart)}TANYT",
            "leg2": f"from:{destination},to:{origin},departure:{_month_day_year(return_on)}TANYT",
            "passengers": "adults:1",
            "mode": "search",
        }
    elif depart:
        question = f"One way flights from {origin} to {destination} on {depart}"
        kayak = f"https://www.kayak.com/flights/{_place_slug(origin)}-{_place_slug(destination)}/{depart}"
        expedia_query = {
            "trip": "oneway",
            "leg1": f"from:{origin},to:{destination},departure:{_month_day_year(depart)}TANYT",
            "passengers": "adults:1",
            "mode": "search",
        }
    else:
        question = f"Flights from {origin} to {destination}"
        kayak = f"https://www.kayak.com/flights/{_place_slug(origin)}-{_place_slug(destination)}"
        expedia_query = None
    google = "https://www.google.com/travel/flights?q=" + quote(question)
    rows = [
        (question, "Opens this route and these dates on Google Flights. The agent does not book.", google),
        (f"Kayak: {origin} to {destination}", "Opens this route and these dates on Kayak. The agent does not book.", kayak),
    ]
    if expedia_query is not None:
        rows.append(
            (
                f"Expedia: {origin} to {destination}",
                "Opens this route and these dates on Expedia. The agent does not book.",
                "https://www.expedia.com/Flights-Search?" + urlencode(expedia_query),
            )
        )
    hits = []
    for title, summary, url in rows:
        hits.append(
            SearchHit(
                title=title,
                summary=summary,
                url=url,
                source="web",
                published_at=None,
                metadata={"live": True, "trip": True},
            )
        )
    return hits


class WebSearchSource:
    name = "web"

    def search(self, agent_type: str, query: str) -> list[SearchHit]:
        del agent_type
        text = search_query(query)
        if not text:
            raise SearchError("Write what to look for before searching.")
        if "force-source-failure" in text.lower():
            raise SearchError("The search source was asked to fail.")
        url = _SEARCH + "?" + urlencode({"q": text[:400]})
        validate_outbound_url(url)
        with httpx.Client(timeout=20, follow_redirects=False, headers={"User-Agent": "Mozilla/5.0"}) as client:
            response = client.get(url)
        if response.status_code >= 400:
            raise SearchError(f"Web search failed with status {response.status_code}.")
        hits = [
            hit
            for hit in parse_duckduckgo_lite(response.text)
            if keep_result(hit.title, hit.summary, hit.url, text)
        ][:_LIMIT]
        if not hits:
            raise SearchError("Web search returned no apartment, flight, or other pages for that request.")
        return hits
