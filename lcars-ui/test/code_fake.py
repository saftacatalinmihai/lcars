"""The Code view's routes stood in for, for the checks that walk the page
against perf.py's fake API (targets.py, axe.py, keyboard.py). NAME's answers
hold every state of the view worth a look: a changed file, a new one, a binary
one, one hidden, and a long line. ASKERS are two more, each blocked on a question
Number One's Hermes asks as data (hermes_asks.json, made up): a clarify's
three questions and a command's approval."""
import json
import pathlib
import re
from urllib.parse import parse_qs, urlparse

NAME = "fake-c1"
DIFF = ("diff --git a/lcars-ui/index.html b/lcars-ui/index.html\n--- a/lcars-ui/index.html\n+++ b/lcars-ui/index.html\n"
        "@@ -10,4 +10,5 @@ async function engPoll(t = chat) {\n const e = t.eng;\n-const off = e.off;\n"
        "+const off = e && e.off;\n+// a comment, and a string: \"text\" and 12\n if (!e) return;\n")
ROWS = [{"path": "lcars-ui/index.html", "status": "M", "add": 2, "del": 1, "binary": False, "dirty": True, "mtime": 1793900000},
        {"path": "docs/design/a-long-name-of-a-design-note-for-the-narrowest-screen.md", "status": "A", "add": 40, "del": 0,
         "binary": False, "dirty": True, "new": True, "mtime": 1793890000},
        {"path": "lcars-ui/icon.png", "status": "M", "add": 0, "del": 0, "binary": True, "dirty": False, "mtime": 1793880000}]
STOPS = [{"path": "lcars-ui/index.html", "lo": 10, "hi": 12, "say": "The poll reads the engineer first, so a closed thread stops it."},
         {"path": "lcars_engineer.h", "lo": 2, "hi": 2, "say": "The route the tab reads."}]
HERMES = json.loads((pathlib.Path(__file__).parent / "hermes_asks.json").read_text())
ASKERS = {"fake-q1": ("clarify", HERMES["asks"]["clarify"]), "fake-q2": ("approval", HERMES["asks"]["approval"])}
FILE = ["function codePage() {"] + [f"  const line{i} = {i}; // a line" for i in range(2, 60)] + ["}"]


def answer(url):
    """The view's answer for a url, or None when it is not one of its routes."""
    u = urlparse(url)
    q = parse_qs(u.query)
    asker = re.search(r"/engineer/([^/]+)$", u.path)
    if asker and asker.group(1) in ASKERS:
        kind, ask = ASKERS[asker.group(1)]
        return {"name": asker.group(1), "title": "Lt. Asks", "status": "blocked", "session": "s", "past": [], "deploy": {},
                "preview": "", "git": {}, "events": [], "next": 0, "first": 0, "screen": HERMES["screens"][kind], "ask": ask}
    if not re.search(r"/engineer/[^/]+/(changes|diff|file|tour)$", u.path):
        return None
    if u.path.endswith("/tour"):
        return {"name": NAME, "tour": {"at": 1793900000, "hidden": 1, "stops": STOPS}}
    if "commit" in q or "at" in q:
        return {"name": NAME, "commit": (q.get("commit") or q["at"])[0], "subject": "A change", "hidden": 1, "files": ROWS[:1], "over": 0}
    if u.path.endswith("/changes"):
        return {"name": NAME, "rev": "abc123", "base": "main", "base_sha": "a" * 12, "head": "b" * 12, "ahead": 1, "hidden": 1,
                "commits": [{"hash": "b" * 8, "subject": "A change", "time": 1793900000}], "files": ROWS, "over": 0}
    if u.path.endswith("/diff"):
        return {"name": NAME, "path": q["path"][0], "binary": False, "truncated": False, "diff": DIFF}
    if "list" in q:
        return {"name": NAME, "names": [r["path"] for r in ROWS] + ["lcars_engineer.h", "README.md"], "hidden": 1, "truncated": False}
    return {"name": NAME, "path": q["path"][0], "size": 4000, "blob": "c" * 40, "lang": "js", "from": 1, "lines": FILE,
            "total": len(FILE), "cut": [], "ctx": "js"}


def serve(route):
    """For a route on /engineer: the view's own, else the thread's poll."""
    got = answer(route.request.url)
    if got is not None:
        return route.fulfill(content_type="application/json", body=json.dumps(got))
    if route.request.url.split("?")[0].endswith("/engineer"):
        return route.fulfill(json={"engineers": [{"name": NAME, "title": "Lt. Fake", "status": "idle", "git": {"ahead": 1, "dirty": 2}}], "deploy": {}})
    return route.fulfill(json={"name": NAME, "title": "Lt. Fake", "status": "idle", "session": "s", "past": [], "deploy": {}, "preview": "",
                               "git": {"branch": "eng/" + NAME, "base": "main", "ahead": 1, "dirty": 2, "last": "A change", "rev": "abc123"},
                               "events": [], "next": 0, "first": 0})


# each step of the view, as its controls open it: an async script, the page
# made ready first (the key, the feature), the view up before the step
FILE_PATH = "lcars-ui/index.html"


READY = ("localStorage.setItem('lcars.deck.engkey', JSON.stringify('k'));"
         "if (typeof feat !== 'undefined' && feat.map) feat.map.set('engineers', { on: true, needs: [] });")


def script(step=""):
    return f"(async () => {{ {READY} await openCode('{NAME}'); {step} }})()"


# an asker's thread opened, its card up from the first poll
QUESTION, APPROVAL = (f"(() => {{ {READY} chatsOpen(engThread('{n}', 'Lt. Asks').id); }})()" for n in ASKERS)


LIST = script()
DIFF_JS = script(f"await codOpenDiff('{FILE_PATH}');")
PICKED = script(f"await codOpenDiff('{FILE_PATH}'); codSelect(10, 11);")
FILE_JS = script(f"await codOpenFile('{FILE_PATH}');")
COMMITS = script("codTab('commits');")
COMMIT = script(f"await codCommit('{'b' * 8}');")
TOUR = script("codTab('tour'); await codTourFetch();")
STOP = script("await codTourFetch(); codTab('tour'); codStopGo(0);")
# a hunk just landed while following, then the head paused with some new
FOLLOW = script(f"await codOpenDiff('{FILE_PATH}'); codFollow(true); cod.view.rows.forEach(r => {{ r.l = true; }}); codWatch();")
PAUSED = script(f"await codOpenDiff('{FILE_PATH}'); codFollow(true); codFollowPause(); cod.fol.n = 12; codChrome();")
# the band: Number One's review, a commit behind; and the view pinned to it
REVIEW_ROW = "st.all.push({ id: 999001, kind: 'no1_review', title: 'Review of ' + cod.name + ' at bbbbbbbb: changes', created_at_utc: '2026-11-05 10:40:00' });"
REVIEW = script(f"{REVIEW_ROW} cod.rev = codReview(); codChrome();")
PINNED = script(f"{REVIEW_ROW} cod.rev = codReview(); await codCommit('bbbbbbbb', {{ at: true }});")
SHEET = script(f"await codOpenDiff('{FILE_PATH}'); codSelect(10, 10); codSheet('ask', codQuoteNow());")
