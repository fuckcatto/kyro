# kyro.

Curated resource directory for kyro.rip. Static GitHub Pages site. Resource pages are stored in slug directories; catalog.json tracks entries.

## Maintaining the collection

Use Python 3.10 or later from the repository root. Edit `catalog.json` with a unique permanent slug, name, HTTPS destination and category. Add an optional short `description` and a `tags` array of searchable keywords. Set `kind` to `app` for an app-specific tool collection (no destination URL needed). For a tool, omit `kind` or use `tool`, and optionally set `platforms` to a list of app slugs, e.g. `["steam"]` or `["steam", "discord"]`. The tool appears in both its assigned app collections and All tools. Each app opens its own filtered directory. The collection opens with a compact navigation hub. All tools, Favorites, category links and search open the dedicated browser view; app links open their own scoped collections. The browser displays descriptions and matches names, categories, slugs, descriptions and tags. Favorites stay in the visitor's browser; search and category selections are retained in the collection URL.

```sh
python scripts/catalog.py generate
python scripts/catalog.py check
python scripts/catalog.py links
```

Commit the catalog and generated pages together. The generator preserves the existing resource design and never deletes old pages. The check command exits nonzero for stale pages. Link checks make one request per external tool; 404/410 are flagged as broken, other failures require manual review. No automatic removals or publishing.

## Frontend checks

With Node.js 22 or later, run `node --test tests/*.test.mjs` to test collection behavior and background motion. Both run in GitHub Actions alongside the catalog generator checks.

## Page design

All public pages share `assets/site.css` and the same animated background. Resource pages and app collections are generated from `scripts/resource-template.html` and `scripts/platform-template.html`. Update the template rather than individual generated pages; regenerate and run the check whenever the catalog or templates change. Version the stylesheet/script URLs when their UI changes so cached assets stay synchronized.
