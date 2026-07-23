# Changelog

All notable changes to Paper Rag are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- CI targets Python 3.12 only (deployed-service model) with pip caching; tests marked `integration` are excluded in CI.
- Dependencies split into core (`requirements.txt`), ML (`requirements-ml.txt`), and eval (`requirements-eval.txt`) tiers with matching `make install-ml` / `make install-eval` targets.

### Added
- `.env.example` documenting required runtime secrets.
- `eval/golden.jsonl`: 25-item golden QA set (factual/theorem/method/synthesis/unanswerable) with verbatim source quotes; `eval/README.md` documents schema and design intent.

<!--
Keep-a-Changelog conventions:
  - Optional (author taste): some versions lead with a one-sentence summary
    before the first ### subsection; some don't. Both are fine.
  - Group related changes into one bullet at the level of user impact — what
    changed and why it matters. Skip file paths, step numbers, and implementation
    details. Voice (imperative or descriptive) is your choice.
    Poor: "Step 5: replaced cd with git -C in the license-amend block."
    Good: "Fixed license rewrite silently failing when shell cwd doesn't persist."
  - Six legal section headings, in this order (Keep-a-Changelog 1.1.0 spec) — omit empty ones before releasing:
    Added · Changed · Deprecated · Removed · Fixed · Security.
  - Add the PR number or commit hash at the end of each entry.
  - On release: rotate this block to ## [vX.Y.Z] - YYYY-MM-DD, then re-add empty [Unreleased] above.
-->
