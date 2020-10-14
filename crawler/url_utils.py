"""URL normalization, fragment stripping, and same-origin filtering helpers."""

from typing import Optional
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse


def normalize_url(raw_url: str, base_url: Optional[str] = None) -> Optional[str]:
    """Resolve relative links, strip fragments, and keep only http/https URLs."""
    cleaned = raw_url.strip()
    if not cleaned:
        return None

    resolved = urljoin(base_url, cleaned) if base_url else cleaned
    defragged, _ = urldefrag(resolved)
    parsed = urlparse(defragged)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None

    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")

    return urlunparse((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        path,
        "",
        parsed.query,
        "",
    ))


def is_same_origin(url_a: str, url_b: str) -> bool:
    """Return True if two URLs share scheme and host:port."""
    pa = urlparse(url_a)
    pb = urlparse(url_b)
    return pa.scheme.lower() == pb.scheme.lower() and pa.netloc.lower() == pb.netloc.lower()
