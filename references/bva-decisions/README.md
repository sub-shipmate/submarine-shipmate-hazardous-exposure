# Local BVA research workflow

Run from repository root with Python 3 and SQLite FTS5 (standard library, no pip dependencies). Keep original decisions outside the public repository. The default archive is `~/github/bva-research`.

```bash
python3 references/scripts/collect_bva_decisions.py import-existing
python3 references/scripts/collect_bva_decisions.py search '"sleep apnea" AND TERA'
python3 references/scripts/collect_bva_decisions.py stats
```

Use the [official BVA portal](https://search.usa.gov/search?affiliate=bvadecisions) and `search_terms.txt` for targeted searches. Save search HTML or a text list of official decision URLs locally. Automated search pagination is not verified. Check applicable VA access policies before automated downloads; do not bypass restrictions. The collector stops on errors, limits downloads per invocation, and does not crawl search pages.

```bash
python3 references/scripts/collect_bva_decisions.py add-urls "$HOME/github/bva-research/new-urls.txt"
python3 references/scripts/collect_bva_decisions.py download --limit 20 --delay 5
python3 references/scripts/collect_bva_decisions.py export "$HOME/github/bva-research/batch-002.tar.gz"
```

Search uses SQLite FTS5 syntax. Results are citation IDs and dates; inspect original text locally. Import checks citation/date/footer and preserves source bytes; hashes detect later changes, not authenticity or completeness. Encoding fallback is Windows-1252. Existing invalid files must be investigated and moved aside manually. No automatic public classification or publication. Export contains original decisions and may contain sensitive narratives; review before sharing.

After human review, edit the canonical `../pact-tera/appeals-research.csv`, one row per issue (procedural basis explicit), then run:

```bash
python3 references/scripts/generate_bva_index.py
python3 references/scripts/validate_bva_research.py
python3 references/scripts/check_pages_links.py
```

Never commit raw decisions, database, search results or personal records. The privacy flag records summary minimization, not a guarantee of anonymity. Review all new records before publishing.
