"""Disk-cached HTTP GET with polite headers and retry.

Self-contained — this tool has no dependency on the histofyi ``providers``
library; the small HTTP client it needs lives here.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

import requests

DEFAULT_CACHE_DIR = Path.home() / ".cache" / "histo_structure_completeness"
USER_AGENT = (
    "histo-structure-completeness/0.1.0 "
    "(https://github.com/drchristhorpe/histo_structure_completeness)"
)
_RETRY_STATUS = {429, 500, 502, 503, 504}


def _cache_path(cache_dir: Path, url: str) -> Path:
    """Derive a cache file path from a URL via SHA256 hash."""
    return cache_dir / hashlib.sha256(url.encode()).hexdigest()


def cached_get(url: str, cache_dir: Path, refresh: bool = False,
               retries: int = 5, backoff: float = 0.5, timeout: float = 30.0) -> str | None:
    """Fetch ``url`` with an on-disk cache, retrying transient errors.

    Returns the response text, or None on a 404 (entry absent). Raises for
    other non-retryable HTTP/network errors after exhausting retries.
    """
    # Caching is best-effort: if the cache dir can't be created (e.g. a
    # locked-down home dir), fall back to fetching without a disk cache.
    cache_ok = True
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        cache_ok = False
    cache_file = _cache_path(cache_dir, url) if cache_ok else None
    if cache_ok and not refresh and cache_file.exists():
        return cache_file.read_text(encoding="utf-8")

    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
            if r.status_code == 404:
                return None
            if r.status_code in _RETRY_STATUS:
                time.sleep(backoff * (2 ** attempt))
                continue
            r.raise_for_status()
            if cache_ok:
                try:
                    cache_file.write_text(r.text, encoding="utf-8")
                except OSError:
                    pass
            return r.text
        except requests.RequestException as e:  # network error — retry
            last_exc = e
            time.sleep(backoff * (2 ** attempt))
    if last_exc is not None:
        raise last_exc
    return None
