"""Unit tests for arXiv resolution and fetching, all network-free via
httpx.MockTransport. Live-network coverage lives in the integration-marked
tests at the bottom."""

from pathlib import Path

import httpx
import pytest

from paper_rag.arxiv_client import fetch_source, search_arxiv_id

ATOM_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2405.03096v2</id>
    <title>Exact sampling of spanning trees via fast-forwarded random walks</title>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/9999.99999v1</id>
    <title>A completely unrelated paper about neural networks</title>
  </entry>
</feed>
"""


def _client(handler) -> httpx.Client:  # type: ignore[no-untyped-def]
    return httpx.Client(transport=httpx.MockTransport(handler))


class TestSearchArxivId:
    def test_resolves_near_exact_title(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            assert "search_query" in str(request.url)
            return httpx.Response(200, text=ATOM_FEED)

        with _client(handler) as client:
            found = search_arxiv_id(
                client, "Exact Sampling of Spanning Trees via Fast-Forwarded Random Walks"
            )
        assert found == "2405.03096"

    def test_rejects_weak_matches(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=ATOM_FEED)

        with _client(handler) as client:
            assert search_arxiv_id(client, "Spectral graph theory") is None

    def test_raises_on_http_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(503)

        with _client(handler) as client:
            with pytest.raises(httpx.HTTPStatusError):
                search_arxiv_id(client, "anything")


class TestFetchSource:
    def test_sniffs_pdf_content(self, tmp_path: Path) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, content=b"%PDF-1.5 fake")

        with _client(handler) as client:
            result = fetch_source(client, "math/0001057", tmp_path)
        assert result.kind == "pdf"
        assert result.path == tmp_path / "math_0001057.pdf"
        assert result.path.read_bytes().startswith(b"%PDF")

    def test_sniffs_gzip_as_latex_source(self, tmp_path: Path) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, content=b"\x1f\x8b\x08 fake gzip")

        with _client(handler) as client:
            result = fetch_source(client, "2405.03096", tmp_path)
        assert result.kind == "latex-source"
        assert result.path == tmp_path / "2405.03096.tar.gz"


@pytest.mark.integration
class TestLiveArxiv:
    def test_resolve_and_fetch_known_paper(self, tmp_path: Path) -> None:
        with httpx.Client() as client:
            found = search_arxiv_id(
                client, "Exact sampling of spanning trees via fast-forwarded random walks"
            )
            assert found == "2405.03096"
            result = fetch_source(client, found, tmp_path)
        assert result.path.exists()
        assert result.path.stat().st_size > 10_000
