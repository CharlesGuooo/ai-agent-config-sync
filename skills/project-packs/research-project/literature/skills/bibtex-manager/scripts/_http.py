#!/usr/bin/env python3
"""The one network layer for the bibtex-manager scripts. Standard library only.

Every request in this skill goes through :func:`get`, for three reasons:

- the scripts need no third-party package;
- an HTTP status, including 404, 429 and 5xx, comes back as a :class:`Response`
  to inspect, while a request that never produced a status (DNS failure,
  refused connection, TLS error, timeout) raises :class:`TransportError`.
  "The registry says this DOI does not exist" and "we could not ask the
  registry" lead to opposite verdicts, so they must never look alike;
- tests replace :func:`_open` or :func:`get` and never touch the network.

Error messages never include the URL: several of these APIs take a key in the
query string, so a URL can be a credential.
"""

from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

USER_AGENT = "bibtex-manager/3.0 (literature skill; Python urllib)"

#: A citation record is a few kilobytes. Anything this large is not one.
MAX_BYTES = 8 * 1024 * 1024


class TransportError(Exception):
    """The request never produced an HTTP status."""


@dataclass
class Response:
    status_code: int
    headers: Dict[str, str] = field(default_factory=dict)
    content: bytes = b""
    url: str = ""

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.text)

    def header(self, name: str, default: Optional[str] = None) -> Optional[str]:
        """Case-insensitive header lookup."""
        wanted = name.lower()
        for key, value in self.headers.items():
            if key.lower() == wanted:
                return value
        return default


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Hand a 3xx back to the caller instead of following it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


def _open(request: urllib.request.Request, timeout: float, allow_redirects: bool) -> Response:
    opener = (
        urllib.request.build_opener()
        if allow_redirects
        else urllib.request.build_opener(_NoRedirect)
    )
    with opener.open(request, timeout=timeout) as raw:
        body = raw.read(MAX_BYTES + 1)
        return Response(raw.status, dict(raw.headers.items()), body[:MAX_BYTES], raw.geturl())


def get(
    url: str,
    *,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: float = 10.0,
    allow_redirects: bool = True,
) -> Response:
    """GET `url`. Statuses come back; transport failures raise TransportError."""
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        return _open(request, timeout, allow_redirects)
    except urllib.error.HTTPError as error:
        # 4xx, 5xx, and 3xx when redirects are not followed.
        try:
            body = error.read(MAX_BYTES) if error.fp is not None else b""
        except (OSError, http.client.HTTPException):
            body = b""
        error_headers = dict(error.headers.items()) if error.headers is not None else {}
        return Response(error.code, error_headers, body or b"", url)
    except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
        # Includes socket.timeout / TimeoutError, which are OSError subclasses.
        raise TransportError(type(error).__name__) from None
