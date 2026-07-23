"""arXiv resolution and full-text fetching.

Two network operations, both taking an injected ``httpx.Client`` so unit
tests never touch the network:

- :func:`search_arxiv_id`: resolve a paper title to an arXiv id via the
  export API's title search, accepting only near-exact title matches.
- :func:`fetch_source`: download the e-print (LaTeX source tarball when
  available, PDF otherwise) for an arXiv id.

Callers are responsible for pacing requests (arXiv asks for ~3 s between
API calls).
"""

from __future__ import annotations

import difflib
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import httpx

from paper_rag.corpus import normalize_title

_API_URL = "https://export.arxiv.org/api/query"
_EPRINT_URL = "https://arxiv.org/e-print/{arxiv_id}"
_PDF_URL = "https://arxiv.org/pdf/{arxiv_id}"
_ATOM = "{http://www.w3.org/2005/Atom}"
_TITLE_MATCH_THRESHOLD = 0.93


@dataclass
class FetchResult:
    arxiv_id: str
    path: Path
    kind: str  # "latex-source" | "pdf"


def _entry_id_to_arxiv_id(entry_id: str) -> str:
    """http://arxiv.org/abs/2405.03096v2 -> 2405.03096"""
    tail = entry_id.rstrip("/").rsplit("/abs/", 1)[-1]
    return tail.rsplit("v", 1)[0] if tail[-1].isdigit() and "v" in tail[5:] else tail


def search_arxiv_id(client: httpx.Client, title: str) -> str | None:
    """Resolve a title to an arXiv id, or None when no close match exists."""
    query = normalize_title(title)
    response = client.get(
        _API_URL,
        params={"search_query": f'ti:"{query}"', "max_results": "5"},
        timeout=30,
    )
    response.raise_for_status()
    root = ET.fromstring(response.text)
    wanted = normalize_title(title)
    for entry in root.findall(f"{_ATOM}entry"):
        found_title = entry.findtext(f"{_ATOM}title") or ""
        score = difflib.SequenceMatcher(
            None, wanted, normalize_title(found_title)
        ).ratio()
        if score >= _TITLE_MATCH_THRESHOLD:
            entry_id = entry.findtext(f"{_ATOM}id") or ""
            return _entry_id_to_arxiv_id(entry_id)
    return None


def fetch_source(client: httpx.Client, arxiv_id: str, dest_dir: Path) -> FetchResult:
    """Download the e-print for ``arxiv_id`` into ``dest_dir``.

    arXiv serves gzipped LaTeX source (or a gzipped tarball) from /e-print
    when the author uploaded source, and a PDF otherwise; some ids only
    ever have PDF. Content sniffing, not headers, decides the kind.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = arxiv_id.replace("/", "_")
    response = client.get(
        _EPRINT_URL.format(arxiv_id=arxiv_id), timeout=60, follow_redirects=True
    )
    response.raise_for_status()
    content = response.content
    if content[:4] == b"%PDF":
        path = dest_dir / f"{safe_name}.pdf"
        path.write_bytes(content)
        return FetchResult(arxiv_id=arxiv_id, path=path, kind="pdf")
    path = dest_dir / f"{safe_name}.tar.gz"
    path.write_bytes(content)
    return FetchResult(arxiv_id=arxiv_id, path=path, kind="latex-source")


def fetch_pdf(client: httpx.Client, arxiv_id: str, dest_dir: Path) -> FetchResult:
    """Download the rendered PDF (fallback when LaTeX source is unusable)."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = arxiv_id.replace("/", "_")
    response = client.get(
        _PDF_URL.format(arxiv_id=arxiv_id), timeout=60, follow_redirects=True
    )
    response.raise_for_status()
    path = dest_dir / f"{safe_name}.pdf"
    path.write_bytes(response.content)
    return FetchResult(arxiv_id=arxiv_id, path=path, kind="pdf")
