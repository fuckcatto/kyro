# Kyro — edit here

## Add a tool (one file, no commas between tools)
Open the relevant app's tools folder, choose **Add file → Create new file**, and name it something like `my-tool.json`. Paste:

```json
{
  "name": "My Tool",
  "url": "https://example.com/"
}
```

Commit the file. The filename becomes the permanent URL slug. Optional fields: category, description, tags (array of strings). General tools go in configs/tools/. App tools inherit the app category.

## Add an app
Create configs/apps/my-app/app.json with:

```json
{"name":"My App","category":"software","featured":false}
```

Optionally upload icon.svg into that folder. Add tools in its tools/ folder. Set featured to true to include it among the first four featured apps. No tools.json required.

## Edit or remove
Edit or delete the individual JSON file. Keep filenames unchanged to preserve links. Existing tools.json arrays are also supported. Every slug must be unique across the site.

## Publishing
GitHub Actions builds and validates the site automatically on main. Check the Actions tab for results. GitHub Pages must use GitHub Actions as its source (Settings → Pages). Generated pages are published as an artifact, not committed back to main. Never edit generated catalog.json or route HTML. If validation fails, the last successful Actions deployment stays live.

All configs are public. Never put passwords, keys or private information here.

## Kyro Picks
Add `"starred": "true"` to a tool to show a filled Kyro Pick star and prioritize it within matching search ranks. `"false"` or omission leaves it normal. JSON booleans also work. Starred shows only official Kyro Picks. Visitors cannot change these selections.

Uncategorized general tools appear in All tools, not a redundant Discovery tile. Legacy discovery categories are treated as general. Explicit categories generate their own tiles automatically.

The former software category is displayed as Tools. Existing `software` values remain supported; use `tools` for new entries.
