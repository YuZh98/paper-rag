"""Corpus manifest construction from BibTeX sources.

Parses the citation .bib files, deduplicates entries across files, extracts
arXiv identifiers where the bib data already carries them, and emits the
tracked ``corpus/manifest.json``. Network resolution of missing arXiv ids
lives in :mod:`paper_rag.arxiv_client`.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

import bibtexparser
from bibtexparser.bparser import BibTexParser

_ARXIV_ID_RE = re.compile(
    r"arxiv[:\s/]*((?:[a-z][a-z.-]*/\d{7})|(?:\d{4}\.\d{4,5}))(?:v\d+)?",
    re.IGNORECASE,
)


@dataclass
class PaperRecord:
    key: str
    entry_type: str
    title: str
    authors: list[str] = field(default_factory=list)
    year: str | None = None
    venue: str | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    sources: list[str] = field(default_factory=list)
    resolution: str | None = None


def normalize_title(title: str) -> str:
    """Canonical form used to deduplicate entries across bib files."""
    stripped = re.sub(r"[{}]", "", title)
    return re.sub(r"[^a-z0-9]+", " ", stripped.lower()).strip()


def extract_arxiv_id(fields: dict[str, str]) -> str | None:
    """Pull an arXiv id out of eprint/note/url/howpublished bib fields."""
    if fields.get("archiveprefix", "").lower() == "arxiv" and fields.get("eprint"):
        return fields["eprint"].strip()
    for name in ("eprint", "note", "url", "howpublished"):
        value = fields.get(name, "")
        match = _ARXIV_ID_RE.search(value)
        if match:
            return match.group(1)
    return None


def parse_bib(text: str, source: str) -> list[PaperRecord]:
    parser = BibTexParser(common_strings=True, ignore_nonstandard_types=False)
    database = bibtexparser.loads(text, parser)
    records = []
    for entry in database.entries:
        fields = {k.lower(): v for k, v in entry.items()}
        title = re.sub(r"\s+", " ", fields.get("title", "")).strip()
        if not title:
            continue
        authors = [
            a.strip()
            for a in re.split(r"\s+and\s+", fields.get("author", ""))
            if a.strip()
        ]
        arxiv_id = extract_arxiv_id(fields)
        records.append(
            PaperRecord(
                key=fields.get("id", ""),
                entry_type=fields.get("entrytype", "misc"),
                title=title,
                authors=authors,
                year=fields.get("year"),
                venue=fields.get("journal") or fields.get("booktitle"),
                doi=fields.get("doi"),
                arxiv_id=arxiv_id,
                sources=[source],
                resolution="bib" if arxiv_id else None,
            )
        )
    return records


def merge_records(records: list[PaperRecord]) -> list[PaperRecord]:
    """Deduplicate by normalized title, merging sources and preferring
    whichever duplicate already carries an arXiv id or DOI."""
    merged: dict[str, PaperRecord] = {}
    for record in records:
        canon = normalize_title(record.title)
        existing = merged.get(canon)
        if existing is None:
            merged[canon] = record
            continue
        existing.sources = sorted(set(existing.sources) | set(record.sources))
        if not existing.arxiv_id and record.arxiv_id:
            existing.arxiv_id = record.arxiv_id
            existing.resolution = record.resolution
        if not existing.doi and record.doi:
            existing.doi = record.doi
    return sorted(merged.values(), key=lambda r: r.key)


def build_manifest(bib_paths: list[Path]) -> list[PaperRecord]:
    records = []
    for path in bib_paths:
        records.extend(parse_bib(path.read_text(), source=path.stem))
    return merge_records(records)


def write_manifest(records: list[PaperRecord], path: Path) -> None:
    payload = [asdict(r) for r in records]
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def load_manifest(path: Path) -> list[PaperRecord]:
    return [PaperRecord(**item) for item in json.loads(path.read_text())]
