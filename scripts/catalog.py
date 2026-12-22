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
TEMPLATE = "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>{{NAME}} | kyro.</title><style>*{box-sizing:border-box}body{margin:0;background:#030204;color:#ededed;font-family:Arial,Helvetica,sans-serif;min-height:100svh;display:grid;place-items:center;overflow-x:hidden}.bg{position:fixed;inset:0;z-index:-1;width:100%;height:100%}.brand{position:absolute;top:24px;left:25px;color:inherit;text-decoration:none;font-size:24px;font-weight:700;letter-spacing:-1px}main{text-align:center;padding:24px;max-width:100%}h1{font-size:36px;letter-spacing:-1.2px;font-weight:600;margin:0 0 17px;overflow-wrap:anywhere}.open{display:inline-flex;align-items:center;justify-content:center;gap:12px;width:90px;height:36px;border-radius:18px;background:#ededed;color:#111;text-decoration:none;font-size:14px;font-weight:500}.open:hover{background:white}.open:focus-visible,a:focus-visible{outline:2px solid #b88cff;outline-offset:4px}.links{display:grid;gap:12px}.links a{color:inherit} @media(prefers-reduced-motion:no-preference){.wave{animation:drift 18s ease-in-out infinite alternate}@keyframes drift{to{transform:translate(18px,-12px)}}}</style><link rel=\"stylesheet\" href=\"../motion.css\"><body><svg class=\"bg\" viewBox=\"0 0 600 360\" preserveAspectRatio=\"xMidYMid slice\" aria-hidden=\"true\"><defs><radialGradient id=\"glow\"><stop stop-color=\"#6325a3\"/><stop offset=\".48\" stop-color=\"#2c104b\"/><stop offset=\"1\" stop-color=\"#030204\" stop-opacity=\"0\"/></radialGradient><filter id=\"soft\"><feGaussianBlur stdDeviation=\"24\"/></filter></defs><rect width=\"600\" height=\"360\" fill=\"#030204\"/><g class=\"wave\" filter=\"url(#soft)\"><ellipse cx=\"340\" cy=\"285\" rx=\"350\" ry=\"105\" fill=\"url(#glow)\" transform=\"rotate(-15 340 285)\"/><path d=\"M-60 310 Q130 100 320 230 T680 120\" stroke=\"#411675\" stroke-width=\"38\" fill=\"none\" opacity=\".65\"/></g></svg><a class=\"brand\" href=\"../\">kyro.</a><main><h1>{{NAME}}</h1><a class=\"open\" href=\"{{URL}}\">Open <svg width=\"12\" height=\"12\" viewBox=\"0 0 12 12\" aria-hidden=\"true\"><path d=\"M2 10L10 2M3 2H10V9\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg></a></main><script src=\"../background.js\"></script></body></html>"
RESERVED = {"collection", "scripts", "assets", "support", "404", "tests"}

def catalog():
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
    for item in items:
        path = ROOT / item["slug"] / "index.html"
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"Refusing symlink: {path}")
        values = {"NAME": html.escape(item["name"]), "SLUG": item["slug"]}
        if item.get("kind") == "app":
            template = Path(__file__).with_name("platform-template.html").read_text(encoding="utf-8")
        else:
            template = TEMPLATE
            values["URL"] = html.escape(item["url"], quote=True)
        page = re.sub(r"\{\{(NAME|SLUG|URL)\}\}", lambda m: values[m[1]], template)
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
