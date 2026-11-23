import httpx

from app.core.errors import AppError
from app.core.ssrf import Resolver, next_redirect, validate_outbound_url

MAX_BYTES = 1_000_000


def guarded_get(
    url: str,
    *,
    allow_hosts: set[str] | None = None,
    resolver: Resolver | None = None,
    client: httpx.Client | None = None,
    timeout: float = 10,
) -> httpx.Response:
    current = validate_outbound_url(url, allow_hosts=allow_hosts, resolver=resolver)
    http = client or httpx.Client(timeout=timeout, follow_redirects=False)
    owns_client = client is None
    try:
        for _ in range(3):
            response = http.get(current)
            if response.status_code in {301, 302, 303, 307, 308}:
                location = response.headers.get("location")
                if not location:
                    break
                current = validate_outbound_url(
                    next_redirect(current, location),
                    allow_hosts=allow_hosts,
                    resolver=resolver,
                )
                continue
            if len(response.content) > MAX_BYTES:
                raise AppError("response_too_large", "The response is too large.", 400)
            return response
        raise AppError("ssrf_blocked", "Too many redirects.", 400)
    finally:
        if owns_client:
            http.close()
