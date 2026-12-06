#!/usr/bin/env python3
"""Check internal links in a built Desi World tree (files on disk). Usage: check_links.py <tree>"""
import re, sys
from pathlib import Path
from urllib.parse import urlparse, unquote
root = Path(sys.argv[1])
bad = {}
pages = list(root.rglob("*.html"))
for p in pages:
    t = p.read_text(errors="ignore")
    for href in re.findall(r'(?:href|src)="([^"]+)"', t):
        href = href.replace("&amp;", "&")
        if href.startswith(("mailto:", "tel:", "#", "data:", "javascript:")):
            continue
        if href.startswith(("http://", "https://", "//")):
            if urlparse(href).hostname not in ("desiworld.net", "www.desiworld.net"):
                continue
            u = urlparse(href); path = u.path
        else:
            path = urlparse(href).path
        if not path or path.startswith("/cdn-cgi/"):
            continue
        if not path.startswith("/"):
            path = "/" + str((p.parent.relative_to(root) / path)).lstrip("./")
        path = unquote(path)
        tgt = root / path.lstrip("/")
        ok = (tgt.is_file()) or (tgt / "index.html").is_file() or (path == "/")
        if not ok:
            bad.setdefault(path, set()).add(str(p.relative_to(root)))
for k, v in sorted(bad.items()):
    print("BROKEN", k, "<-", len(v), "pages e.g.", sorted(v)[0])
print(f"pages={len(pages)} broken_targets={len(bad)}")
