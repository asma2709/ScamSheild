"""SSRF-safe URL inspection and HTML text extraction for opportunity links."""
from __future__ import annotations

import ipaddress
import logging
import socket
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger("scamshield.url")

MAX_RESPONSE_BYTES = 1_000_000  # 1 MB cap
REQUEST_TIMEOUT_SECONDS = 8.0
MAX_REDIRECTS = 3

_BLOCKED_HOSTS = frozenset({"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"})
_BLOCKED_SUFFIXES = (".local", ".internal", ".localhost", ".localdomain", ".arpa")


class UnsafeURLError(ValueError):
    """Raised when a URL targets an invalid scheme or internal/private network address."""


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    )


def validate_public_url(raw_url: str) -> str:
    """Validate URL scheme and verify DNS resolution does not point to private/internal IPs."""
    url = raw_url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise UnsafeURLError("Only http:// and https:// URLs are allowed.")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise UnsafeURLError("URL must include a valid hostname.")
    if host in _BLOCKED_HOSTS or any(host.endswith(suffix) for suffix in _BLOCKED_SUFFIXES):
        raise UnsafeURLError("Internal or local network hostnames are not permitted.")

    # Direct IP literal check
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        if _is_forbidden_ip(host):
            raise UnsafeURLError("Private, loopback, or reserved IP addresses are not permitted.")
        return url

    # Resolve hostname and reject any private/internal IP
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"Could not resolve hostname '{host}'.") from exc

    if not infos:
        raise UnsafeURLError(f"No network addresses resolved for '{host}'.")

    for info in infos:
        ip_str = info[4][0]
        if _is_forbidden_ip(ip_str):
            raise UnsafeURLError("Target URL resolves to a private or internal network address.")

    return url


async def fetch_and_extract_url(
    raw_url: str,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    """Safely fetch a public opportunity URL (SSRF-checked) and extract visible text."""
    current_url = validate_public_url(raw_url)
    visited: list[str] = []

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=False,
            transport=transport,
            headers={"User-Agent": "ScamShield-AI-Verifier/1.0 (+student-safety-check)"},
        ) as client:
            resp: httpx.Response | None = None
            for _ in range(MAX_REDIRECTS + 1):
                validate_public_url(current_url)
                visited.append(current_url)
                resp = await client.get(current_url)
                if resp.status_code in (301, 302, 303, 307, 308):
                    location = resp.headers.get("location")
                    if not location:
                        break
                    current_url = urljoin(current_url, location)
                    continue
                break

        if resp is None:
            return {"fetched": False, "final_url": current_url, "title": "", "text": "", "links": [], "error": "No HTTP response."}

        if resp.status_code >= 400:
            return {
                "fetched": False,
                "final_url": current_url,
                "status_code": resp.status_code,
                "title": "",
                "text": "",
                "links": [],
                "error": f"Remote page returned HTTP {resp.status_code}.",
            }

        content_type = (resp.headers.get("content-type") or "").lower()
        if "text/html" not in content_type and "text/plain" not in content_type:
            return {
                "fetched": True,
                "final_url": current_url,
                "status_code": resp.status_code,
                "title": "",
                "text": "",
                "links": [],
                "error": f"Unsupported content type ({content_type or 'unknown'}) for text extraction.",
            }

        body = resp.content[:MAX_RESPONSE_BYTES].decode(resp.encoding or "utf-8", errors="replace")
        if "text/plain" in content_type:
            return {
                "fetched": True,
                "final_url": current_url,
                "status_code": resp.status_code,
                "title": "",
                "text": " ".join(body.split())[:8000],
                "links": [],
                "error": None,
            }

        soup = BeautifulSoup(body, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()

        page_title = " ".join((soup.title.string or "").split()) if soup.title and soup.title.string else ""
        meta_desc_tag = soup.find("meta", attrs={"name": "description"})
        meta_desc = " ".join(str(meta_desc_tag.get("content", "")).split()) if meta_desc_tag else ""
        visible_text = " ".join(soup.get_text(" ", strip=True).split())
        combined = "\n".join(p for p in [meta_desc, visible_text] if p)[:8000]
        links = []
        for a in soup.find_all("a", href=True)[:30]:
            href = urljoin(current_url, str(a["href"]).strip())
            if href.startswith(("http://", "https://")):
                links.append(href)

        return {
            "fetched": True,
            "final_url": current_url,
            "status_code": resp.status_code,
            "title": page_title[:200],
            "text": combined,
            "links": list(dict.fromkeys(links)),
            "error": None,
        }
    except UnsafeURLError:
        raise
    except httpx.TimeoutException:
        return {"fetched": False, "final_url": current_url, "title": "", "text": "", "links": [], "error": "Timed out waiting for remote page."}
    except httpx.HTTPError as exc:
        logger.info("URL fetch failed for %s: %s", current_url, type(exc).__name__)
        return {"fetched": False, "final_url": current_url, "title": "", "text": "", "links": [], "error": f"Could not fetch page ({type(exc).__name__})."}
