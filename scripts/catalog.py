#!/usr/bin/env python3
"""Maintain Kyro's static resource pages; Python 3.10+, no dependencies."""
import argparse
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent.parent
RESERVED = {"collection", "scripts", "assets", "support", "404", "tests", "configs"}

def catalog():
    config = ROOT / "configs"
    if config.is_dir():
        data = json.loads((config / "tools.json").read_text(encoding="utf-8"))
        for folder in sorted((config / "apps").iterdir(), key=lambda p: (["steam", "discord", "spotify", "roblox", "youtube"].index(p.name) if p.name in ["steam", "discord", "spotify", "roblox", "youtube"] else 99, p.name)):
            if not folder.is_dir() or not (folder / "app.json").is_file():
                continue
            app = json.loads((folder / "app.json").read_text(encoding="utf-8"))
            data.append(dict(app, slug=folder.name, kind="app", icon=(folder / "icon.svg").is_file()))
            for tool in json.loads((folder / "tools.json").read_text(encoding="utf-8")):
                data.append(dict(tool, platforms=[folder.name]))
    else:
        data = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Catalog must be a list")
    seen = set()
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("Invalid entry")
        for key in ("slug", "name", "category"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"Missing or invalid {key}")
        slug = item["slug"]
        if len(slug) > 100 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in RESERVED or slug in seen:
            raise ValueError(f"Invalid, reserved or duplicate slug: {slug}")
        seen.add(slug)
        kind = item.get("kind", "tool")
        if kind not in ("tool", "app"):
            raise ValueError(f"Invalid kind: {slug}")
        platforms = item.get("platforms", [])
        if not isinstance(platforms, list) or any(not isinstance(p, str) for p in platforms) or len(set(platforms)) != len(platforms):
            raise ValueError(f"Invalid platforms: {slug}")
        if kind == "app":
            if platforms:
                raise ValueError(f"App collections cannot belong to another app: {slug}")
            continue
        destination = item.get("url")
        if not isinstance(destination, str) or not destination:
            raise ValueError(f"Missing or invalid url: {slug}")
        url = urlsplit(destination)
        if url.scheme != "https" or not url.hostname or url.username or url.password or any(c.isspace() or ord(c)<32 for c in destination):
            raise ValueError(f"Invalid HTTPS URL: {slug}")
    apps = {item["slug"] for item in data if item.get("kind") == "app"}
    for item in data:
        if not set(item.get("platforms", [])).issubset(apps):
            raise ValueError(f"Unknown app collection: {item['slug']}")
    return data

def generate(items, check=False):
    changed = 0
    if (ROOT / "configs").is_dir():
        target = ROOT / "catalog.json"
        content = json.dumps(items, indent=2, ensure_ascii=False) + "\n"
        if not target.exists() or target.read_text(encoding="utf-8") != content:
            changed += 1
            if not check:
                target.write_text(content, encoding="utf-8")
    for item in items:
        path = ROOT / item["slug"] / "index.html"
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"Refusing symlink: {path}")
        values = {"NAME": html.escape(item["name"]), "SLUG": item["slug"]}
        if item.get("kind") == "app":
            template = Path(__file__).with_name("platform-template.html").read_text(encoding="utf-8")
            icon = "../configs/apps/" + item["slug"] + "/icon.svg" if item.get("icon") else {"steam": "steam.svg", "discord": "discord.svg"}.get(item["slug"])
            src = icon if icon and icon.startswith("../") else "../assets/" + icon if icon else ""
            values["MARK"] = f'<img class="platform-logo" src="{src}" width="48" height="48" alt="">' if src else ""
        else:
            template = Path(__file__).with_name("resource-template.html").read_text(encoding="utf-8")
            values["URL"] = html.escape(item["url"], quote=True)
        page = re.sub(r"\{\{(NAME|SLUG|URL|MARK)\}\}", lambda m: values[m[1]], template)
        if path.exists() and path.read_text(encoding="utf-8") == page:
            continue
        changed += 1
        print(("STALE " if check else "WRITE ") + str(path.relative_to(ROOT)))
        if not check:
            path.parent.mkdir(exist_ok=True)
            path.write_text(page, encoding="utf-8")
    print(f"{changed} page(s) {'out of date' if check else 'updated'}")
    return int(check and changed > 0)

def links(items):
    broken = 0
    for item in items:
        if item.get("kind") == "app":
            continue
        try:
            request = Request(item["url"], headers={"User-Agent": "Kyro-Link-Check/1.0", "Range": "bytes=0-1023"})
            with urlopen(request, timeout=15) as response:
                print(f"OK {response.status} {item['slug']}")
        except HTTPError as exc:
            if exc.code in (404, 410):
                broken += 1
                print(f"BROKEN {exc.code} {item['slug']}")
            else:
                print(f"REVIEW HTTP {exc.code} {item['slug']}")
        except (URLError, OSError, ValueError) as exc:
            print(f"REVIEW {item['slug']}: {exc}")
    print(f"{broken} confirmed missing destination(s); review other failures manually.")
    return int(broken > 0)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["generate", "check", "links"])
    args = parser.parse_args()
    try:
        items = catalog()
        return links(items) if args.command == "links" else generate(items, args.command == "check")
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
