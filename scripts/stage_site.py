"""Copy only public assets and currently configured routes."""
import shutil
import sys
from pathlib import Path
from catalog import ROOT, catalog

dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
for name in ("index.html", "404.html", "catalog.json", "background.js", "motion.css", "CNAME", ".nojekyll"):
    source = ROOT / name
    if source.is_file():
        shutil.copy2(source, dest / name)
for name in ("assets", "collection"):
    shutil.copytree(ROOT / name, dest / name, dirs_exist_ok=True)
for item in catalog():
    slug = item["slug"]
    target = dest / slug
    target.mkdir(exist_ok=True)
    shutil.copy2(ROOT / slug / "index.html", target / "index.html")
    if item.get("kind") == "app" and item.get("icon") is True:
        icon = dest / "configs" / "apps" / slug / "icon.svg"
        icon.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "configs" / "apps" / slug / "icon.svg", icon)
