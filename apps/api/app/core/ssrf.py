import ipaddress
import socket
from collections.abc import Callable
from urllib.parse import urljoin, urlparse

from app.core.errors import AppError

Resolver = Callable[[str], list[str]]


def _default_resolver(host: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise AppError("ssrf_blocked", "The host could not be resolved.", 400) from exc
    addresses = []
    for info in infos:
        addresses.append(info[4][0])
    return addresses


def _blocked(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return any(
        [
            ip.is_private,
            ip.is_loopback,
            ip.is_link_local,
            ip.is_reserved,
            ip.is_multicast,
            ip.is_unspecified,
        ]
    )


def validate_outbound_url(
    url: str,
    *,
    allow_hosts: set[str] | None = None,
    resolver: Resolver | None = None,
) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise AppError("ssrf_blocked", "Only public http and https URLs are allowed.", 400)
    host = parsed.hostname.lower().rstrip(".")
    allowed = {item.lower().rstrip(".") for item in (allow_hosts or set())}
    if host in allowed:
        return url
    lookup = resolver or _default_resolver
    literal = None
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    addresses = [str(literal)] if literal is not None else lookup(host)
    if not addresses:
        raise AppError("ssrf_blocked", "The host could not be resolved.", 400)
    for address in addresses:
        if _blocked(address):
            raise AppError("ssrf_blocked", "That address is not allowed.", 400)
    return url


def next_redirect(current: str, location: str) -> str:
    return urljoin(current, location)
