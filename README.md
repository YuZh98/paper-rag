# paper-rag

RAG service over the citation corpus of a mathematics paper in preparation: ~130 papers on spanning trees, Markov chains, and graph Laplacians. Hybrid retrieval (dense vectors + Postgres full-text), cross-encoder reranking, and grounded answers that cite their source chunks — with every retrieval decision backed by a published ablation instead of a vibe.

**Status:** M0 — corpus and evaluation de-risking. No service deployed yet.

## Why this corpus

Mathematical literature is a hard, honest test for RAG: dense notation, terminology overloaded across subfields, and questions whose answers span multiple papers. Because the corpus is the literature behind my own paper, the golden QA set is written against known ground truth rather than guessed.

## Layout

```
corpus/   paper manifest + fetch scripts (papers are fetched at ingest; PDFs and
          extracted text are never committed)
src/      ingestion, retrieval, and API code (src/paper_rag/)
eval/     golden QA set, Ragas metrics, ablation results
infra/    Docker and deployment
tests/    pytest suite
```

## Design targets

- FastAPI service, Supabase Postgres with pgvector (HNSW)
- Hybrid search: local dense embeddings + Postgres full-text, rank fusion
- Cross-encoder reranking (top-20 → top-5, local model)
- Grounded generation with chunk-ID citations; refusal on weak retrieval
- Eval: 50+ item golden QA set; Ragas faithfulness, answer-relevancy, and context-precision; ablation table (dense vs hybrid vs reranked)
- Langfuse tracing, Docker, live deployment

## Quick start

```bash
git clone https://github.com/YuZh98/paper-rag.git
cd paper-rag
make install
make test
```

## Development

Run `make lint` before committing. The repo enforces ruff, pyright (basic), and pinning tests (see `tests/test_rules.py`). Pre-commit hooks installed by `make install` block obvious mistakes: ruff lint+autofix, trailing whitespace, missing EOF newline, malformed YAML/TOML, and merge-conflict markers.

Scaffolded from [python-project-scaffold](https://github.com/YuZh98/python-project-scaffold).

## License

MIT — see [LICENSE](LICENSE).
