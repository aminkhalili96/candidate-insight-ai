"""Utilities for retrieving and proxying LinkedIn profile photos."""

from __future__ import annotations

import base64
import os
from functools import lru_cache
from typing import Tuple
from urllib.parse import quote_plus, urlparse

try:
    import cloudscraper
except ImportError:  # pragma: no cover - optional dependency
    cloudscraper = None

from config import use_profile_photo_proxy

ALLOWED_IMAGE_HOSTS = {
    "media.licdn.com",
    "media.licdn.cn",
}


_SCRAPER: cloudscraper.CloudScraper | None = None


def _get_scraper() -> "cloudscraper.CloudScraper":
    if cloudscraper is None:
        raise RuntimeError(
            "cloudscraper is not installed. Install it with 'pip install cloudscraper' "
            "to enable profile photo fetching."
        )

    global _SCRAPER
    if _SCRAPER is None:
        _SCRAPER = cloudscraper.create_scraper(
            browser={"browser": "firefox", "platform": "darwin", "mobile": False}
        )
    return _SCRAPER


def build_photo_src(raw_url: str | None, display_name: str | None) -> str:
    """Return the image src the frontend should use.

    If the raw URL is already a data URI we return it directly. Otherwise we
    proxy the request through the `/profile-photo` endpoint so LinkedIn CDN
    restrictions don't block the browser.
    """

    if raw_url and raw_url.startswith("data:"):
        return raw_url

    if raw_url:
        should_proxy = use_profile_photo_proxy()
        can_proxy = cloudscraper is not None
        if should_proxy and can_proxy:
            token = base64.urlsafe_b64encode(raw_url.encode("utf-8")).decode("ascii")
            safe_name = quote_plus((display_name or "Profile").strip())
            return f"/profile-photo?token={token}&name={safe_name}"

        if should_proxy and not can_proxy:
            # We want a proxy but the dependency is missing, so fall back to direct URL.
            # This keeps Cursor/local mock workflows working even without cloudscraper installed.
            pass

        return raw_url

    return generate_placeholder_data_uri(display_name)


def fetch_photo_content(raw_url: str) -> Tuple[str, bytes]:
    """Fetch the remote image and return (content_type, bytes)."""

    parsed = urlparse(raw_url)
    if parsed.hostname not in ALLOWED_IMAGE_HOSTS:
        raise ValueError("Unsupported image host")

    return _download_with_cache(raw_url)


@lru_cache(maxsize=64)
def _download_with_cache(raw_url: str) -> Tuple[str, bytes]:
    scraper = _get_scraper()
    response = scraper.get(
        raw_url,
        timeout=float(os.getenv("PROFILE_PHOTO_TIMEOUT", "20")),
    )
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "image/jpeg")
    if not content_type.startswith("image/"):
        content_type = "image/jpeg"
    return content_type, response.content


def generate_placeholder_data_uri(display_name: str | None) -> str:
    encoded = base64.b64encode(_build_placeholder_svg(display_name)).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def placeholder_svg_bytes(display_name: str | None) -> bytes:
    return _build_placeholder_svg(display_name)


def _build_placeholder_svg(display_name: str | None) -> bytes:
    name = (display_name or "Profile").strip() or "Profile"
    initials = "".join(part[0].upper() for part in name.split()[:2]) or "P"
    svg = f"""
    <svg xmlns='http://www.w3.org/2000/svg' width='400' height='400'>
        <defs>
            <linearGradient id='grad' x1='0' y1='0' x2='1' y2='1'>
                <stop offset='0%' stop-color='#2563eb'/>
                <stop offset='100%' stop-color='#9333ea'/>
            </linearGradient>
        </defs>
        <circle cx='200' cy='200' r='200' fill='url(#grad)' />
        <text x='50%' y='45%' fill='#fff' font-size='96' font-family='Helvetica, Arial, sans-serif'
              text-anchor='middle'>{initials}</text>
        <text x='50%' y='65%' fill='rgba(255,255,255,0.85)' font-size='32'
              font-family='Helvetica, Arial, sans-serif' text-anchor='middle'>{name}</text>
    </svg>
    """.strip()
    return svg.encode("utf-8")
