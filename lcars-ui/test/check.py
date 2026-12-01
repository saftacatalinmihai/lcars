#!/usr/bin/env python3
"""Structural sanity checks for the single-file LCARS UI."""
import re, sys
from html.parser import HTMLParser

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
src = open(path, encoding="utf-8").read()
problems = []

# ---------- pull out the blocks ----------
style = "\n".join(re.findall(r"<style>(.*?)</style>", src, re.S))
script = "\n".join(re.findall(r"<script>(.*?)</script>", src, re.S))
markup = re.sub(r"<style>.*?</style>", "", src, flags=re.S)
markup = re.sub(r"<script>.*?</script>", "", markup, flags=re.S)

# ---------- JS: strip literals, then balance ----------
PREV_REGEX_OK = set("(,=:[!&|?{};+-*%~^<>") | {"return","typeof","instanceof","in","of","new",
                                               "delete","void","case","do","else","yield","await"}
def strip_js(s):
    out, i, n = [], 0, len(s)
    prev_sig = ""      # last significant token
    while i < n:
        c = s[i]
        if c == "/" and i + 1 < n and s[i+1] == "/":
            j = s.find("\n", i); i = n if j < 0 else j; continue
        if c == "/" and i + 1 < n and s[i+1] == "*":
            j = s.find("*/", i + 2); i = n if j < 0 else j + 2; out.append(" "); continue
        if c in "\"'":
            q, j = c, i + 1
            while j < n:
                if s[j] == "\\": j += 2; continue
                if s[j] == q: break
                j += 1
            if j >= n: problems.append(f"JS: unterminated {q} string near offset {i}")
            i = j + 1; out.append('""'); prev_sig = '""'; continue
        if c == "`":
            j, depth = i + 1, 0
            while j < n:
                if s[j] == "\\": j += 2; continue
                if s[j] == "$" and j + 1 < n and s[j+1] == "{":
                    # recurse through the interpolation so its braces still count
                    k, d = j + 2, 1
                    while k < n and d:
                        if s[k] == "{": d += 1
                        elif s[k] == "}": d -= 1
                        elif s[k] in "\"'`":
                            q2 = s[k]; k += 1
                            while k < n and s[k] != q2:
                                if s[k] == "\\": k += 1
                                k += 1
                        k += 1
                    out.append("(" + strip_js(s[j+2:k-1]) + ")")
                    j = k; continue
                if s[j] == "`": break
                j += 1
            if j >= n: problems.append(f"JS: unterminated template literal near offset {i}")
            i = j + 1; out.append('""'); prev_sig = '""'; continue
        if c == "/":
            # regex literal only where a value may start.  Only the last token
            # before the slash decides that, so walk back just far enough to
            # hold one -- joining the whole output here made the scan quadratic.
            buf, got = [], 0
            for k in range(len(out) - 1, -1, -1):
                buf.append(out[k])
                got += len(out[k].strip())
                if got >= 24: break
            tail = "".join(reversed(buf)).rstrip()
            m = re.search(r"[A-Za-z_$]+$", tail)
            last = m.group(0) if m else (tail[-1] if tail else "(")
            if last in PREV_REGEX_OK or (tail and tail[-1] in "(,=:[!&|?{};+-*%~^<>"):
                j, inclass = i + 1, False
                while j < n:
                    if s[j] == "\\": j += 2; continue
                    if s[j] == "[": inclass = True
                    elif s[j] == "]": inclass = False
                    elif s[j] == "/" and not inclass: break
                    elif s[j] == "\n": break
                    j += 1
                if j < n and s[j] == "/":
                    i = j + 1
                    while i < n and s[i].isalpha(): i += 1
                    out.append("R"); continue
        out.append(c); i += 1
    return "".join(out)

bare = strip_js(script)
pairs = {")": "(", "]": "[", "}": "{"}
stack, line = [], 1
for idx, ch in enumerate(bare):
    if ch == "\n": line += 1
    elif ch in "([{": stack.append((ch, line))
    elif ch in ")]}":
        if not stack or stack[-1][0] != pairs[ch]:
            problems.append(f"JS: unbalanced '{ch}' at script line ~{line}")
            break
        stack.pop()
if stack:
    problems.append(f"JS: {len(stack)} unclosed {[f'{c} @~{l}' for c, l in stack[-5:]]}")

# ---------- CSS balance ----------
css = re.sub(r"/\*.*?\*/", "", style, flags=re.S)
if css.count("{") != css.count("}"):
    problems.append(f"CSS: {css.count('{')} '{{' vs {css.count('}')} '}}'")

# ---------- ids: declared vs referenced ----------
declared = set(re.findall(r'\bid="([^"]+)"', src))
declared |= set(re.findall(r"\.id\s*=\s*[\"']([^\"']+)[\"']", script))
# the dialog frame types the ids it is given (frame()'s opts: the Close's,
# the chats pane's back button and status span)
declared |= set(re.findall(r'\b(?:close|stat)\s*:\s*"([A-Za-z0-9_-]+)"', script))
declared |= set(re.findall(r'\bback\s*:\s*\{\s*id\s*:\s*"([A-Za-z0-9_-]+)"', script))
referenced = set(re.findall(r'\$\("#([A-Za-z0-9_-]+)"\)', script))
referenced |= set(re.findall(r'getElementById\("([^"]+)"\)', script))
missing = sorted(referenced - declared)
if missing:
    problems.append("JS references ids never declared: " + ", ".join(missing))

# ---------- css id selectors that exist nowhere ----------
css_ids = set(re.findall(r"#([A-Za-z][A-Za-z0-9_-]*)", css))
orphan = sorted(i for i in css_ids - declared if not re.fullmatch(r"[0-9a-fA-F]{3,8}", i))
if orphan:
    problems.append("CSS selects ids never declared: " + ", ".join(orphan))

# ---------- markup balance ----------
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","source","track","wbr"}
class P(HTMLParser):
    def __init__(self): super().__init__(); self.stack = []
    def handle_starttag(self, tag, attrs):
        if tag not in VOID: self.stack.append((tag, self.getpos()[0]))
    def handle_endtag(self, tag):
        if tag in VOID: return
        if not self.stack: problems.append(f"HTML: stray </{tag}>"); return
        if self.stack[-1][0] != tag:
            problems.append(f"HTML: </{tag}> closes <{self.stack[-1][0]}> opened line {self.stack[-1][1]}")
            return
        self.stack.pop()
p = P(); p.feed(markup)
if p.stack: problems.append("HTML: unclosed " + str(p.stack[-5:]))

# ---------- duplicate ids ----------
# only static markup: #dlg.innerHTML is rewritten per dialog, so the same id in
# two different dialog templates is one id at a time, not a duplicate
all_ids = re.findall(r'\bid="([^"]+)"', markup)
dupes = sorted({i for i in all_ids if all_ids.count(i) > 1})
if dupes: problems.append("duplicate id attributes: " + ", ".join(dupes))

# ---------- no contact words on a text field (iOS AutoFill Contact) ----------
# iOS Safari ignores autocomplete="off" and classifies the page's fields
# itself. The classifier is Safari's own, not WebKit's open source; what WebKit
# hands it for the focused field is its <label>'s text, title, aria-label,
# placeholder, value and autocomplete token (FocusedElementInformation, filled
# in WebPageIOS.mm's focusedElementInformation), and its injected bundle reads
# the rest of the DOM. One field it takes for a contact's (a job "title", a
# "name", a phone's "number" or "call", a message's "to <someone>") makes the
# formless page a contact form, and the keyboard then offers AutoFill Contact
# (the captain's own card) instead of word prediction on every text field, the
# entry's body included (0.241.1, 0.256.3, again in 0.311: Rooms' composer).
# A dialog's markup stays in the page after it closes (closeOv), so a field
# anywhere in the file counts, open or not. So, for every <input> and
# <textarea> the file can render (the script's templates included; a ${...}
# counts by the string literals in it), and every one made by createElement:
#  1. no contact word in its id, name, placeholder, aria-label, title or the
#     label or text before it - the whole class: a person's names and titles,
#     an organisation, the ways to reach one (mail, phone, number, call), an
#     address, a birthday, an account or a recipient;
#  2. no placeholder, aria-label or title addressing someone: "to ${who}",
#     "Reply to " + who, a placeholder set in the script to "to " + a name -
#     a message box with its recipient is a contact field to Safari;
#  3. the opt-out Safari is known to honour: a name starting "search" with no
#     dash in it (a dashed name is a phone field to Safari) on every text
#     field. There is no <form>, so the name is sent nowhere.
# A login's fields are the exception, and say so: autocomplete="username" or
# a password token.
# docs/design/editor.md, "AutoFill Contact", has the sources.
CONTACT = ("name nick first last surname given family middle honorific title job "
           "company organisation organization org department email mail phone tel "
           "telephone mobile cell fax number call caller sms address street city town zip postal postcode "
           "province state country region birthday bday sex gender contact location "
           "user username login account member person people recipient sender addressee cc bcc").split()
# inside an id or a name words run together (cpname): the unmistakable ones
# are looked for anywhere in it
CONTACT_IN = ("name title email phone address street city country company organi "
              "postal zip surname birth contact call number user login account person recipient").split()
NOT_TEXT = {"checkbox", "radio", "file", "range", "hidden", "button", "color", "submit", "reset", "image"}
# what the name rule (3) covers: the keyboard's text fields, not the pickers
NAMED = {"", "text", "search", "url"}
CREDENTIAL = {"username", "current-password", "new-password", "one-time-code"}
# a literal that ends addressing someone, the name to follow: "to " + who, `to ${who}`
ADDRESSED = re.compile(r"\bto\s*(?:\$\{|\"\s*\+|'\s*\+)", re.I)

def lits(v):
    return re.sub(r"\$\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}",
                  lambda m: " ".join(re.findall(r'"([^"]*)"', m.group(1))), v)

def words(v):
    v = re.sub(r"([a-z])([A-Z])", r"\1 \2", lits(v)).lower()
    return re.findall(r"[a-z]+", v)

def contact_hits(v, joined=False):
    ws = words(v)
    hit = {w for w in CONTACT for x in ws if x == w or (len(w) > 3 and x.startswith(w))}
    if joined:
        hit |= {w for w in CONTACT_IN for x in ws if w in x}
    return sorted(hit)

def attr(tag, a):
    m = re.search(r'\s' + a + r'\s*=\s*"((?:[^"$]|\$\{[^}]*\})*)"', tag)
    return m.group(1) if m else ""

def search_name(v):
    return bool(re.fullmatch(r"search[A-Za-z0-9_]*(?:\$\{[^}]*\}[A-Za-z0-9_]*)*", v))

# a field written in a comment (a "<input capture>" in prose) is no field
quiet = [m.span() for m in re.finditer(r"<!--.*?-->|/\*.*?\*/|^\s*//[^\n]*", src, re.S | re.M)]
def in_comment(at):
    return any(a <= at < b for a, b in quiet)

label_for = {m.group(1): m.group(2) for m in
             re.finditer(r'<label\b[^>]*\bfor="([^"]+)"[^>]*>(.*?)</label>', src, re.S)}
fields = 0
for m in re.finditer(r"<(input|textarea)\b(?:[^>\"]|\"(?:[^\"$]|\$\{[^}]*\})*\")*>", src):
    tag, at = m.group(0), src.count("\n", 0, m.start()) + 1
    kind = attr(tag, "type").lower() if tag.startswith("<input") else ""
    if kind in NOT_TEXT or in_comment(m.start()):
        continue
    fields += 1
    # a login's own fields say so (Config's basic auth): WebKit takes them for
    # credentials (AutofillElements), the Passwords key, not a contact
    if attr(tag, "autocomplete") in CREDENTIAL:
        continue
    fid = attr(tag, "id")
    # the text a person reads beside it: its <label for>, the label it sits
    # in, or the text just before it, back to the last tag that is no label
    before = src[max(0, m.start() - 300):m.start()]
    before = re.sub(r"<!--.*?-->|^(?:(?!<!--).)*?-->", " ", before, flags=re.S)
    # back to the last other field, the end of a block or of a template (a `)
    before = re.split(r"<(?:input|textarea|button|select)\b[^>]*>|</(?:button|select|textarea|h2|div|p|section|summary)>|`|;\n",
                      before)[-1]
    near = re.sub(r"<[^>]*>", " ", re.sub(r"\$\{[^}]*\}", lambda x: lits(x.group(0)), before))[-120:]
    seen = {"id": contact_hits(fid, True), "name": contact_hits(attr(tag, "name"), True),
            "placeholder": contact_hits(attr(tag, "placeholder")),
            "aria-label": contact_hits(attr(tag, "aria-label")),
            "title": contact_hits(attr(tag, "title")),
            "label": contact_hits(label_for.get(fid, "") + " " + near)}
    bad = [f"{k} ({', '.join(v)})" for k, v in seen.items() if v]
    bad += [f"{k} addresses someone" for k in ("placeholder", "aria-label", "title")
            if ADDRESSED.search(attr(tag, k))]
    if kind in NAMED and not search_name(attr(tag, "name")):
        bad.append(f'no name="search…" (got {attr(tag, "name") or "none"!r})')
    if bad:
        problems.append(f"line {at}: a text field iOS may read as a contact form: "
                        + "; ".join(bad) + " - " + " ".join(tag.split())[:120])
# a field made by createElement: what its next lines give it
for m in re.finditer(r'(\w+) = document\.createElement\("(input|textarea)"\);', src):
    v, at = m.group(1), src.count("\n", 0, m.start()) + 1
    if in_comment(m.start()):
        continue
    body = "\n".join(src[m.end():].split("\n")[1:16])
    said = re.findall(r'\b' + v + r'\.(?:id|name|placeholder|title)\s*=\s*"([^"]*)"', body)
    said += re.findall(r'\b' + v + r'\.setAttribute\("(?:id|name|placeholder|aria-label|title)",\s*"([^"]*)"', body)
    hits = sorted({w for x in said for w in contact_hits(x, True)})
    named = re.search(r'\b' + v + r'\.name\s*=\s*"([^"]*)"', body)
    kind = re.search(r'\b' + v + r'\.type\s*=\s*"([^"]*)"', body)
    fields += 1
    bad = [f"a contact word ({', '.join(hits)})"] if hits else []
    if (kind.group(1) if kind else "") in NAMED and not (named and search_name(named.group(1))):
        bad.append('no name="search…"')
    if bad:
        problems.append(f"line {at}: a field made in the script iOS may read as a contact form: " + "; ".join(bad))
# a placeholder the script sets later (a box's "to <whoever>"): every one in
# the file, whichever field it lands on - fields are all a placeholder is for
for m in re.finditer(r'\.placeholder\s*=\s*([^;\n]+)|setAttribute\("placeholder",\s*([^;\n]+)', script):
    v = m.group(1) or m.group(2)
    at = src.count("\n", 0, src.find(m.group(0))) + 1
    hits = sorted({w for x in re.findall(r'"([^"]*)"', v) for w in contact_hits(x)})
    bad = ([f"a contact word ({', '.join(hits)})"] if hits else []) + (["addresses someone"] if ADDRESSED.search(v) else [])
    if bad:
        problems.append(f"line {at}: a placeholder set in the script iOS may read as a contact field: "
                        + "; ".join(bad) + " - " + m.group(0).strip()[:100])

# ---------- the page's connect-src names every outside service it calls ----------
# (the "csp" block in the head): a fetch, a WebSocket or a tile kept offline
# to a host not in CSP_CONNECT is refused by the browser, so a new service
# must be named there. Hosts only linked to (an attribution, a placeholder)
# are listed here as such.
LINK_ONLY = {"fonts.googleapis.com", "fonts.gstatic.com", "www.rainviewer.com", "www.openstreetmap.org",
             "www.google.com", "waymarkedtrails.org", "opentopomap.org", "mapy.com", "your-journal-server",
             "lcars.offline",
             # the MCP door's URL, shown in Connected apps' empty state for the captain to give an app (capDoorUrl)
             "lcars-mcp",
             # the Share sheet's composers (social-publish.md 1.11): tabs opened by a tap, never fetched
             "news.ycombinator.com", "www.reddit.com", "x.com", "bsky.app", "www.linkedin.com", "www.threads.net"}
# Hosts the page names that it never draws a picture from: its APIs (JSON,
# a WebSocket, a tile cache filled by fetch) and its links. A host that
# gives pictures goes in index.html's CSP_IMG instead (img-src), or its
# images are refused.
NO_IMG = LINK_ONLY | {"api.deepgram.com", "api.open-meteo.com", "archive-api.open-meteo.com", "feeds.meteoalarm.org",
                      "api.rainviewer.com", "nominatim.openstreetmap.org", "brouter.de", "maps.mail.ru",
                      "overpass-api.de", "overpass.kumi.systems",
                      # the front door's call: LiveKit's signalling (front-door.md 10)
                      "livekit.rtc.elevenlabs.io"}
csp = re.search(r"const CSP_CONNECT = \[(.*?)\];", src, re.S)
if path.endswith("index.html"):
    if not csp:
        problems.append("the csp block's CSP_CONNECT list is missing from the head")
    else:
        allowed = set(re.findall(r'"(?:https|wss)://([^"/]+)"', csp.group(1)))
        used = set(re.findall(r"(?:https|wss)://([a-zA-Z0-9.-]*[a-zA-Z])", src))
        # a host the page only draws pictures from (CSP_IMG) needs no connect-src
        img0 = re.search(r"const CSP_IMG = \[(.*?)\];", src, re.S)
        img_only = set(re.findall(r'"https://([^"/]+)"', img0.group(1))) if img0 else set()
        for h in sorted(used - allowed - LINK_ONLY - img_only):
            problems.append(f"{h}: called by the page but not in the csp block's CSP_CONNECT "
                            "(add it there, or to check.py's LINK_ONLY if it is only a link)")
        # img-src: every host the page names (or connects to) is either one
        # it draws pictures from, in CSP_IMG, or said here never to be one;
        # a new host is one or the other before it ships. And a host in an
        # image's place in the source (a tile url, an <img src> or a CSS
        # url() written with it) must be in CSP_IMG whatever this list says.
        img = re.search(r"const CSP_IMG = \[(.*?)\];", src, re.S)
        if not img:
            problems.append("the csp block's CSP_IMG list is missing from the head")
        else:
            imgs = set(re.findall(r'"https://([^"/]+)"', img.group(1)))
            for h in sorted((used | allowed) - imgs - NO_IMG):
                problems.append(f"{h}: named by the page but neither in the csp block's CSP_IMG (it draws "
                                "pictures from it) nor in check.py's NO_IMG (it never does)")
            for h in sorted(imgs & NO_IMG):
                problems.append(f"{h}: in both CSP_IMG and check.py's NO_IMG")
            spots = set(re.findall(r"https://([a-zA-Z0-9.-]*[a-zA-Z])[^\s\"'`]*\{z\}", src))
            spots |= set(re.findall(r"<img[^>]*\ssrc=[\"']https://([a-zA-Z0-9.-]*[a-zA-Z])", src))
            spots |= set(re.findall(r"url\(\s*[\"']?https://([a-zA-Z0-9.-]*[a-zA-Z])", src))
            for h in sorted(spots - imgs):
                problems.append(f"{h}: the page loads an image from it (a tile url, an <img src>, a url()) "
                                "but it is not in the csp block's CSP_IMG")

# ---------- no name declared twice at the top level ----------
# A second `function x` in the page's one script silently replaces the
# first everywhere (the front door's fdOpen did that to New's dial in
# development, and QuickJS then failed the suite at load with an unrelated
# "'navigator' is read-only"). A top-level const/let twice is a parse error
# the parse stage finds; a function twice is not, so it is found here.
tops = re.findall(r"^(?:async\s+)?function\*?\s+([A-Za-z_$][\w$]*)\s*\(", script, re.M)
seen_tops, twice = set(), set()
for n in tops:
    (twice if n in seen_tops else seen_tops).add(n)
for n in sorted(twice):
    problems.append(f"function {n} is declared twice at the top level: the second replaces the first")
lexicals = set(re.findall(r"^(?:const|let|class)\s+([A-Za-z_$][\w$]*)", script, re.M))
for n in sorted(seen_tops & lexicals):
    problems.append(f"{n} is both a top-level function and a const/let/class")

# ---------- the front door (docs/design/front-door.md) ----------
# The vendored SDK fetches its resampling worklet from a CDN at run time on
# Safari and Firefox unless it is given libsampleratePath, and the page sets
# no script-src that would stop it: so the bundle is loaded in one place
# (fdoorLib, by FDOOR_SDK), and every startSession names libsampleratePath. And
# the page's client tools are the agent's: scripts/frontdoor.py's TOOLS, by
# name, as FDOOR_TOOLS lists them and fdoorTools registers them.
if path.endswith("index.html"):
    sdk = re.findall(r"elevenlabs-client-[0-9.]+\.js", src)
    if len(sdk) != 1 or 'const FDOOR_SDK = "vendor/' not in src:
        problems.append("the front door: the ElevenLabs bundle is named once, as FDOOR_SDK "
                        f"(found {len(sdk)} mentions)")
    starts = [m.start() for m in re.finditer(r"\.startSession\(", script)]
    if not starts:
        problems.append("the front door: no startSession call found")
    for at in starts:
        body = script[at:at + 1500]
        if not re.search(r"(?<![\w$])libsampleratePath:", body.split("});", 1)[0]):
            line = script.count("\n", 0, at) + 1
            problems.append(f"the front door: a startSession without libsampleratePath (script line {line}): "
                            "the SDK would fetch its worklet from jsDelivr")
    import os as _os
    fdpy = _os.path.join(_os.path.dirname(_os.path.abspath(path)), "..", "scripts", "frontdoor.py")
    try:
        py = open(fdpy, encoding="utf-8").read()
        tools_py = re.findall(r'^    \("([a-z_]+)", "', py, re.M)
    except OSError:
        tools_py = None
    m = re.search(r"const FDOOR_TOOLS = \[(.*?)\];", src, re.S)
    tools_page = re.findall(r'"([a-z_]+)"', m.group(1)) if m else []
    if tools_py is not None and tools_py != tools_page:
        problems.append(f"the front door: FDOOR_TOOLS {tools_page} is not frontdoor.py's TOOLS {tools_py}")
    # the bearings: the page's FDOOR_VARS are the prompt's VARS, name for name
    try:
        vm_ = re.search(r"^VARS = \{(.*?)^\}", py, re.M | re.S)
        vars_py = re.findall(r'^    "([a-z_]+)":', vm_.group(1), re.M) if vm_ else []
    except NameError:
        vars_py = None
    mv = re.search(r"const FDOOR_VARS = \[(.*?)\];", src, re.S)
    vars_page = re.findall(r'"([a-z_]+)"', mv.group(1)) if mv else []
    if vars_py is not None and sorted(vars_py) != sorted(vars_page):
        problems.append(f"the front door: FDOOR_VARS {vars_page} is not frontdoor.py's VARS {vars_py}")
    # R1's enums: go_to's views, text_add's places, field_set's fields
    for js, tool, arg in (("FDOOR_VIEWS", "go_to", "view"), ("FDOOR_AT", "text_add", "at"), ("FDOOR_FIELDS", "field_set", "field")):
        mj = re.search(r"const " + js + r" = [\[{](.*?)[\]}];", src, re.S)
        page = re.findall(r'"([a-z_]+)"(?!:\s)' if js != "FDOOR_VIEWS" else r'([a-z_]+): "', mj.group(1)) if mj else []
        mt = re.search(r'\("' + tool + r'",.*?"' + arg + r'": \(.*?\[(.*?)\]\)', py, re.S) if tools_py is not None else None
        decl = re.findall(r'"([a-z_]+)"', mt.group(1)) if mt else None
        if decl is not None and decl != page:
            problems.append(f"the front door: {js} {page} is not frontdoor.py's {tool} {arg} enum {decl}")
    reg = re.search(r"function fdoorTools\(\) \{(.*?)\n\}", script, re.S)
    got = re.findall(r"^    ([a-z_]+): fdoor(?:Tool|Screen)\(", reg.group(1), re.M) if reg else []
    if sorted(got) != sorted(tools_page):
        problems.append(f"the front door: fdoorTools registers {sorted(got)}, FDOOR_TOOLS lists {sorted(tools_page)}")

# R2's classes (receptionist-console.md C): every spoken order's fd, its own
# or its head's (vFdOf), is one of the four; and the orders the receptionist
# must never run itself - the crew's and the chats' sends, answering a
# question, the code view's Ask and Change, the queue's edits, the
# architect, ask and navigator, read aloud, the vault - are "no", by name.
FD_CLASSES = {"go", "edit", "ask", "no"}
FD_NO = {
    "read aloud", "read the thread", "read the day", "read the last message", "post to {*}", "post it",
    "architect", "architect {*}", "apply the patch", "navigator {*}", "ask {*}", "send it", "start conversation", "go on",
    "ask number one anyway", "receptionist send the message", "run the receptionist's order",
    "note to {*}", "reply to {*}", "answer question {n} {*}", "send the answers", "undo the answer", "send the answer now",
    "ask for a tour", "ask about this", "ask about line {n}", "change this", "change line {n}", "suggest a change",
    "suggest line {n}", "approve the suggestion", "turn down the suggestion",
    "cancel {*} job", "move up {*}", "move down {*}", "to the front of the queue {*}", "remove from the queue {*}",
    "end the pair hold", "confirm the removal", "put back in the queue {*}", "undo the removal",
    "new engineer {*}", "dismiss engineer {*}", "dismiss {*}", "bring back engineer {*}", "number one {*}",
    "refresh number one", "refresh engineer {*}", "refresh this engineer",
    "new room {*}", "in the {*} room tell {*}", "in the {*} room {*}", "tell the {*}", "tell {*}",
    "clear the conversation", "answer {*}", "deploy {*}", "deploy this", "roll back the deploy",
    "unlock classified", "unlock with a passkey", "register a passkey", "use the recovery code", "make a recovery code", "declassify",
}
if path.endswith("index.html"):
    mv = re.search(r"\nconst VCMDS = \[\n(.*?)\n\];", script, re.S)
    if not mv:
        problems.append("the spoken orders: const VCMDS not found")
    else:
        fd_of, head_fd = {}, "ask"
        for chunk in re.split(r"\n  (?=\{ |\.\.\.\()", "\n" + mv.group(1)):
            hm = re.match(r'\{ head: "([^"]+)"(?:, fd: "([a-z]+)")? \}', chunk)
            if hm:
                head_fd = hm.group(2) or "ask"
                if head_fd not in FD_CLASSES:
                    problems.append(f"the spoken orders: head “{hm.group(1)}” has fd “{head_fd}”, not one of {sorted(FD_CLASSES)}")
                continue
            sm = re.search(r'\{ (?:fd: "([a-z]+)", )?say: "([^"]+)"', chunk)
            if not sm:
                continue
            fd = sm.group(1) or head_fd
            if fd not in FD_CLASSES:
                problems.append(f"the spoken orders: “{sm.group(2)}” has fd “{fd}”, not one of {sorted(FD_CLASSES)}")
            fd_of[sm.group(2)] = fd
        for say in sorted(FD_NO):
            if say not in fd_of:
                problems.append(f"the spoken orders: “{say}”, held to fd no, is not in VCMDS (renamed? move it here)")
            elif fd_of[say] != "no":
                problems.append(f"the spoken orders: “{say}” must be fd no (the receptionist never runs it), not {fd_of[say]}")
        if len(fd_of) < 400:
            problems.append(f"the spoken orders: only {len(fd_of)} rows read for their fd: the table's shape moved")

if problems:
    print("FAIL")
    for x in problems: print("  •", x)
    sys.exit(1)
print(f"PASS  ({len(script.splitlines())} js lines, {len(css.splitlines())} css lines, "
      f"{len(declared)} ids, {len(referenced)} referenced, {fields} text fields)")
