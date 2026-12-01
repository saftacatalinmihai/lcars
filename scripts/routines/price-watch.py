#!/usr/bin/env python3
# routine-script: price-watch
# does: reads a number from a shop's public product JSON and prints it as one item when it is under below
# args: url=https-url host:shop.example.net|shop.example.org, field=word, below=number 0..1000000
# env: none
# timeout: 30
# memory: 128M
# writes: none
# output: items
"""The first routine script (docs/design/routines.md 5, 8.3): a price under a
threshold. Run by routines.py as

    python3 -I price-watch.py --url https://shop.example.net/item/42.json --field price --below 80

in a scope with no login and a bare environment. It fetches through the
runner's own guard (routines.fetch: https only, no private or own address,
redirects checked, 20 s, 2 MB), reads `field` of the JSON object (or of its
`product` object), and prints one item - {key, title, link, value} - when the
number is under `below`, nothing when it is not. The item's key holds the
price, so `if:: new` tells of each new price under the line once.

A host is added to the manifest's list by an engineer's reviewed commit, never
from an entry. The hosts here are examples (the repo is public).
"""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True


def number(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip().replace(",", ".")
        try:
            return float("".join(c for c in s if c.isdigit() or c == "."))
        except ValueError:
            return None
    return None


def watch(text, url, field, below):
    """The item line to print (a str), or None when the price is not under."""
    try:
        doc = json.loads(text)
    except ValueError:
        raise SystemExit("the answer is not JSON")
    if isinstance(doc, dict) and isinstance(doc.get("product"), dict):
        doc = doc["product"]
    if not isinstance(doc, dict) or field not in doc:
        raise SystemExit(f"no {field} in the answer")
    price = number(doc[field])
    if price is None:
        raise SystemExit(f"{field} is not a number")
    if price >= below:
        return None
    title = str(doc.get("title") or doc.get("name") or "the item")[:200]
    return json.dumps({"key": f"{field}:{price:g}", "title": title, "link": url, "value": price,
                       "text": f"{title}: {price:g}, under {below:g}"}, ensure_ascii=False)


def main(argv, fetch=None):
    ap = argparse.ArgumentParser(prog="price-watch", allow_abbrev=False)
    ap.add_argument("--url", required=True)
    ap.add_argument("--field", required=True)
    ap.add_argument("--below", required=True, type=float)
    a = ap.parse_args(argv)
    if fetch is None:
        # the runner's fetch guard, from the checkout this file is committed in
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import routines
        try:
            _, text = routines.fetch(a.url)
        except routines.Refused as e:
            raise SystemExit(str(e))
    else:
        _, text = fetch(a.url)
    line = watch(text, a.url, a.field, a.below)
    if line:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
