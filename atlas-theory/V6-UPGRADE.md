# Theory Atlas v6 — evidence workbench

Merge the package at the root of ThomasGraceman.github.io. Do not delete the existing atlas-theory directory. The archive, news, status and analysis cache are deliberately excluded. Keep GitHub Pages set to GitHub Actions and the github-pages environment approval optional only if you want unattended deployments.

## Modes
- build-only: recompute abstract-derived evidence for the entire existing archive and deploy both sites; no API requests.
- analyze: attempt up to 24 relevant accessible arXiv HTML papers (12-minute budget); checkpoint evidence to data/intelligence.json; check GitHub repository trees where relevant. Use a topic query to focus, then repeat.
- recover: resume incomplete arXiv date windows; split capped windows. Repeat until the recovery queue is drained; subject to provider limits.
- extensive/weekly/literature/backfill/daily: existing collection, then news and bounded full-text analysis.
- news-only: update research news.

## Evidence semantics
Lean classifications distinguish linked theorem artifacts (inherited annotations), linked .lean files, inspected source trees, author-reported formalisation, tooling, explicit mentions, and unknown. None imply proof compilation or audit. The ledger separates source-checked curated records from formula/metric candidates and flags ambiguous associations; paper-wide model mentions do not establish theorem assumptions. Significant results prioritises review leads rather than asserting breakthroughs. Problem atlas includes keyword-indexed chronological families and the existing curated dynamic spanner history. No automated Pareto or optimality claims. Proof-context references are not certified dependencies. Only accessible arXiv HTML is parsed; PDF-only sources and inaccessible articles are reported, not silently treated as checked. Candidate excerpts are short, source-linked, and subject to provider terms. No model API, proprietary UI or third-party visual assets required. The full historical search and mathematical curation are incomplete.

## Local validation
`cd atlas-theory && python -m unittest discover -s tests -v`
`python scripts/build.py` (entire archive) or `python scripts/build.py --preview-limit 500` (local sample with curated records; not for production).
