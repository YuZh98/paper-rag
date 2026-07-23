"""Unit tests for corpus manifest construction."""

import json
from pathlib import Path

from paper_rag.corpus import (
    PaperRecord,
    build_manifest,
    extract_arxiv_id,
    load_manifest,
    merge_records,
    normalize_title,
    parse_bib,
    write_manifest,
)

SAMPLE_BIB = """
@article{fiedler1973,
  author  = {Fiedler, Miroslav},
  title   = {Algebraic connectivity of graphs},
  journal = {Czechoslovak Mathematical Journal},
  year    = {1973},
  doi     = {10.21136/CMJ.1973.101168}
}

@misc{zheng2024,
  author = {Zheng, Yu and Duan, Leo L.},
  title  = {Exact sampling of spanning trees via fast-forwarded random walks},
  year   = {2024},
  note   = {arXiv:2405.03096}
}

@book{chung1997,
  author    = {Chung, Fan R. K.},
  title     = {Spectral Graph Theory},
  publisher = {American Mathematical Society},
  year      = {1997}
}
"""


class TestNormalizeTitle:
    def test_strips_braces_case_and_punctuation(self) -> None:
        assert (
            normalize_title("{S}pectral {G}raph Theory: an  Overview!")
            == "spectral graph theory an overview"
        )


class TestExtractArxivId:
    def test_from_note_field(self) -> None:
        assert extract_arxiv_id({"note": "arXiv:2405.03096"}) == "2405.03096"

    def test_old_style_id_from_note(self) -> None:
        assert (
            extract_arxiv_id({"note": "Revised edition available as arXiv:math/0001057"})
            == "math/0001057"
        )

    def test_eprint_with_archiveprefix(self) -> None:
        fields = {"archiveprefix": "arXiv", "eprint": "1606.08266"}
        assert extract_arxiv_id(fields) == "1606.08266"

    def test_absent(self) -> None:
        assert extract_arxiv_id({"note": "in preparation"}) is None


class TestParseBib:
    def test_parses_all_entries_with_fields(self) -> None:
        records = parse_bib(SAMPLE_BIB, source="refs")
        assert len(records) == 3
        by_key = {r.key: r for r in records}
        assert by_key["fiedler1973"].doi == "10.21136/CMJ.1973.101168"
        assert by_key["fiedler1973"].venue == "Czechoslovak Mathematical Journal"
        assert by_key["zheng2024"].arxiv_id == "2405.03096"
        assert by_key["zheng2024"].resolution == "bib"
        assert by_key["zheng2024"].authors == ["Zheng, Yu", "Duan, Leo L."]
        assert by_key["chung1997"].entry_type == "book"
        assert all(r.sources == ["refs"] for r in records)


class TestMergeRecords:
    def test_dedupes_by_title_and_merges_metadata(self) -> None:
        first = PaperRecord(
            key="a", entry_type="article", title="Spanning Trees", sources=["refs"]
        )
        second = PaperRecord(
            key="b",
            entry_type="misc",
            title="{S}panning trees!",
            arxiv_id="2405.03096",
            resolution="bib",
            doi="10.1/x",
            sources=["references"],
        )
        merged = merge_records([first, second])
        assert len(merged) == 1
        assert merged[0].arxiv_id == "2405.03096"
        assert merged[0].resolution == "bib"
        assert merged[0].doi == "10.1/x"
        assert merged[0].sources == ["references", "refs"]

    def test_distinct_titles_survive(self) -> None:
        records = parse_bib(SAMPLE_BIB, source="refs")
        assert len(merge_records(records)) == 3


class TestManifestRoundTrip:
    def test_build_write_load(self, tmp_path: Path) -> None:
        bib = tmp_path / "refs.bib"
        bib.write_text(SAMPLE_BIB)
        records = build_manifest([bib])
        out = tmp_path / "manifest.json"
        write_manifest(records, out)
        loaded = load_manifest(out)
        assert loaded == records
        payload = json.loads(out.read_text())
        assert {item["key"] for item in payload} == {
            "fiedler1973",
            "zheng2024",
            "chung1997",
        }
