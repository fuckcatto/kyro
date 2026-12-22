# kyro.

Curated resource directory for kyro.rip. Static GitHub Pages site. Resource pages are stored in slug directories; catalog.json tracks entries.

## Maintaining the collection

Use Python 3.10 or later from the repository root. Edit `catalog.json` with a unique permanent slug, name, HTTPS destination and category.

```sh
python scripts/catalog.py generate
python scripts/catalog.py check
python scripts/catalog.py links
```

Commit the catalog and generated pages together. The generator preserves the existing resource design and never deletes old pages. The check command exits nonzero for stale pages. Link checks make one request per catalog entry; 404/410 are flagged as broken, other failures require manual review. No automatic removals or publishing.
