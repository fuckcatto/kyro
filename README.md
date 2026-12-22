# kyro.

Curated resource directory for kyro.rip. Static GitHub Pages site. Resource pages are stored in slug directories; catalog.json tracks entries.

## Maintaining the collection

Use Python 3.10 or later from the repository root. Edit `catalog.json` with a unique permanent slug, name, HTTPS destination and category. Add an optional short `description` and a `tags` array of searchable keywords. Set `kind` to `app` for a separate app shortcut; omit it or use `tool` for the searchable collection. The collection displays descriptions and matches names, categories, slugs, descriptions and tags. Favorites stay in the visitor's browser; search and category selections are retained in the collection URL.

```sh
python scripts/catalog.py generate
python scripts/catalog.py check
python scripts/catalog.py links
```

Commit the catalog and generated pages together. The generator preserves the existing resource design and never deletes old pages. The check command exits nonzero for stale pages. Link checks make one request per catalog entry; 404/410 are flagged as broken, other failures require manual review. No automatic removals or publishing.

## Frontend checks

With Node.js 22 or later, run `node --test tests/*.test.mjs` to test collection behavior and background motion. Both run in GitHub Actions alongside the catalog generator checks.
