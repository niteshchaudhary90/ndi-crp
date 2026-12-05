"""Unit tests for BIPAD API pagination handling."""

from typing import Any

from ml.ingest_bipad import fetch_paginated_endpoint


class _DummyResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self._payload


class _DummySession:
    def __init__(self, pages: dict[str, dict[str, Any]]) -> None:
        self._pages = pages
        self.called_urls: list[str] = []

    def get(self, url: str, timeout: int = 30) -> _DummyResponse:
        self.called_urls.append(url)
        return _DummyResponse(self._pages[url])


def test_fetch_paginated_stops_on_empty_results() -> None:
    """Verify pagination stops when BIPAD returns empty results despite non-null `next`."""
    pages = {
        "https://example.test/api/?offset=0": {
            "count": 9223372036854775807,
            "next": "https://example.test/api/?offset=200",
            "results": [{"id": 1}, {"id": 2}],
        },
        "https://example.test/api/?offset=200": {
            "count": 9223372036854775807,
            "next": "https://example.test/api/?offset=400",
            "results": [],
        },
    }
    session = _DummySession(pages)
    records, pages_fetched = fetch_paginated_endpoint(session, "https://example.test/api/?offset=0")
    assert records == [{"id": 1}, {"id": 2}]
    assert pages_fetched == 1
    assert len(session.called_urls) == 2
