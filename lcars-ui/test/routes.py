#!/usr/bin/env python3
"""The console's pages and the two lists that make a cold load of one work.

A view the router opens (ROUTES in index.html, and the three parseRel
names besides: entry, new, report) has a url, /ui/<view>/<args>. Inside
the app that is history.pushState and works whatever else is true; a
reload, or the link opened cold, needs two more things:

  - the <head> script's LCARS_ROUTE_ARGS to name it (with how many
    segments may follow), or the base is put at the wrong directory and
    every relative url on the page (sw.js, the icons, the vendor scripts)
    resolves under /ui/<view>/;
  - the server's g_ui_pages (lcars_ui_files.h) to name it, or the path,
    with no file behind it, is a 404.

./queue and ./notes were missing from both until 0.367.x (TODO.md, "the
report viewer"); this holds the three in step, so a view added later
without its two lines fails here.

    python3 test/routes.py     # the lists alone, no server (run.sh's structure stage)

uigzip.py imports routes() and asks a scratch server for every one cold.
"""
import pathlib
import re
import sys

UI = pathlib.Path(__file__).resolve().parent.parent
REPO = UI.parent

# parseRel's names that are not ROUTES' keys (opened before the table is read)
EXTRA = ("entry", "new", "report")


def _block(src, start, what):
    i = src.find(start)
    if i < 0:
        sys.exit(f"routes.py: {what} not found ({start!r})")
    depth = 0
    for j in range(src.index("{", i), len(src)):
        depth += {"{": 1, "}": -1}.get(src[j], 0)
        if depth == 0:
            return src[src.index("{", i) + 1:j]
    sys.exit(f"routes.py: {what} never closes")


def router():
    """The views the router opens: ROUTES' keys and parseRel's extras."""
    src = (UI / "index.html").read_text(encoding="utf-8")
    body = _block(src, "const ROUTES = {", "the router's ROUTES")
    # a key starts a line of the table: `  name: { open: ... }`
    keys = re.findall(r"^\s*([a-z][a-z0-9]*)\s*:\s*\{", body, re.M)
    return sorted(set(keys) | set(EXTRA))


def route_args():
    """LCARS_ROUTE_ARGS, the <head> script's `var A = {...}`: name -> segments."""
    src = (UI / "index.html").read_text(encoding="utf-8")
    body = _block(src, "var A = {", "the <head> script's LCARS_ROUTE_ARGS")
    return {k: int(n) for k, n in re.findall(r'"?([a-z][a-z0-9]*)"?\s*:\s*(\d+)', body)}


def ui_pages():
    """The server's g_ui_pages."""
    src = (REPO / "lcars_ui_files.h").read_text(encoding="utf-8")
    m = re.search(r"g_ui_pages\[\]\s*=\s*\{(.*?)\};", src, re.S)
    if not m:
        sys.exit("routes.py: g_ui_pages not found in lcars_ui_files.h")
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def routes():
    """[(view, segments)] for every view the router opens: what a cold GET is
    asked for. A view LCARS_ROUTE_ARGS lacks is given 0 (and check() fails)."""
    a = route_args()
    return [(v, a.get(v, 0)) for v in router()]


def check():
    views, a, pages = router(), route_args(), ui_pages()
    bad = []
    for v in views:
        if v not in a:
            bad.append(f"{v}: the router opens it, LCARS_ROUTE_ARGS (index.html's <head>) lacks it")
        if v not in pages:
            bad.append(f"{v}: the router opens it, g_ui_pages (lcars_ui_files.h) lacks it: a cold load 404s")
    # the other way: a name in either list the router never opens is a stale line
    for v in sorted(set(a) - set(views)):
        bad.append(f"{v}: in LCARS_ROUTE_ARGS, and the router has no such view")
    for v in sorted(pages - set(views)):
        bad.append(f"{v}: in g_ui_pages, and the router has no such view")
    for b in bad:
        print("  FAIL " + b)
    if bad:
        return False
    print(f"   ok ({len(views)} views in ROUTES, LCARS_ROUTE_ARGS and g_ui_pages)")
    return True


if __name__ == "__main__":
    sys.exit(0 if check() else 1)
