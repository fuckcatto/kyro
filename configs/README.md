# Edit Kyro here

- tools.json: general tools.
- apps/<app>/app.json: name, category, featured (true or false).
- apps/<app>/tools.json: tools for that app.
- apps/<app>/icon.svg: app logo.

Copy an existing app folder to add an app. Folder names and tool slugs must be lowercase, unique, and hyphen-separated. Use HTTPS links.

Tool example (inside the JSON array):

```json
{"slug":"example-tool","name":"Example Tool","url":"https://example.com/","category":"software","description":"Optional description"}
```

Run `python scripts/catalog.py generate` after edits and commit the generated catalog and pages. Do not edit catalog.json directly. The catalog is generated from this folder. For shared tools, put them in tools.json and add a platforms array of app slugs.
