# Evaluation assets

## golden.jsonl (v0 — 25 items)

Hand-reviewed golden QA set for retrieval and faithfulness evaluation. Grows to
50+ at the retrieval-quality milestone.

Schema (one JSON object per line):

| field | meaning |
|---|---|
| `id` | stable item id |
| `question` | self-contained researcher-voice question; deliberately avoids title echo and "in this paper" phrasing so lexical matching is not free |
| `answer` | 1-3 sentence ground truth with the verifiable specifics (conditions, rates, constants) |
| `answer_type` | `factual` (8) / `theorem` (6) / `method` (5) / `synthesis` (3, multi-paper) / `unanswerable` (3, verified near-miss; correct behavior is refusal) |
| `difficulty` | 1 lookup / 2 passage understanding / 3 connecting parts |
| `topic` | corpus cluster tag |
| `source_arxiv_ids` | papers the answer is grounded in (empty for unanswerable) |
| `source_quote` | verbatim supporting passage from the extracted full text (empty for unanswerable) |
| `notes` | free-form; for unanswerable items, why the question is a tempting near-miss |

Design intent: `theorem` items pin corpus-specific constants and conditions so a
model answering from parametric memory instead of retrieval is detectable;
`unanswerable` items test refusal on weak retrieval; `synthesis` items test
top-k breadth across papers.

Provenance: drafted against the extracted full texts of 19 anchor papers from
`corpus/manifest.json`; every non-empty `source_quote` was mechanically verified
to be a verbatim substring of its cited anchor's extracted text.
