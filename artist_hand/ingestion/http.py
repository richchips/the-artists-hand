"""A small, polite HTTP client restricted to an allow-list of hosts."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

USER_AGENT = "the-artists-hand/0.1.0.dev0 (+https://github.com/richchips/the-artists-hand)"


class FetchError(RuntimeError):
    """Raised when a resource cannot be retrieved. Never replaced by invented data."""


class Fetcher:
    """Sequential fetcher with a minimum interval between requests and bounded retries."""

    def __init__(
        self,
        allowed_hosts: frozenset[str],
        *,
        min_interval_s: float = 0.2,
        retries: int = 3,
        timeout_s: float = 90.0,
    ) -> None:
        self.allowed_hosts = allowed_hosts
        self.min_interval_s = min_interval_s
        self.retries = retries
        self.timeout_s = timeout_s
        self._last = 0.0

    def get(self, url: str, headers: dict[str, str] | None = None) -> bytes:
        host = urlparse(url).hostname or ""
        if urlparse(url).scheme != "https" or host not in self.allowed_hosts:
            raise FetchError(f"refusing to fetch from host outside the allow-list: {url}")
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
        last_error: Exception | None = None
        for attempt in range(self.retries):
            wait = self.min_interval_s - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                    final_host = urlparse(response.geturl()).hostname or ""
                    if final_host not in self.allowed_hosts:
                        raise FetchError(f"redirected outside the allow-list: {response.geturl()}")
                    # A server may ignore a Range request for image metadata.
                    requested = (headers or {}).get("Range", "")
                    if match := re.fullmatch(r"bytes=0-(\d+)", requested):
                        return response.read(int(match[1]) + 1)
                    return response.read()
            except urllib.error.HTTPError as error:
                last_error = error
                if error.code not in (429, 500, 502, 503, 504):
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                last_error = error
            time.sleep(1.5 * (attempt + 1))
        raise FetchError(f"could not fetch {url}: {last_error}")

    def get_json(self, url: str, headers: dict[str, str] | None = None) -> dict:
        return json.loads(self.get(url, headers).decode("utf-8"))
