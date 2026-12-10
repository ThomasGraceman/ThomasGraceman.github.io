# Theory Atlas v2 — Research Intelligence

A static, open research observatory for theoretical computer science. Upgraded from the uploaded 17-record Theory Atlas; preserves the original records and adds a source-linked seed bibliography. No OpenAI hosting, D1 database, paid LLM, npm packages, or server is required. The initial site is a seed snapshot; it is **not** a comprehensive literature index yet.

## Deploy on GitHub Pages (free public repository)

1. Create a public repository named `theory-atlas` at https://github.com/new, with `main` as the default branch. Extract this ZIP. Put the **contents** of the project directory at the root of your repository, including `.github/workflows/atlas.yml` (hidden directory). Git is recommended rather than the browser upload UI, which may omit hidden files.
2. In your repository, go to **Settings → Pages → Build and deployment → Source → GitHub Actions**. Under **Settings → Actions → General**, allow GitHub Actions and workflow write permissions if required by repository policy. A protected main branch that disallows bot writes will prevent archive persistence; configure an appropriate exception or remove the persist step and manage the archive yourself.
3. Run **Actions → Update and publish Theory Atlas → Run workflow → build-only** (or `daily` to collect papers immediately). The initial push also runs a build-only deployment, but you might need to rerun after configuring Pages.
4. Open the URL shown in the `github-pages` deployment or Settings → Pages. Typical project URL: `https://YOUR-USERNAME.github.io/theory-atlas/`.
5. The workflow is scheduled daily at 04:17 UTC; GitHub may delay scheduled runs, and public repositories with no activity for 60 days can have schedules disabled. Manually run it whenever needed. The workflow persists `data/archive.json` and `data/status.json` before building. All archived research metadata is public. Do not put private notes or credentials in these files.

### Git commands

Run in the extracted folder (assuming a new empty GitHub repository):

```bash
git init -b main
git add .
git commit -m "Launch Theory Atlas v2"
git remote add origin https://github.com/YOUR-USERNAME/theory-atlas.git
git push -u origin main
```

### Optional free OpenAlex key

OpenAlex has anonymous rate limits and usage-based limits. Sign up for a free key at https://openalex.org/settings/api if desired. Set it in repository **Settings → Secrets and variables → Actions → New repository secret**, name `OPENALEX_API_KEY`. Never add the key to JS, the catalogue, or a commit. The collector uses the secret for server-side requests and a bounded reference-expansion pass. Live browser search intentionally uses no key. GitHub public Pages and standard public-repository Actions are free within provider limits; no guarantee of unlimited API usage or storage.

## Run locally

Python 3.10+ and a browser suffice. The build inlines CSS, JS and catalogue, so `public/index.html` is a standalone HTML document; the separate `catalog.json` is for data reuse.

```bash
python -m unittest discover -s tests -v
python scripts/build.py
python -m http.server 8000 --directory public
```

Open http://localhost:8000. To deploy on Cloudflare Pages or Netlify, use `python scripts/build.py` as build command and `public` as publish directory. GitHub workflow is still needed for ongoing collection (or run the collector elsewhere and commit data). No deployment is performed by this ZIP itself.

## Features

- Overview with clickable publication timeline, topic distributions and research tracks.
- Literature explorer: search all indexed fields, multi-source filters, year, topic, formalisation status, citation sort, cards or table, pagination, JSON export.
- Knowledge graph: force layout, publication-year layout and topic clusters; pan, zoom, drag, fit, labels, filter relationship type and focus on a paper neighbourhood. Maximum 10–100 visible nodes; search before graphing large catalogues.
- Complexity ledger: original claims and additional abstract-supported claims with assumptions; regex-based candidate extraction from abstracts. No claim is certified optimal.
- Lean and AI: inherited theorem artifacts, tooling, textual mentions and unknown status. Links to original sources and GitHub/Lean searches. No automatic Lean verification.
- External discovery: live first-page searches through OpenAlex, DBLP and Crossref (subject to browser CORS, network and quotas); direct search links for arXiv, Semantic Scholar, Google Scholar and GitHub. Results can be saved as local leads.
- Browser-local reading list, up to four-paper comparison, notes, watches, JSON export, BibTeX, light/dark theme. Watches are local filters, not push notifications.
- Collection status logs actual successful/failed/partial source queries and reported totals.

## Grow the literature archive

The Python collector uses nine configurable arXiv groups, 28 historical topic searches and 25 venue search targets in `data/config.json`. It collects recent arXiv papers over a rolling 14-day window (bounded pages per query), rotates DBLP and OpenAlex keyword queries and a DBLP venue keyword query. Conference keywords are not proof of acceptance or exact venue coverage. Repeated runs persist metadata, deduplicate on stable IDs, and cautiously merge matching titles/years/authors. OpenAlex supplies reference IDs; links to indexed records are shown as citations. Optional reference expansion adds a bounded set of referenced works. Citation, annotated relationships and inferred topic similarity are separate edge types; none is silently promoted to a theorem dependency.

Run from the root, or use the Actions manual workflow:

```bash
python scripts/refresh.py --mode daily
python scripts/refresh.py --mode literature --query "dynamic graph algorithms" --pages 5
python scripts/refresh.py --mode backfill --start-year 2015 --pages 5
python scripts/refresh.py --mode backfill --query 'cat:cs.DS AND abs:spanner' --start-year 2020 --pages 5
python scripts/build.py
```

`backfill` processes a fixed 30-day window each invocation, with a persistent per-query cursor. Repeat until the desired historical period has been covered. Completed queries in a window are skipped on subsequent runs. A custom backfill query has a separate date cursor. Daily collection is bounded rather than guaranteed complete; use the coverage report and backfill to close gaps. OpenAlex and DBLP result ordering can change between runs, so rotating keyword pagination is discovery, not exhaustive coverage. The 30,000-record cap is configurable; the build embeds the full index in HTML, so for much larger collections use chunked data or a real search backend. Metadata is fetched, not full-text papers. Respect source licensing and quotas before a large public deployment.

## Data layout and review

- `data/original-curated.json`: the original uploaded catalogue, unchanged. All claims/relationships inherited from this file are labelled as needing review.
- `data/seed.json`: additional bibliographic leads and a few claims supported by source abstracts, not independent proof audits.
- `data/archive.json`: machine-harvested records; no automatic proof certification.
- `data/status.json`: collection history and cursors.
- `data/config.json`: search scopes, pagination, source toggles and limits.
- `scripts/catalog.py`, `scripts/refresh.py`, `scripts/build.py`: normalization, ingestion, build.
- `src/`: frontend template, stylesheet, application logic.
- `tests/`: fixture-based parser and deduplication tests.

For a curated claim add `claims` with `bound`, `statement`, `model`, `source`, `status`; include theorem numbers and version/commit links where available. To annotate an edge, add `deps` containing `target` (catalogue ID), `kind`, `label`, `evidence` and `url`. A Lean link must include the exact theorem, version/commit and relevant model before it can count as a proof artifact; an independently reproduced build should be recorded separately. No current source is independently verified by the tracker. See source API docs: https://info.arxiv.org/help/api/user-manual.html, https://dblp.org/faq/13501473.html, https://help.openalex.org/api/, https://api.crossref.org/.

## v3 — theorem workspace and problem histories

Choose **Problem atlas** → **Explore theorem & history**. The first curated workspace, fully dynamic graph spanners, contains a statement-level reading of Chuzhoy–Parter (SODA 2025; arXiv 2601.20718v1, January 2026), including Corollary 9.2, its explicit weighted bound and model restrictions, a proof architecture, and 14 result variants from 11 papers. The right column is ordered by conference/publication year; multiple results from one paper may have distinct models. Use the model filter and chronology controls. For live citations, **Refresh citations** queries Semantic Scholar references and citing papers (first 50 each), adds session-local graph edges, and reports failures or partial responses. **Live problem search** queries Crossref and shows unreviewed candidates. These are not automatically theorem-verified or incorporated into the curated timeline. The scheduled collector continues to update the broader catalogue.

To add a curated problem, edit `data/problems.json` and source-linked paper records in `data/seed.json`. The `profile.history` array records separate metrics, model, time guarantee, adversary, source and commentary for each result variant. `profile.proof` lists source-checked proof steps. Use `deps` on papers for typed edges and evidence. Keep historical comparisons, bibliographic citations, and technical proof dependencies separate. Do not rank asymptotic claims across incompatible models, or equate theorem statement checking with a proof audit or Lean compilation. Other paper workspaces show source-linked claims and related literature leads, not a fabricated complete problem history.

Build: `python scripts/build.py`. Hosting instructions above remain unchanged. Live API access is subject to rate limits and coverage; no API credential is embedded. The browser checks for the v3 workspace use simulated API responses, not a real external harvest.
