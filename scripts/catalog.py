#!/usr/bin/env python3
"""Maintain Kyro's static resource pages; Python 3.10+, no dependencies."""
import argparse
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent.parent
RESERVED = {"collection", "scripts", "assets", "support", "404", "tests", "configs"}

class MalformedJSON(ValueError):
    """A syntactically invalid configuration file."""

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        hint = " Use one JSON array of objects, or put each object in its own tools/<slug>.json file." if exc.msg == "Extra data" else ""
        raise MalformedJSON(f"{path.relative_to(ROOT)}:{exc.lineno}:{exc.colno}: {exc.msg}.{hint}") from exc
    except (ValueError, OSError) as exc:
        raise ValueError(f"{path.relative_to(ROOT)}: {exc}") from exc

def slug_from_name(name):
    if not isinstance(name, str):
        return ""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")

def icon_id(value):
    """Stable icon IDs; booleans still indicate an app's SVG file."""
    if type(value) is int:
        value = str(value)
    return value if isinstance(value, str) and re.fullmatch(r"(?:[1-9]|[1-9][0-9]|100)", value) else None

def icon_markup(value, class_name):
    return (f'<svg class="{class_name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'<use href="../assets/icons.svg#i{value}"/></svg>') if icon_id(value) else ""

def starred_flag(value, source):
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"
    raise ValueError(f"{source}: starred must be true or false")

def read_tools(path):
    """Accept a single object, a JSON array, or a stream of complete objects."""
    try:
        text = path.read_text(encoding="utf-8-sig")
        decoder = json.JSONDecoder()
        records = []
        pos = 0
        while True:
            while pos < len(text) and text[pos].isspace():
                pos += 1
            if pos == len(text):
                return records
            value, pos = decoder.raw_decode(text, pos)
            if isinstance(value, list):
                records.extend(value)
            elif isinstance(value, dict):
                records.append(value)
            else:
                raise ValueError("Expected a tool object or array")
    except json.JSONDecodeError as exc:
        raise MalformedJSON(f"{path.relative_to(ROOT)}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc
    except (ValueError, OSError) as exc:
        raise ValueError(f"{path.relative_to(ROOT)}: {exc}") from exc

def tool_files(folder, default_category="general", platform=None):
    items = []
    paths = sorted(p for p in folder.glob("*.json") if p.name != "app.json")
    paths.extend(sorted((folder / "tools").rglob("*.json")))
    for path in paths:
        records = read_tools(path)
        for item in records:
            if (len(records) == 1 and path.parent != folder
                    and isinstance(item, dict) and "slug" not in item):
                item = dict(item, slug=path.stem)
            items.append((item, path))
    result = []
    for raw, source in items:
        if not isinstance(raw, dict):
            raise ValueError(f"{source.relative_to(ROOT)}: each tool must be an object")
        item = dict(raw)
        item.setdefault("slug", slug_from_name(item.get("name")))
        item.setdefault("category", default_category)
        if isinstance(item["category"], str):
            item["category"] = item["category"].strip().lower()
            if item["category"] == "software":
                item["category"] = "tools"
            if item["category"] == "discovery":
                item["category"] = "general"
        item["starred"] = starred_flag(item.get("starred", False), source.relative_to(ROOT))
        item["kind"] = "tool"
        if platform:
            item["platforms"] = [platform]
        result.append(item)
    return result

def catalog():
    config = ROOT / "configs"
    if config.is_dir():
        data = tool_files(config)
        order = ["steam", "discord", "spotify", "roblox", "youtube"]
        app_root = config / "apps"
        for folder in sorted(app_root.iterdir() if app_root.is_dir() else [], key=lambda p: (order.index(p.name) if p.name in order else 99, p.name)):
            if not folder.is_dir() or folder.name.startswith("."):
                continue
            app = read_json(folder / "app.json")
            if not isinstance(app, dict):
                raise ValueError(f"{folder.name}/app.json must contain an object")
            app.setdefault("category", "tools")
            if isinstance(app["category"], str):
                app["category"] = app["category"].strip().lower()
                if app["category"] == "software":
                    app["category"] = "tools"
                elif app["category"] == "discovery":
                    app["category"] = "general"
            app.setdefault("featured", False)
            if not isinstance(app["featured"], bool):
                raise ValueError(f"{folder.name}: featured must be true or false")
            record = dict(app, slug=folder.name, kind="app", icon=icon_id(app.get("icon")) or (folder / "icon.svg").is_file())
            data.append(record)
            try:
                data.extend(tool_files(folder, app["category"], folder.name))
            except MalformedJSON as exc:
                record["unavailable"] = True
                print(f"WARNING: {folder.name} tools temporarily unavailable: {exc}", file=sys.stderr)
    else:
        data = read_json(ROOT / "catalog.json")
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
        if "subcategory" in item:
            if not isinstance(item["subcategory"], str):
                raise ValueError(f"{slug}: subcategory must be text")
            item["subcategory"] = item["subcategory"].strip()[:80]
        if "icon" in item:
            chosen = icon_id(item["icon"])
            if chosen:
                item["icon"] = chosen
            elif item.get("kind") != "app" or not isinstance(item["icon"], bool):
                item.pop("icon")
        if "description" in item and not isinstance(item["description"], str):
            raise ValueError(f"{slug}: description must be text")
        if "tags" in item and (not isinstance(item["tags"], list) or any(not isinstance(tag, str) for tag in item["tags"])):
            raise ValueError(f"{slug}: tags must be an array of strings")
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
            icon = "../configs/apps/" + item["slug"] + "/icon.svg" if item.get("icon") is True else {"steam": "steam.svg", "discord": "discord.svg"}.get(item["slug"])
            src = icon if icon and icon.startswith("../") else "../assets/" + icon if icon else ""
            values["MARK"] = icon_markup(item.get("icon"), "platform-logo") or (f'<img class="platform-logo" src="{src}" width="48" height="48" alt="">' if src else "")
        else:
            template = Path(__file__).with_name("resource-template.html").read_text(encoding="utf-8")
            values["URL"] = html.escape(item["url"], quote=True)
            values["MARK"] = icon_markup(item.get("icon"), "resource-icon")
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
