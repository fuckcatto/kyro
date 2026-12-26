import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError, URLError

spec = importlib.util.spec_from_file_location("kyro_catalog", Path(__file__).with_name("catalog.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.p = patch.object(mod, "ROOT", self.root)
        self.p.start()
        self.addCleanup(self.p.stop)
        self.item = dict(slug="example", name="A & B", url="https://example.com/?a=1&b=2", category="software")

    def write(self, data):
        (self.root / "catalog.json").write_text(json.dumps(data), encoding="utf-8")

    def test_generation(self):
        self.write([self.item])
        items = mod.catalog()
        self.assertEqual(mod.generate(items, True), 1)
        self.assertEqual(mod.generate(items), 0)
        page = self.root / "example/index.html"
        self.assertIn("A &amp; B", page.read_text(encoding="utf-8"))
        self.assertIn("a=1&amp;b=2", page.read_text(encoding="utf-8"))
        self.assertEqual(mod.generate(items, True), 0)
        page.write_text("stale", encoding="utf-8")
        self.assertEqual(mod.generate(items, True), 1)
        self.assertEqual(page.read_text(encoding="utf-8"), "stale")

    def test_invalid_entries(self):
        for data in ([self.item, self.item], [dict(self.item, slug="../bad")], [dict(self.item, slug="collection")], [dict(self.item, url="javascript:alert(1)")]):
            with self.subTest(data=data):
                self.write(data)
                with self.assertRaises(ValueError):
                    mod.catalog()

    def test_platform_collections(self):
        app = dict(slug="steam", name="Steam", category="gaming", kind="app")
        tool = dict(self.item, platforms=["steam"])
        self.write([tool, app])
        self.assertEqual(mod.generate(mod.catalog()), 0)
        page = (self.root / "steam/index.html").read_text(encoding="utf-8")
        self.assertIn('data-platform="steam"', page)
        self.assertIn("Steam tools", page)
        self.assertIn('src="../collection/app.js?v=', page)
        self.assertNotIn('class="open"', page)
        self.assertEqual(mod.generate(mod.catalog(), True), 0)
        for bad in ("steam", ["example"], ["steam", "steam"], [1]):
            self.write([dict(tool, platforms=bad), app])
            with self.assertRaises(ValueError):
                mod.catalog()
        with patch.object(mod, "urlopen") as opener:
            self.assertEqual(mod.links([app]), 0)
            opener.assert_not_called()

    def test_individual_config_files(self):
        folder = self.root / "configs/apps/demo"
        (folder / "tools").mkdir(parents=True)
        (folder / "app.json").write_text('{"name":"Demo"}')
        (folder / "tools/sample.json").write_text('{"name":"Sample","url":"https://example.com/"}')
        items = mod.catalog()
        self.assertEqual(items[1]["slug"], "sample")
        self.assertEqual(items[1]["platforms"], ["demo"])
        self.assertEqual(items[1]["category"], "tools")
        self.assertEqual(mod.generate(items), 0)
        self.assertEqual(mod.generate(items, True), 0)

    def test_single_object_config_and_boolean_flags(self):
        folder = self.root / "configs"
        folder.mkdir()
        (folder / "tools.json").write_text(json.dumps({
            "name": "Sample Tool", "url": "https://example.com/",
            "category": "Software", "starred": " TRUE ", "description": "A sample"
        }))
        item, = mod.catalog()
        self.assertEqual(item["slug"], "sample-tool")
        self.assertEqual(item["category"], "tools")
        self.assertEqual(item["starred"], True)

    def test_tool_stream_and_nested_batches(self):
        folder = self.root / "configs/apps/demo"
        (folder / "tools/group").mkdir(parents=True)
        (folder / "app.json").write_text('{"name":"Demo"}')
        def entry(name):
            return dict(name=name, url="https://example.com/" + name, description="Text }{ " + name, starred="true")
        stream = folder / "tools.json"
        stream.write_text(json.dumps(entry("One")) + "\n" + json.dumps(entry("Two")))
        (folder / "tools/group/batch.json").write_text(json.dumps([entry("Three"),entry("Four")]))
        tools = mod.catalog()[1:]
        self.assertEqual([x["slug"] for x in tools], ["one","two","three","four"])
        for item in tools:
            self.assertEqual(item["platforms"], ["demo"])
            self.assertEqual(item["description"], "Text }{ " + item["name"])
            self.assertTrue(item["starred"])
        stream.write_text(json.dumps(entry("One")) + "\n{")
        with self.assertRaisesRegex(mod.MalformedJSON, "tools.json:2:2"):
            mod.read_tools(stream)

    def test_metadata_validation(self):
        for item in [dict(self.item, description=[]), dict(self.item, tags="bad")]:
            self.write([item])
            with self.assertRaises(ValueError):
                mod.catalog()

    def test_duplicate_slug_rejected(self):
        folder = self.root / "configs"
        (folder / "tools").mkdir(parents=True)
        for name in ["tools.json", "tools/sample.json"]:
            (folder / name).write_text(json.dumps({"name":"Sample","url":"https://example.com/"}))
        with self.assertRaisesRegex(ValueError, "duplicate slug: sample"):
            mod.catalog()

    def test_json_changes_flow_through_catalog_and_resource_page(self):
        folder = self.root / "configs/tools"
        folder.mkdir(parents=True)
        source = folder / "sample.json"
        initial = {"name": "Example Tool", "url": "https://example.com/one", "description": "Before", "category": "tools", "starred": False}
        for entry in (initial, dict(initial, name="Updated Tool", url="https://example.com/two", description="After", starred=True)):
            source.write_text(json.dumps(entry), encoding="utf-8")
            self.assertEqual(mod.generate(mod.catalog()), 0)
            generated, = json.loads((self.root / "catalog.json").read_text(encoding="utf-8"))
            for key, value in entry.items():
                self.assertEqual(generated[key], value)
            self.assertEqual(generated["slug"], "sample")
            page = (self.root / "sample/index.html").read_text(encoding="utf-8")
            self.assertIn(entry["name"], page)
            self.assertIn(entry["url"], page)
            self.assertEqual(mod.generate(mod.catalog(), True), 0)

    def test_invalid_app_does_not_block_other_app(self):
        for slug in ("demo", "other"):
            folder = self.root / "configs/apps" / slug
            folder.mkdir(parents=True)
            (folder / "app.json").write_text(json.dumps({"name": slug}))
            (folder / "tools.json").write_text('{"name":"Example","url":"https://example.com/","description":"Test"}' if slug == "demo" else '{}{')
        data = mod.catalog()
        self.assertTrue(next(x for x in data if x["slug"] == "other")["unavailable"])
        self.assertEqual(next(x for x in data if x["slug"] == "example")["platforms"], ["demo"])
        self.assertEqual(len(data), 3)
        self.assertEqual(mod.generate(data), 0)
        self.assertEqual(mod.generate(mod.catalog(), True), 0)

    def test_icon_and_subcategory_flow_from_json_to_pages(self):
        folder = self.root / "configs/apps/demo"
        (folder / "tools").mkdir(parents=True)
        (folder / "app.json").write_text('{"name":"Demo","icon":"5"}')
        (folder / "tools/sample.json").write_text(json.dumps({"name":"Sample","url":"https://example.com/","icon":2,"subcategory":"  Editors  "}))
        items = mod.catalog()
        self.assertEqual(items[0]["icon"], "5")
        self.assertEqual(items[1]["icon"], "2")
        self.assertEqual(items[1]["subcategory"], "Editors")
        self.assertEqual(mod.generate(items), 0)
        self.assertIn('icons.svg#i5', (self.root / "demo/index.html").read_text())
        self.assertIn('icons.svg#i2', (self.root / "sample/index.html").read_text())
        (folder / "tools/sample.json").write_text('{"name":"Sample","url":"https://example.com/","icon":"101"}')
        self.assertNotIn("icon", mod.catalog()[1])

    def test_link_results(self):
        response = MagicMock()
        response.__enter__.return_value.status = 200
        with patch.object(mod, "urlopen", return_value=response):
            self.assertEqual(mod.links([self.item]), 0)
        for code, expected in [(404, 1), (410, 1), (403, 0), (429, 0), (503, 0)]:
            with self.subTest(code=code), patch.object(mod, "urlopen", side_effect=HTTPError(self.item["url"], code, "", {}, None)):
                self.assertEqual(mod.links([self.item]), expected)
        with patch.object(mod, "urlopen", side_effect=URLError("timeout")):
            self.assertEqual(mod.links([self.item]), 0)

if __name__ == "__main__":
    unittest.main()
