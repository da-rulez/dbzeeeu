#!/usr/bin/env python3
"""Tell Bing, Yandex, Seznam and Naver (IndexNow) about every URL in sitemap.xml.

ChatGPT search and Copilot answer from Bing's index, so this is the fast path
into AI answers. The key file <key>.txt sits in the site root (it is public by
design: it only proves we own dbzee.eu). Run after a deploy:
    python tools/indexnow.py
"""
import json, pathlib, re, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
key_file = next(p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt", p.name))
key = key_file.stem
urls = re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))
body = json.dumps({"host": "dbzee.eu", "key": key, "keyLocation": f"https://dbzee.eu/{key}.txt",
                   "urlList": urls[:10000]}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                             headers={"Content-Type": "application/json; charset=utf-8",
                                      "User-Agent": "dbzee-site-indexnow/1.0"})
with urllib.request.urlopen(req, timeout=30) as r:
    print(f"IndexNow: {r.status} for {len(urls)} urls")
