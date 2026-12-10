# Theory Atlas v4 — Research Intelligence

This version upgrades the uploaded Theory Atlas repository while keeping its curated papers, theorem models, proof evidence, and dynamic-spanner history. Static website and Python harvesters; no paid AI API or web server required. The supplied snapshot contains 43 papers and 16 indexed relationships. Newly retrieved citations are bibliographic relationships, not automatically verified proof dependencies.

## Upgrade your existing GitHub repository

For ThomasGraceman/ThomasGraceman.github.io, default branch `master`:
1. Clone the existing repository using GitHub Desktop. Copy the files in the **upgrade-only ZIP** into the clone, preserving their paths. It does not contain `data/archive.json` or `data/status.json`, so existing collected records and search progress are not overwritten. If you have other custom changes, review the Git diff before committing.
2. Commit and push to `master`. The live workflow is `.github/workflows/atlas.yml` at the repository root (it runs inside `atlas-theory/`). Nested copies under `atlas-theory/.github` are not executed by GitHub. The full ZIP is intended for a fresh repository only, or an explicit replacement after backing up data.
3. Keep GitHub Pages on the existing Jekyll branch deploy. The workflow writes the built atlas into `atlas-theory/index.html` so it stays at https://thomasgraceman.github.io/atlas-theory/ without replacing the rest of the site. Actions must be allowed to write repository contents; branch protection must allow the archive commit.
4. Actions → Update and publish Theory Atlas → Run workflow → `extensive`, query blank, pages blank, days blank. Start it manually; no automatic expensive scan on every push. The initial push only builds. Scheduled runs use `weekly`.
5. The schedule runs `weekly` every Monday at 08:17 Europe/Berlin time. Edit the cron and timezone in `.github/workflows/atlas.yml` to choose another time. GitHub may delay scheduled runs, and inactive public repos may have schedules disabled. `17 8 * * 1` is Monday at 08:17; `30 19 * * 5` is Friday at 19:30.

## Collection modes

| Mode | Scope |
| --- | --- |
| extensive | All 9 arXiv groups for the previous 365 days (default 5 pages/group); all 28 topic queries in DBLP and OpenAlex (3 pages/source/topic); 25 DBLP venue queries for current and previous years (2 pages/year/venue). Repeat to continue bibliographic pagination; arXiv recent searches restart. |
| weekly | All 9 arXiv groups for the previous 14 days; all 28 topics, OpenAlex filtered by publication date, DBLP searched with publication-year keywords, plus all 25 venue targets. New overlapping searches begin at page zero. |
| literature | Targeted DBLP and OpenAlex search; blank query rotates configured topics. |
| backfill | 30-day arXiv historical windows starting at `start_year`; repeat to advance. For a custom query use arXiv syntax, e.g. `cat:cs.DS AND abs:spanner`. |
| daily | Original rotating refresh. |
| build-only | Publish without network collection. |

A 35-minute cooperative harvest budget bounds the workflow; in-progress network requests may run past it. Partial/error queries are recorded in the collection coverage report. Page caps, API budgets, source gaps, and index delays prevent claims of completeness. The 30,000 archive cap is configurable. The archive is persisted to Git before the website is built. No live harvest was run in the sandbox. The `start_year` option applies only to backfill, and extensive mode is not a full historical scan.

For extensive OpenAlex searches obtain a free key at https://openalex.org/settings/api and add it as GitHub Actions repository secret `OPENALEX_API_KEY`. Keep it out of the public repository. Usage is subject to the provider's free allowance; no paid key is required. DBLP is a bibliography, not a proof database. Source-linked claims and theorem histories require curation.

## Interactive graph

Knowledge graph: live force physics (pause/play), drag a node to pin it, hover to highlight adjacent papers, zoom, pan, switch force/timeline/cluster layouts, select direction and 1–4 hops for the focus neighbourhood, filter by year/topic/edge type, prioritise newest/oldest/connected nodes, double-click to focus, fullscreen, export SVG, and trace the shortest source-linked path between two visible papers. The path is not a mathematical proof. The theorem workspace also has zoom/pan/fit controls, live citation lookup, and a chronological result column. The graph remains bounded to at most 100 displayed papers for performance; expand the graph by focusing or changing filters.

## Local checks

```sh
python -m unittest discover -s tests -v
node --check src/app.js
python scripts/build.py
```

Open `public/index.html` in a browser. The standalone preview works without a backend, but live external search requires network access. Seven Python tests passed (including mocked weekly collection); five graph reachability/path assertions and JavaScript syntax check passed. Full browser interaction testing was blocked by the sandbox browser policy/timeouts. Live APIs and GitHub deployment are untested here.
