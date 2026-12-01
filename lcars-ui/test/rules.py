#!/usr/bin/env python3
"""The rules in docs/design/ui-rules.md that the page's source can be held to.

Every rule in that file names its check ("Check:" under its heading), and
the analysis of 0.321.0 is why: the rules a test held stayed kept, the ones
without leaked. This file holds the ones a static read of index.html can
see (the stylesheet, the markup, the calls); a rendered page's (sizes,
computed faces, the 320px reflow) are targets.py's, the behaviour suite's
and keyboard.py's. Each line is tagged with its rule's slug, `[hover]`, and
the slug is the one ui-rules.md's Check line names (`rule:hover` in the
other files), so a reader goes from a failure to its rule and back.

A check that fails on today's code for a rule a later slice fixes is kept,
marked with that slice (`until=`): it prints `xfail` and does not fail the
run. When the slice makes it pass it prints XPASS and fails, so the slice
removes the mark and the check holds from then on. Nothing is deleted to
make the run green.

A census (the distinct literal colours, radii, paddings and weights, and
the animated rules) is pinned at today's count: a change may lower it (and
then lowers the pin), never raise it without naming the value in ui-rules.md
and moving the pin there with a reason."""
import html, os, re, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(D)
src = open(os.path.join(D, "index.html"), encoding="utf-8").read()
rules_md = open(os.path.join(ROOT, "docs/design/ui-rules.md"), encoding="utf-8").read()
STYLE = "\n".join(re.findall(r"<style>(.*?)</style>", src, re.S))
SCRIPT = "\n".join(re.findall(r"<script>(.*?)</script>", src, re.S))
BODY = src[src.index("</head>"):]

ok, bad, xf = [], [], []
SLUGS = set()


def chk(slug, cond, msg, until=None):
    """One check of rule `slug`. `until` names the slice that will make it
    pass: failing then is expected (xfail), passing is XPASS and fails."""
    SLUGS.add(slug)
    line = f"[{slug}] {msg}"
    if until:
        if cond:
            bad.append(line + f" — XPASS: it holds now; remove until={until!r}")
        else:
            xf.append(line + f" (expected to fail until {until})")
    else:
        (ok if cond else bad).append(line)


# ---------------------------------------------------------------- the CSS
def css_rules(css):
    """Flatten the stylesheet into (at-rules around it, selector, body)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, stack, i, n = [], [], 0, len(css)
    buf = ""
    while i < n:
        c = css[i]
        if c == "{":
            head = buf.strip()
            buf = ""
            if head.startswith("@"):
                stack.append(head)
                i += 1
                continue
            j = css.index("}", i)
            out.append((tuple(stack), head, css[i + 1:j]))
            i = j + 1
            continue
        if c == "}":
            if stack:
                stack.pop()
            buf = ""
            i += 1
            continue
        buf += c
        i += 1
    return out


RULES = css_rules(STYLE)
NONROOT = [(at, sel, body) for at, sel, body in RULES if sel.strip() != ":root"]


def decls(body):
    for d in body.split(";"):
        if ":" in d:
            k, v = d.split(":", 1)
            yield k.strip().lower(), v.strip()


def distinct(prop):
    vals = {}
    for at, sel, body in NONROOT:
        for k, v in decls(body):
            if k == prop:
                vals.setdefault(re.sub(r"\s*!important$", "", v), sel)
    return vals


def sels(sel):
    """The selectors of a rule's head, each whole and with one space."""
    return {" ".join(x.split()) for x in sel.split(",")}


def short(sel):
    return " ".join(sel.split())[:60]


# ---------------------------------------------------------------- [type]
# A size is a token, a relative size of the text around it, or a named
# display numeral (a clock, a big count): never a new literal in passing.
SIZES_NAMED = {
    ".wface": "the watch's face, a clock read across a room",
    ".scard b": "Statistics' big counts",
    ".dtread": "the day timer's read-out",
    ".dtread b": "its seconds",
    "#amb .ambt": "ambient mode's clock (clamp, the screen's width)",
}
# the ambient clock's three sizes, by value: a new clamp() is a new size
CLAMPS = {"clamp(54px,13vw,148px)", "clamp(15px,2.6vw,27px)", "clamp(17px,2.4vw,29px)"}
size_bad = []
for at, sel, body in NONROOT:
    for k, v in decls(body):
        if k != "font-size":
            continue
        v = re.sub(r"\s*!important$", "", v)
        if v.startswith("var(--fs-") or re.fullmatch(r"\.?\d*\.?\d+em|inherit|100%", v):
            continue
        if sels(sel) & set(SIZES_NAMED) or v in CLAMPS:
            continue
        size_bad.append(f"{short(sel)} {{font-size:{v}}}")
chk("type", not size_bad,
    "every font-size is a --fs- token, an em of its text, or a named display numeral"
    + (": " + "; ".join(size_bad) if size_bad else ""))
fs_inline = re.findall(r"font-size:\s*\d+px", BODY.split("<script>")[0])
chk("type", not fs_inline, f"no literal font-size in the markup's style attributes ({len(fs_inline)})")

# ---------------------------------------------------------------- [faces]
# mono is for code and raw values only (a path, a regex, a tool's call, the
# raw JSON); each rule that sets it is named
# raw JSON); each rule that sets it is named whole, with what it holds
MONO_OK = {
    ".num": "a number set in a table's column",
    ".featoff code": "a missing feature's variable or path",
    ".edv": "Details' raw values",
    ".md pre.mdcode": "a code block",
    "#rtLines": "a routine's lines, as the runner reads them (rrule::, check::, ...): raw text",
    ".md code": "a code span",
    ".md .mdprop": "a property line (key:: value), as written",
    "#cdRaw": "the raw JSON editor",
    ".kbd kbd": "a key in the keyboard sheet",
    ".pkr kbd": "a picker row's key",
    ".xphd .xq": "the statistics query, typed syntax",
    ".ctool": "a tool's call in a chat",
    ".chqcard pre": "a quoted block in a question card",
    ".chtools": "a chat's tool calls, summed",
    ".rppre": "a text or CSV report, as written",
    ".codcode": "the code view's lines",
    ".codrp": "a path in the code view's list",
    ".codq": "the lines quoted in Ask and Change",
    ".codsugbox": "the lines of a suggested change, being edited",
    ".codsugt": "the lines of an engineer's suggested change",
    ".codhash": "a commit's hash in the code view",
    "a.codref": "a path:line link in an engineer's answer",
    ".md button.var.verr": "a variable's error: its source as written, and why (variables.md)",
    "#varpop .vps code": "a value's source, {=...}, as written",
}
mono = [sel for at, sel, body in NONROOT if "var(--mono)" in body]
mono_new = [s for s in mono if not sels(s) <= set(MONO_OK)]
chk("faces", not mono_new,
    f"--mono only on the code and raw-value rules named here ({len(mono)} rules)"
    + (": new " + ", ".join(map(short, mono_new)) if mono_new else ""))
chk("faces", not any(".cerr" in sels(s) for s in mono),
    "a chat's failure (.cerr) is a sentence in the reading face, not mono (chat-rebuild.md 5.3, CO-8)")
# Retry and Open are buttons, their words in the display face, uppercase and
# tracked as Send's (Number One's ruling 1, chat-rebuild.md 5.4); their
# border stays transparent (a fill, no line: [outlines]' rule, kept here)
rto = [dict(decls(body)) for at, sel, body in NONROOT if sels(sel) == {".chretry", ".chopen"}]
chk("faces", len(rto) == 1 and "var(--disp)" in rto[0].get("font", "") and rto[0].get("text-transform") == "uppercase",
    "Retry and Open (.chretry, .chopen) in --disp, uppercase, as Send")
chk("outlines", len(rto) == 1 and rto[0].get("border", "").endswith("transparent"),
    "Retry's and Open's border stays transparent: a fill, no line")
sans = re.search(r"--sans:[^;]*;", STYLE)
chk("faces", sans and "Antonio" not in sans.group(0) and "mono" not in sans.group(0).lower(),
    "--sans is a reading face, neither Antonio nor a mono")

# ---------------------------------------------------------------- [icons]
# Unicode glyphs standing in for icons; the marks inside a line of text
# (▾ ✓ ×) are type and allowed. Comments are not the page. A glyph is
# found however it is written: as itself, as a script's \u2197 or
# \u{2197}, or as markup's &#8599; (slice E found ten the raw scan missed).
GLYPHS = "▤◉◆▦☑✦⚒⌕↗«»▸◂▶◀☰⚙✎✚⊕⊗"
code = re.sub(r"/\*.*?\*/", "", SCRIPT, flags=re.S)
code = re.sub(r"(?m)^\s*//.*$", "", code)
code = re.sub(r"\\u\{([0-9a-fA-F]+)\}|\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1) or m.group(2), 16)), code)
code = html.unescape(code)
markup = re.sub(r"<!--.*?-->", "", BODY.split("<script>")[0], flags=re.S)
found = sorted(set(c for c in code + html.unescape(markup) if c in GLYPHS))
chk("icons", not found, "no Unicode glyph stands in for a drawn icon"
    + (": " + " ".join(found) if found else ""), until="a slice not yet planned (the glyphs below)")
# Until then no new one: the glyphs left today are pinned, so a new one fails
# now rather than hiding inside the xfail (the critic's finding on slice R).
# Slice E drew ↗ ⌕ ▸ (i-open, i-find, i-next turned); these were hidden
# from the raw scan by their escapes, and are left for a slice of their own:
# the chats' ✎ (◆ gone, ⚒ drawn out in 5c, ⚙ drawn in 6b: i-gear), the course map's ☰ ✎ ◀ ▶, a task's ☑, the rails' « ».
GLYPHS_LEFT = set("«»▶◀☑☰✎")
chk("icons", set(found) <= GLYPHS_LEFT, f"no glyph beyond today's {''.join(sorted(GLYPHS_LEFT))}"
    + (": new " + " ".join(sorted(set(found) - GLYPHS_LEFT)) if set(found) - GLYPHS_LEFT else ""))
chk("icons", '<symbol id="i-' in src and 'const ic = (name, cls) =>' in SCRIPT,
    "the drawn set is the <symbol id=\"i-…\"> sprite, written by ic()")

# ---------------------------------------------------------------- [colours]
# outside :root a colour is a var(): the tokens are where contrast is checked
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
lit_colours = set()
for at, sel, body in NONROOT:
    for k, v in decls(body):
        if k.startswith("--"):
            continue
        for h in HEX.findall(v):
            lit_colours.add(h.lower())
        for f in re.findall(r"rgba?\([^)]*\)", v):
            lit_colours.add(re.sub(r"\s", "", f))
chk("colours", not lit_colours,
    f"no colour literal outside :root ({len(lit_colours)} distinct)"
    + (": " + " ".join(sorted(lit_colours)[:8]) if lit_colours else ""))

# ---------------------------------------------------------------- [radii]
# a radius is a token (--r2 ... --r28 on the 2px steps, --rpill), 0 or 50%:
# the ladder is :root's, so an odd pixel is a radius nobody chose
rad_bad = sorted(set(f"{short(sel)} {{{k}:{v}}}" for at, sel, body in NONROOT for k, v in decls(body)
                     if k.endswith("radius") and re.search(r"(?<![\w-])\d*\.?\d+(px|em|rem)", v)))
chk("radii", not rad_bad, "every border-radius outside :root is a --r token, 0 or 50%"
    + (": " + "; ".join(rad_bad[:6]) if rad_bad else ""))

# ---------------------------------------------------------------- [census]
# border-radius counts its distinct values, tokens and all: a shape (a pill's
# round right end, "0 var(--r10) var(--r10) 0") is a value of its own
RADII_PIN = 46
# the distinct literals, pinned (lower a pin when a change lowers its count)
CENSUS = {"colour": 0, "border-radius": RADII_PIN, "padding": 157, "font-weight": 4}
counts = {"colour": len(lit_colours)}
for p in ("border-radius", "padding", "font-weight"):
    counts[p] = len(distinct(p))
for k, pin in CENSUS.items():
    n = counts[k]
    chk("census", n <= pin, f"{k}: {n} distinct literal values, pinned at {pin}"
        + (" — lower the pin in rules.py to %d" % n if n < pin else ""))

# ---------------------------------------------------------------- [dots]
# Facts apart, never dotted (the anti-slop review's slice C, 13 Nov 2026): a
# " · " joining facts in the script, as a literal of its own (" · ", or a
# join(" · ")), is one of these, each a place where the dot is not drawn
# between facts on screen: a document written for the captain (an export, a
# digest), a separator read back, or the one sink that draws the facts apart.
# A new one fails; one gone is taken off. The dots inside longer strings
# (toasts, tooltips, a palette row's "group · label") are counted below and
# drawn apart by factsSet or the palette; targets.py's [dots] walks the screens.
DOTS_OK = {
    '!depth && c === " " && s.startsWith(" · ", i)': "factsSplit, the sink's split: a message's facts split at the dot (a quoted title's own dot kept), each drawn in its own span",
    "out.push(`[${time}]": "the day's digest copied as text: a document, not the screen",
    "out.push(`*#${e.id}": "the same digest's markdown",
    '(e.kind ? " · " + e.kind': "an entry's export header, a document",
    '(e.title ? " · " + e.title : ""));': "the same header's title",
    'r.label.indexOf(" · ")': "the palette's row, split at its group: drawn as two spans",
    'add(group + " · "': "a palette row's group and label, split where it is drawn",
    "String(m.meta).split": "a reply's meta line, split where it is drawn (cmeta facts)",
    'm.meta = bits.join(" · ")': "the same line as the thread's store keeps it",
    "L.push(`   ↓": "a course written out as text: a document",
    'String(e.title || "").split(" · ")': "a crew note's title read back: its role before the dot",
    'return line.join(" · ");': "an engineer's status line (engStatusLine), drawn apart by its sink (factsSet(s, txt), chat-rebuild 5.8 #8)",
}
JOIN_RE = re.compile(r"""["'`] · ["'`]""")
joins = []
for ln in SCRIPT.split("\n"):
    t = ln.strip()
    if t.startswith(("//", "/*", "*")) or not JOIN_RE.search(re.sub(r"\s//\s.*$", "", ln)):
        continue
    joins.append(t)
loose = [j for j in joins if not any(k in j for k in DOTS_OK)]
chk("dots", not loose, f"every \" · \" joiner in the script is one of DOTS_OK's ({len(joins)} lines)"
    + (": " + "; ".join(x[:60] for x in loose[:6]) if loose else ""))
unused = [k for k in DOTS_OK if not any(k in j for j in joins)]
chk("dots", not unused, "every DOTS_OK entry still names a joiner" + (": " + ", ".join(unused) if unused else ""))
# the bare joiners before slice C: 88; after it, the 11 lines above
# the sinks that draw a dotted message apart, and the meta line
chk("dots", all(x in SCRIPT for x in ("factsSet(m, msg)", "factsSet(said,", "factsSet(s, say")),
    "the toast, the voice's read-out and a share card's note draw their facts apart (factsSet)")
# A .facts row is apart by its flex column-gap, which a line clamp
# (display:-webkit-box) drops: the spans then run on, one space between
# them ("project room to Number One", 6b's phone header). So every clamped
# rule over an element factsSet draws into (its sinks, each call named
# here: a new one fails until named) gives the spans the gap as a margin
# under the same at-rules.
FACTS_SINKS = {"factsSet(m, msg)": "tmsg", "factsSet(s, say": "socst", "factsSet(said,": "vnote", "factsSet(s, txt)": "chstat"}
calls = SCRIPT.count("factsSet(") - 1
chk("dots", calls == len(FACTS_SINKS) and all(k in SCRIPT for k in FACTS_SINKS),
    f"every factsSet call is one of FACTS_SINKS ({calls} calls)")
clamped = [(at, s) for at, sel, body in RULES for s in sels(sel)
           if any(k in ("line-clamp", "-webkit-line-clamp") for k, v in decls(body))
           and re.search(r"\.(%s)\b|\.facts\b" % "|".join(FACTS_SINKS.values()), s.split()[-1])]
ungapped = [s for at, s in clamped if not any(
    at2 == at and any(x.startswith(s.strip() + ".facts>span+span") or x.startswith(s.strip() + ">span+span") for x in sels(sel))
    and any(k == "margin-left" for k, v in decls(body)) for at2, sel, body in RULES)]
chk("dots", bool(clamped) and not ungapped, f"a clamped line of facts keeps its gap ({len(clamped)} clamped)"
    + (": " + ", ".join(ungapped) if ungapped else ""))

# ---------------------------------------------------------------- [hover]
# a :hover that paints sticks after a tap on iOS: only under (hover:hover)
naked = [short(sel) for at, sel, body in RULES
         if ":hover" in sel and not any("hover:hover" in a.replace(" ", "") for a in at)]
hov = len([1 for at, sel, body in RULES if ":hover" in sel])
chk("hover", not naked,
    f"every :hover rule is inside @media (hover:hover) ({len(naked)} of {hov} are not)")


def sel_list(sel):
    """A selector list split at its top-level commas (not :not(a,b)'s)."""
    out, d, cur = [], 0, ""
    for ch in sel:
        d += (ch == "(") - (ch == ")")
        if ch == "," and d == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()]


# ---------------------------------------------------------------- [outlines]
# No line drawn round a rounded element (the captain's of 12 Nov 2026,
# "Remove those curved lines bordering buttons or other elements"): no
# border, outline or box-shadow line on anything with a radius - a button
# is a filled block, a selected state a fill, a stripe that means something
# a square-ended segment apart from its box. Read statically: a rule's
# element is rounded when a rule with a radius names it (its classes or id,
# a bare tag only in that rule's context), or the markup puts its classes
# on one element with a rounded component's own class (class="pill chfdoor":
# .chfdoor strokes a pill though no rule of its rounds anything). A line is
# a border or outline in a colour (transparent keeps a box's size and draws
# nothing), a ring or halo (a shadow with no offset), a hairline (an outer
# shadow with no blur) or a side stripe (an inset shadow along x). Not
# lines: :focus-visible (the keyboard's ring, Keep), a border or ring in
# the field's own black (a cutout between two fills), a bevel (an inset
# shadow along y) and a drop shadow; a rule that squares its own element
# (border-radius:0) frames a square. The rest are named in OUTLINE_OK.
OUTLINE_OK = {
    ".day": "the day bars' rule (Keep)", "#daystick>.day": "the same, the stuck bar",
    ".day.today": "today's bar", ".day::before": "a day bar's capped end (Keep)",
    ".chhdr": "a chat's header rule, the elbow's (Keep: the headers' straight rule)",
    ".chth.embedded .chhdr": "the same, embedded",
    ".tplay i::before": "a play glyph drawn by borders (a triangle)", ".tplay.on i::before": "its pause bars",
    ".tktick.done i::after": "a tick drawn by borders",
    ".cpin": "a course map's pin: its ring is its edge on any tile", ".cpin.s": "the start pin",
    ".cpin.e": "the end pin", ".cpin.sel": "the chosen pin", ".cpoi": "a point of interest on the map",
    ".cme b": "you are here, on the map",
}
def _norm(s):
    pe = re.findall(r"::?(before|after|placeholder|marker|-webkit-slider-thumb|-moz-range-thumb)\b", s)
    s = re.sub(r"::?[\w-]+(\((?:[^()]|\([^()]*\))*\))?", "", s)
    s = re.sub(r"\[[^\]]*\]", "", s)
    parts = [p for p in re.split(r"\s*[ >+~]\s*", s.strip()) if p]
    def comp(x):
        t = re.match(r"^[a-zA-Z][\w-]*", x)
        return (t.group(0).lower() if t else None, frozenset(re.findall(r"#([\w-]+)", x)),
                frozenset(re.findall(r"\.([\w-]+)", x)))
    if not parts:
        return ((), (None, frozenset(), frozenset()))
    t, i, c = comp(parts[-1])
    return (tuple(comp(p) for p in parts[:-1]), (t, i, c | frozenset("::" + x for x in pe[-1:])))
def _covers(r, s):
    (ra, (rt, ri, rc)), (sa, (st, si, sc)) = r, s
    if not (rt or ri or rc) or (rt and rt != st) or not (ri <= si and rc <= sc):
        return False
    # a class or an id names the element wherever it sits; where both give
    # context r's ancestors are among s's, in order (.me .chbub rounds my
    # bubble, not theirs); a bare tag (i, a) only in the context r gives it
    if not ra or (not sa and (ri or {c for c in rc if not c.startswith("::")})):
        return True
    k = 0
    for a in ra:
        while k < len(sa) and not ((not a[0] or a[0] == sa[k][0]) and a[1] <= sa[k][1] and a[2] <= sa[k][2]):
            k += 1
        if k == len(sa):
            return False
        k += 1
    return True
def _flat(v):
    while re.search(r"[\w-]+\([^()]*\)", v):
        v = re.sub(r"[\w-]+\([^()]*\)", "C", v)
    return v
def _shadow_line(p):
    p = p.strip()
    if re.fullmatch(r"var\(--[\w-]+\)", p) or "var(--bg)" in p:
        return False   # a token (the bevels), or a cutout in the field's black
    nums = [float(n) for n in re.findall(r"(-?\d*\.?\d+)(?:px)?", _flat(p))]
    if len(nums) < 2:
        return False
    x, y, blur = nums[0], nums[1], (nums[2] if len(nums) > 2 else 0)
    if "inset" in p:
        return y == 0                       # a side stripe, an inner ring or glow
    return (x == 0 and y == 0) or blur == 0  # a ring or halo, a hairline
BORDER_K = re.compile(r"^(border(-(left|right|top|bottom|inline|block)(-(start|end))?)?(-(color|width|style))?"
                      r"|outline(-(color|width|style))?)$")
def stroke_decl(k, v):
    v = re.sub(r"\s*!important$", "", v)
    if BORDER_K.match(k):
        if re.fullmatch(r"none|0|0px|transparent|inherit|unset|initial|hidden", v) or "var(--bg)" in v:
            return False
        if "transparent" in v and not k.endswith(("width", "style")):
            return False
        return not (k.endswith("width") and re.fullmatch(r"(0(px)?\s*)+", v))
    if k == "box-shadow":
        return any(_shadow_line(p) for p in sel_list(v))
    return False
def outline_hits(nonroot, markup, ok_map):
    """Each rule's line on a rounded element: `selector {first line}`."""
    rnd = [_norm(x) for at, sel, body in nonroot for k, v in decls(body)
           if k.startswith("border") and k.endswith("radius") and not re.fullmatch(r"(0(px|%)?\s*)+(!important)?", v)
           for x in sel_list(sel)]
    # the component classes (a rule rounding exactly one class, no context),
    # and every element of the markup and the script's templates wearing one
    comp = {next(iter(c)) for a, (t, i, c) in rnd if not a and not t and not i and len(c) == 1
            and not next(iter(c)).startswith("::")}
    worn = []
    for m in re.finditer(r"<[a-zA-Z][\w-]*\b([^<>]*?)>", markup):
        cm = re.search(r'class="([^"]*)"', m.group(1))
        toks = frozenset(re.findall(r"[\w-]+", re.sub(r"\$\{[^}]*\}", " ", cm.group(1)))) if cm else frozenset()
        if toks & comp:
            worn.append(toks)
    def rounded(s):
        n = _norm(s)
        if any(_covers(r, n) for r in rnd):
            return True
        cs = {c for c in n[1][2] if not c.startswith("::")}
        return bool(cs) and not n[0] and any(cs <= w for w in worn)
    out = []
    for at, sel, body in nonroot:
        if any("keyframes" in a for a in at):
            continue
        if any(k.endswith("radius") and re.fullmatch(r"(0(px)?\s*)+", v) for k, v in decls(body)):
            continue                                # squares its own element
        lines = [f"{k}:{v}" for k, v in decls(body) if stroke_decl(k, v)]
        if not lines:
            continue
        for x in sel_list(sel):
            x1 = " ".join(x.split())
            if "focus-visible" in x1 or x1 in ok_map or not rounded(x1):
                continue
            out.append(f"{short(x1)} {{{lines[0][:40]}}}")
    return out
outl = outline_hits(NONROOT, BODY, OUTLINE_OK)
chk("outlines", not outl, f"no border, outline or line of shadow on a rounded element ({len(outl)})"
    + (": " + "; ".join(outl[:8]) + (" …" if len(outl) > 8 else "") if outl else ""))
gone = sorted(s for s in OUTLINE_OK if not any(s in sels(sel) for at, sel, body in NONROOT))
chk("outlines", not gone, "every OUTLINE_OK entry still names a rule" + (": " + ", ".join(gone) if gone else ""))
# the deck's overlays (deck-style.md 7), the same rule: its sheets and its
# start card keep their thick left bar, which is the LCARS elbow (Keep)
DECK_OK = {
    ".sheet": "a sheet's thick left bar, its elbow into the rounded top corner (Keep)",
    "body.touch .sheet": "the same, a phone's width", "#start .card": "the start card's elbow",
    "body.touch #start .card": "the same, a phone's width", "#liftsheet": "the lift's sheet, its elbow orange",
    "#transport": "the transporter's, blue", "#helm": "the helm's, purple", "#holo": "the holodeck's, gold",
    "#talk": "the talk sheet's, sky",
}
dsrc = open(os.path.join(D, "deck.html"), encoding="utf-8").read()
DRULES = [(at, sel, body) for at, sel, body in css_rules("\n".join(re.findall(r"<style>(.*?)</style>", dsrc, re.S)))
          if sel.strip() != ":root"]
douter = outline_hits(DRULES, dsrc[dsrc.index("</head>"):], DECK_OK)
chk("outlines", not douter, f"the deck: no border, outline or line of shadow on a rounded element ({len(douter)})"
    + (": " + "; ".join(douter[:8]) if douter else ""))
dgone = sorted(x for x in DECK_OK if not any(x in sels(sel) for at, sel, body in DRULES))
chk("outlines", not dgone, "every DECK_OK entry still names a deck rule" + (": " + ", ".join(dgone) if dgone else ""))

# ---------------------------------------------------------------- [glow]
# No glow (the captain's of 13 Nov 2026, the anti-slop review's #21): no
# text-shadow anywhere, and no box-shadow halo - a shadow with no offset and
# a blur, a soft light round a shape. A drop shadow (an offset) lifts a sheet
# and stays; a ring (no blur) is [outlines]' to judge. Read in the stylesheet
# (keyframes too, and :root's tokens) and in the script's inline styles.
# The exceptions, each with why (ui-rules.md, "No glow", names them):
GLOW_OK = {
    "#verMark": "the version mark over a map or a photo: a halo in the field's black, for legibility",
    "#s3names span": "the star titles over the chart's stars: a halo in black, for legibility",
    ".cme b": "you are here, on any map tile: a dark shadow under the dot, not a light",
    "@keyframes todaycell": "the heat map's today breathing: an animation (the captain keeps them)",
}
def _glow_part(p):
    p = p.strip()
    nums = [float(n) for n in re.findall(r"(-?\d*\.?\d+)(?:px|em|rem)?", re.sub(r"#[0-9a-fA-F]+", "", _flat(p)))]
    return "px" in p and len(nums) >= 3 and nums[0] == 0 and nums[1] == 0 and nums[2] > 0
glows, seen_ok = [], set()
for at, sel, body in RULES:
    key = next((a for a in at if "keyframes" in a), None)
    key = " ".join(key.split()) if key else " ".join(sel.split())
    for k, v in decls(body):
        v = re.sub(r"\s*!important$", "", v)
        hit = (k == "text-shadow" and v not in ("none", "inherit", "unset", "initial")) or \
              (k == "box-shadow" or (sel.strip() == ":root" and k.startswith("--"))) and \
              any(_glow_part(x) for x in sel_list(v) if not re.fullmatch(r"\s*var\(--[\w-]+\)\s*", x))
        if hit:
            if key in GLOW_OK:
                seen_ok.add(key)
            else:
                glows.append(f"{short(key)} {{{k}:{v[:30]}}}")
for m in re.finditer(r"(textShadow|text-shadow|boxShadow|box-shadow)\s*[:=]\s*[\"'`]([^\"'`]*)", SCRIPT):
    if m.group(1) in ("textShadow", "text-shadow") and m.group(2).strip() not in ("", "none"):
        glows.append(f"script {{{m.group(1)}:{m.group(2)[:30]}}}")
    elif m.group(1) in ("boxShadow", "box-shadow") and any(_glow_part(x) for x in sel_list(m.group(2))):
        glows.append(f"script {{{m.group(1)}:{m.group(2)[:30]}}}")
chk("glow", not glows, f"no text-shadow and no box-shadow halo ({len(glows)})"
    + (": " + "; ".join(glows[:8]) if glows else ""))
chk("glow", seen_ok == set(GLOW_OK), "every GLOW_OK entry still names a glow"
    + (": " + ", ".join(sorted(set(GLOW_OK) - seen_ok)) if seen_ok != set(GLOW_OK) else ""))
# a field being typed in is a fill, never a ring: the fields' :focus-visible
# sets a background and no outline (buttons and rows keep the keyboard's ring)
ff = [(sel, dict(decls(body))) for at, sel, body in NONROOT
      if {"input:focus-visible", "textarea:focus-visible"} <= sels(sel)]
chk("glow", bool(ff) and all(d.get("outline") == "none" and "background" in d for s, d in ff),
    "a focused field is a brighter fill, no outline" + ("" if ff else " (no fields' :focus-visible rule)"))
chk("glow", any("button:focus-visible" in sels(sel) and "outline" in body for at, sel, body in NONROOT),
    "buttons keep the keyboard's :focus-visible ring")

# what the gate takes from a touch screen comes back as a pressed look: a
# :hover that paints has an :active for the same element (its own, or the
# hover's paint copied; for "a:hover b", a's or b's), shown while the
# finger is down and gone after it.
# A :hover that reveals (display) is not a press; its touch door is a tap,
# a swipe or a selected state (ui-rules.md, the rule's last sentence).
def pbase(x):
    return re.sub(r":not\([^)]*\)", "", x).replace(":active", "").replace(":hover", "").replace(" ", "")


pressed = set(pbase(x) for at, sel, body in RULES for x in sel_list(sel) if ":active" in x)
unpressed = [short(x) for at, sel, body in RULES if "display:" not in body.replace(" ", "")
             for x in sel_list(sel) if ":hover" in x and pbase(x) not in pressed
             and pbase(re.split(r"[ >+~]", x.strip())[-1]) not in pressed]   # or the painted one's own
chk("hover", not unpressed, "every :hover that paints has a pressed look on touch (:active)"
    + (": " + ", ".join(unpressed) if unpressed else ""))

# ---------------------------------------------------------------- [vh]
# a rule whose selector is given a dvh/svh height anywhere (the same body,
# or an @supports (height:100dvh) block after it) has its fallback, and passes
dvh_sels = set(sel.replace(" ", "") for at, sel, body in NONROOT if re.search(r"\d+[sd]vh", body))
vh = [short(sel) for at, sel, body in NONROOT
      for k, v in decls(body) if re.search(r"(?<![\w-])100vh", v)
      and sel.replace(" ", "") not in dvh_sels]
chk("vh", not vh, "no bare 100vh on a shell without an svh/dvh beside it"
    + (": " + ", ".join(vh) if vh else ""))

# ---------------------------------------------------------------- [motion]
# Motion answers an action. Each rule that animates is named here with the
# action it answers (or the brief's one power-up on load); a new one is a
# new line here and in ui-rules.md, and an entrance on a view, a row or a
# load is refused.
anim_sels = sorted(set(short(sel) for at, sel, body in NONROOT
                       for k, v in decls(body) if k in ("animation", "animation-name")
                       and v not in ("none", "none!important")))
MOTION_PIN = 39
chk("motion", len(anim_sels) <= MOTION_PIN,
    f"{len(anim_sels)} animated rules, pinned at {MOTION_PIN}: a new one names its action in ui-rules.md")
entr = [s for s in anim_sels if re.search(r"(^|[\s,])(\.item|\.view|#list)\b", s)
        and "beam" not in s]
chk("motion", not entr, "no entrance animation on a row or a view"
    + (": " + ", ".join(entr) if entr else ""))

# ---------------------------------------------------------------- [uppercase]
# uppercase is Antonio's: a rule that shouts in the sans or the mono is refused
up = [short(sel) for at, sel, body in NONROOT
      if "text-transform:uppercase" in body.replace(" ", "")
      and re.search(r"font-family:var\(--(sans|mono)\)", body.replace(" ", ""))]
chk("uppercase", not up, "no text-transform:uppercase on a --sans or --mono rule"
    + (": " + ", ".join(up) if up else ""))

# ---------------------------------------------------------------- [casing]
# Antonio has one casing, uppercase (the brief's; the analysis's finding 5
# found "Select", "Day", "Close" beside uppercase pills). Every rule that sets
# the display face uppercases it, but these, each with why: the captain's own
# words are shown as written, and a numeral, a date or a name has no case to
# shout. targets.py [casing] holds the computed face on the screens it walks.
CASE_OK = {
    "#edtitle": "an entry's title as written", "#e_head": "the same, as a field",
    "#rd_title": "the same, in the reader", ".md h3,.md h4,.md h5,.md h6": "headings in an entry's text",
    ".blrow .bltitle": "a linked entry's title", ".stktitle": "a pinned entry's title",
    ".dayenth .dttl": "the day page's entry titles", ".magt": "the month agenda's titles",
    ".magt small": "a scheduled hour's end, digits", ".magfree b": "a free run's hour, digits",
    ".gcn": "the graph card's entry title", ".mtile .mfile b": "a file's name",
    ".secho em": "the captain's word echoed in Statistics", ".scloud span": "the word cloud's words",
    ".rmto": "a crew member's name, as it is typed",
    ".relv": "a version number", ".clk": "the clock", ".hcount": "a count", ".srv": "a reading",
    "#rail .ry": "a year", ".day .n": "a day's number", ".wface": "the watch's face",
    ".sro b": "a big count", ".scard b": "a big count", ".mhd b": "a month and year",
    ".xtip b": "a reading", ".xcv": "a reading", ".sdc": "a chart's number", ".mcdn": "a day's number",
    ".calch b": "a count", ".ambclock": "the ambient clock", ".ambmt": "the ambient date",
    ".item .id .tm": "a row's time",
}
case_bad = [short(sel) for at, sel, body in NONROOT
            if "var(--disp)" in body.replace(" ", "") and "text-transform:uppercase" not in body.replace(" ", "")
            and " ".join(sel.split()) not in CASE_OK]
chk("casing", not case_bad, "every rule in Antonio is uppercase, but CASE_OK's"
    + (": " + ", ".join(case_bad) if case_bad else ""))

# ---------------------------------------------------------------- [label]
# WCAG 2.5.3: an aria-label starts with the words the button shows
def words(s):
    return re.findall(r"[a-z0-9]+", s.lower())


# left out, each with why
LABEL_OK = {
    # its label is set by clsHeadPaint, in the classified block, which these
    # slices do not touch (Number One's order of 24 Oct 2026): TODO.md's
    "#bCls": "the classified pill: shows Locked, named Unlock the classified entries",
}
lab_bad = []
for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", markup, re.S):
    attrs, inner = m.group(1), m.group(2)
    al = re.search(r'aria-label="([^"]*)"', attrs)
    if not al:
        continue
    vis = re.sub(r"<svg.*?</svg>", "", inner, flags=re.S)
    # a key hint shown only to a keyboard is not the label (the hints rule)
    vis = re.sub(r'<span class="kbonly">.*?</span>', "", vis, flags=re.S)
    vis = re.sub(r"<[^>]+>", " ", vis)
    vis = re.sub(r"&#?\w+;", " ", vis)
    vw = words(vis)
    if not vw:
        continue
    aw = words(al.group(1))
    bid = re.search(r'id="([^"]*)"', attrs)
    bid = "#" + bid.group(1) if bid else re.sub(r"\s+", " ", attrs.strip())[:40]
    if aw[:len(vw)] != vw and bid not in LABEL_OK:
        lab_bad.append(f"{bid}: shows {' '.join(vw)!r}, named {al.group(1)!r}")
chk("label", not lab_bad, "every labelled button's aria-label starts with its visible words"
    + (": " + "; ".join(lab_bad[:8]) + (" …" if len(lab_bad) > 8 else "") if lab_bad else ""))


# ---------------------------------------------------------------- [verbs]
def calls(name):
    """The argument text of every call to `name`, parentheses balanced."""
    out = []
    for m in re.finditer(r"(?<![\w.])" + name + r"\(", code):
        i, depth = m.end(), 1
        while i < len(code) and depth:
            depth += {"(": 1, ")": -1}.get(code[i], 0)
            i += 1
        out.append(code[m.end():i - 1])
    return out


asks = [a for n in ("lcarsConfirm", "lcarsPrompt") for a in calls(n) if a.strip() != "opts"]
no_ok = [a.strip()[:50].replace("\n", " ") for a in asks if not re.search(r"\bok\s*:", a)]
chk("verbs", asks and not no_ok,
    f"every confirm and prompt names its button by what it does ({len(asks)} calls)"
    + (": no ok: in " + "; ".join(no_ok) if no_ok else ""))
lits = re.findall(r">\s*(OK|Ok|Submit|Yes|No)\s*<", markup + code)
chk("verbs", not lits, "no button reads OK, Submit, Yes or No" + (f": {lits}" if lits else ""))

# ---------------------------------------------------------------- [tint]
hb = [body for at, sel, body in RULES if not at and sel.replace(" ", "") in ("html,body", "body", "html")]
bg = "".join(hb).replace(" ", "")
chk("tint", re.search(r"background(-color)?:(var\(--bg\)|#000\b|#000000)", bg) is not None,
    "html and body are painted the frame's black, which Safari 26 tints its bars from")
tc = re.search(r'name="theme-color" content="([^"]*)"', src)
chk("tint", tc and tc.group(1).lower() in ("#000", "#000000"), "theme-color is the same black")

# ---------------------------------------------------------------- [drag]
# ui-rules.md's list: each drag or gesture and the function its one tap
# calls; each must exist in the page
sec = (rules_md.split("## Every drag has a button") + [""])[1].split("\n## ")[0]
pairs = re.findall(r"^\| ([^|]+?) \| `([\w.#]+)`", sec, re.M)
gaps = re.findall(r"^\| ([^|]+?) \| none yet", sec, re.M)
chk("drag", len(pairs) >= 3, f"ui-rules.md lists the drags and gestures ({len(pairs)})")
for what in gaps:
    chk("drag", False, f"{what.strip()}: has a tap or a key of its own", until="a slice not yet planned")
for what, fn in pairs:
    there = (fn.startswith("#") and f'id="{fn[1:]}"' in src) or \
            (not fn.startswith("#") and re.search(r"function\*?\s+%s\(|%s\s*=\s*\(" % (re.escape(fn), re.escape(fn)), src))
    chk("drag", bool(there), f"{what.strip()}: its tap is {fn}, and the page has it")

# ---------------------------------------------------------------- [headers]
# the desk's header ranked: the views as one bar, then New, Voice and
# Chats, then the rest, ⋯ last; a phone's header holds QUICK_MAX of them
hdr = re.search(r"<header\b.*?</header>", markup, re.S)
ids = re.findall(r'id="(b\w+)"', hdr.group(0)) if hdr else []
views = re.search(r'<div class="hviews"(.*?)</div>', hdr.group(0), re.S) if hdr else None
chk("headers", views and re.findall(r'id="(b\w+)"', views.group(1)) == ["bGraph", "bStars", "bCourse", "bDeck"],
    "the desk's views are one segmented bar: Graph, Stars, Course, Deck")
# by order, never by position: a button added to the header moves indexes
prim = [i for i in ids if i in ("bNew", "bVoice", "bChat")]
vlast = max((ids.index(v) for v in ("bGraph", "bStars", "bCourse", "bDeck") if v in ids), default=-1)
rest = [i for i in ids if i not in ("bGraph", "bStars", "bCourse", "bDeck", "bNew", "bVoice", "bChat", "bMore")]
chk("headers", prim == ["bNew", "bVoice", "bChat"] and len(prim) == 3 and ids.index("bNew") > vlast
    and all(ids.index(r) > ids.index("bChat") for r in rest),
    "then the three primary actions, New, Voice, Chats, after the views and before the rest")
chk("headers", ids and ids[-1] == "bMore", "and ⋯ last, holding the others")
qm = re.search(r"const QUICK_MAX = (\d+);", SCRIPT)
chk("headers", qm and int(qm.group(1)) <= 4, "a phone's header carries at most four (QUICK_MAX)")

# ---------------------------------------------------------------- [listrow]
# the phone's list row is two lines (research slice D): the text clamped to
# one line, the title and the kind's line never wrapping. The height itself
# is targets.py's [listrow], measured; this is the source it rests on.
def phone_decl(sel, prop):
    """`prop`'s value on `sel` in the phone's list block (max-width:1099px,
    below the desk: the phone's and the tablet's rows), the last one
    written, or None."""
    v = None
    for at, s, body in NONROOT:
        if any(a.replace(" ", "") == "@media(max-width:1099px)" for a in at) and sel in sels(s):
            for k, x in decls(body):
                if k == prop:
                    v = x
    return v
chk("listrow", phone_decl(".item .sn", "white-space") == "nowrap" and phone_decl(".item .sn", "text-overflow") == "ellipsis"
    and phone_decl(".item .sn", "display") == "block",
    "the phone's list row cuts its text to one line (a nowrap block, an ellipsis)")
chk("listrow", phone_decl(".item .t", "white-space") in (None, "nowrap"),
    "the phone's list row keeps its title on one line (no white-space:normal)")
chk("listrow", phone_decl(".item .m", "white-space") == "nowrap",
    "the phone's list row keeps the kind's line unwrapped")

# ---------------------------------------------------------------- [deskread]
# the desk reads at the body's size (research slice C): the list row's
# title and text at --fs-body, its kind line at --fs-meta, in the rules
# outside any media block (the phone's block sets its own). editor.py's
# [deskread] measures it in Chromium; this is the source it rests on.
def base_decl(sel, prop):
    v = None
    for at, s, body in NONROOT:
        if not at and sel in sels(s):
            for k, x in decls(body):
                if k == prop:
                    v = x
    return v
for sel, tok in ((".item .t", "--fs-body"), (".item .sn", "--fs-body"), (".item .m", "--fs-meta")):
    chk("deskread", base_decl(sel, "font-size") == f"var({tok})", f"the desk's list row: {sel} at {tok}")
# rule:one-control at every width: the entry bar's ranking is not the phone's alone
chk("one-control", base_decl("#edactions .edx", "display") == "none" and base_decl("#edactions #bEdMore", "display"),
    "the entry bar's ⋯ holds the rest at every width (outside the phone's block)")

# rule:segpressed - every .seg row's buttons say which is lit in words
# (aria-pressed, or aria-checked for a radiogroup's role="radio"), in the
# markup and the templates as written, so no row is met bare before its first
# paint. SEG_LEFT are the rows that do not yet, each with why: it may only
# shrink (an entry whose row now carries the state fails until it goes).
SEG_LEFT = {
    "tog_done": "syncTogs paints aria-pressed at its first draw; the markup is bare",
    "tkscope": "the Tasks scope's own loop paints aria-pressed; the template is bare",
    "sdim": "starModeChip paints aria-pressed when the chart opens; the markup is bare",
    "sseg": "the statistics' share/entries switch lights by class alone",
    "x_pre": "the explorer's time range lights by class alone",
    "xview": "the explorer's draw-as row lights by class alone",
}
seg_bare, seg_rows = [], set()
for m in re.finditer(r'class="seg(?: ([\w ]+))?"([^>]*)>', src):
    key = (re.search(r'id="([\w-]+)"', m.group(2)) or [None, (m.group(1) or "seg").split()[0]])[1]
    end = src.find("</div>", m.end())
    tags = re.findall(r"<button\b[^>]*>", src[m.end():end])
    seg_rows.add(key)
    if not tags or not all("aria-pressed" in t or ('role="radio"' in t and "aria-checked" in t) for t in tags):
        seg_bare.append(key)
chk("segpressed", set(seg_bare) <= set(SEG_LEFT),
    "every .seg row's buttons carry aria-pressed (or a radio's aria-checked) as written"
    + (": " + ", ".join(sorted(set(seg_bare) - set(SEG_LEFT))) if set(seg_bare) - set(SEG_LEFT) else ""))
seg_done = sorted(k for k in SEG_LEFT if k not in seg_bare)
chk("segpressed", not seg_done, "every SEG_LEFT entry still names a bare .seg row"
    + (": " + ", ".join(seg_done) if seg_done else ""))
chk("segpressed", 'b.setAttribute("aria-pressed", on ? "true" : "false")' in SCRIPT.split("function setSeg(", 1)[-1][:400],
    "setSeg presses the lit segment in words as it lights it")

# ---------------------------------------------------------------- [ladder]
# the page's widths written once (docs/design/iphone-duo.md 6): the
# stylesheet's "the ladder" block names every number a width or height query
# may use; each @media and @container in the stylesheet keeps to them; the
# script's LADDER and LAD_Q are the block's, and no width query is spelled
# anywhere else in the script (a reader of the width reads LAD_Q)
lad = re.search(r"/\* ---------- the ladder ----------(.*?)\*/", STYLE, re.S)
chk("ladder", bool(lad), "the stylesheet has its ladder block")
# the named lines: a number at a line's head (or after a gap) with a gap
# after it, and the height's "Height: N"; a number inside the prose is not one
allowed = ({int(n) for n in re.findall(r"(?m)(?:^\s+|\s{2,})(\d{3,4})\s{2,}", lad.group(1))} |
           {int(n) for n in re.findall(r"Height: (\d+)", lad.group(1))}) if lad else set()
qs = re.findall(r"@(?:media|container)[^{]*", STYLE)
used = {}
for q in qs:
    for kind, n in re.findall(r"(?:min|max)-(width|height):\s*(\d+)px", q):
        used.setdefault(int(n), q.strip())
off = sorted(n for n in used if n not in allowed)
chk("ladder", not off, "every @media and @container width and height is one of the ladder's numbers"
    + ("".join(f"; {n} in {used[n]!r}" for n in off)))
unused = sorted(allowed - set(used))
chk("ladder", not unused, "the ladder names no number the stylesheet does not use"
    + (": " + ", ".join(map(str, unused)) if unused else ""))
lj = re.search(r"const LADDER = Object\.freeze\(\{([^}]*)\}\)", SCRIPT)
lq = re.search(r"const LAD_Q = Object\.freeze\(\{(.*?)\n\}\);", SCRIPT, re.S)
chk("ladder", bool(lj and lq), "the script has LADDER and LAD_Q")
if lj and lq:
    lnums = [int(n) for n in re.findall(r":\s*(\d+)", lj.group(1))]
    chk("ladder", lnums and all(n in allowed for n in lnums), f"LADDER's numbers are the block's ({lnums})")
    qnums = [int(n) for n in re.findall(r"\((?:min|max)-(?:width|height):(\d+)px\)", lq.group(1))]
    chk("ladder", qnums and all(n in allowed for n in qnums), f"LAD_Q's queries use the block's numbers ({sorted(set(qnums))})")
    for name, q in re.findall(r"^\s*(\w+):\s*\"([^\"]*\(m(?:in|ax)-width[^\"]*)\"", lq.group(1), re.M):
        chk("ladder", any(q in x for x in qs), f"LAD_Q.{name} is the stylesheet's query word for word: {q}")
    rest = SCRIPT.replace(lq.group(0), "")
    stray = re.findall(r"\((?:min|max)-width:\s*\d+px\)", rest)
    chk("ladder", not stray, "no width query is spelled in the script outside LAD_Q" + (": " + ", ".join(stray) if stray else ""))
chk("ladder", not re.search(r"\bisMobile\s*\(|\bdeskHead\s*\(|\bcodDeskMQ\b", SCRIPT),
    "isMobile, deskHead and codDeskMQ are gone: phoneLay, deskLay and coarse read the ladder")
bare = re.findall(r"innerWidth\s*[<>]=?\s*\d+", SCRIPT)
chk("ladder", not bare, "no innerWidth compared with a bare number (a line of the ladder is a query)"
    + (": " + ", ".join(bare) if bare else ""))
# every reader the page calls is defined (a guard renamed and its definition
# lost threw on the chats' and the templates' doors at C1's shots)
for fn in ("phoneLay", "deskLay", "coarse", "kbShy", "onLadder"):
    if re.search(r"\b%s\(" % fn, SCRIPT):
        chk("ladder", bool(re.search(r"(?:const|let)\s+%s\s*=|function\s+%s\(" % (fn, fn), SCRIPT)), f"{fn} is defined")
chk("ladder", "function onLadder(" in SCRIPT and SCRIPT.count("onLadder(") >= 5,
    "a layout decided by the width re-runs on a crossing (onLadder)")
# the fold's two queries (slice D, iphone-duo.md 9): named in the ladder
# block as words; each @media that spells one is a finger's at the tablet's
# widths and nothing else; env(viewport-segment-*) only inside those blocks;
# the posture never a condition; and the script reads neither API (the page
# is the same page without the flags: CSS only)
SEGQ = {"(horizontal-viewport-segments:2)", "(vertical-viewport-segments:2)"}
TABQ = "(min-width:600px) and (min-height:421px) and (max-width:1099px)"
named = set(re.findall(r"\((?:horizontal|vertical)-viewport-segments:\d\)", lad.group(1))) if lad else set()
chk("ladder", named == SEGQ, f"the ladder names the fold's two queries ({sorted(named)})")
# the stylesheet without its comments: a comment's prose may say "@media"
STYLE_NC = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), STYLE, flags=re.S)
segblocks = [(m.start(), m.group(0)) for m in re.finditer(r"@media[^{]*viewport-segments[^{]*\{", STYLE_NC)]
for _, q in segblocks:
    words = set(re.findall(r"\((?:horizontal|vertical)-viewport-segments:\d\)", q))
    chk("ladder", words <= named and len(words) == 1 and "(pointer:coarse) and " in q and TABQ in q,
        f"a fold's block is one named query, a finger's, at the tablet's widths: {q.strip()[:-1].strip()}")
def block_end(s, i):
    d = 0
    for j in range(i, len(s)):
        if s[j] == "{": d += 1
        elif s[j] == "}":
            d -= 1
            if d == 0: return j
    return len(s)
spans = [(i, block_end(STYLE_NC, i)) for i, _ in segblocks]
envs = [m.start() for m in re.finditer(r"env\(viewport-segment-", STYLE_NC)]
loose = [STYLE.count("\n", 0, e) for e in envs if not any(a <= e <= b for a, b in spans)]
chk("ladder", bool(envs) and not loose, "env(viewport-segment-*) only inside the fold's blocks"
    + (f" (stylesheet lines {loose})" if loose else ""))
chk("ladder", "device-posture" not in "".join(re.findall(r"@(?:media|container)[^{]*", STYLE_NC)), "device-posture is never a layout's condition")
js_seg = re.findall(r"viewport-segments|viewport\.segments|devicePosture|device-posture|viewport-segment-", SCRIPT)
chk("ladder", not js_seg, "the script reads neither the segments nor the posture" + (f": {sorted(set(js_seg))}" if js_seg else ""))

# ---------------------------------------------------------------- [checked]
# every rule in ui-rules.md names its check, and the check exists
T = os.path.dirname(os.path.abspath(__file__))
heads = re.split(r"(?m)^## ", rules_md)[1:]
for h in heads:
    title = h.split("\n", 1)[0].strip()
    m = re.search(r"(?ms)^Check: (.+?)(?:\n\n|\Z)", h)
    if not m:
        chk("checked", False, f"«{title}» names its check (a Check: line)")
        continue
    line = " ".join(m.group(1).split())
    if line.startswith("none"):
        chk("checked", len(line) > 20, f"«{title}»: no check can be written, and the rule says why")
        continue
    refs = re.findall(r"`([\w./]+)` \[([\w-]+)\]", line)
    chk("checked", bool(refs), f"«{title}»: its Check line names a file and a [slug]")
    for f, slug in refs:
        path = os.path.join(T, f) if "/" not in f else os.path.join(ROOT, f)
        if f == "rules.py":
            chk("checked", slug in SLUGS, f"«{title}»: rules.py checks [{slug}]")
        else:
            body = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            chk("checked", f"rule:{slug}" in body, f"«{title}»: {f} holds rule:{slug}")

for m in ok:
    print("  ok   " + m)
for m in xf:
    print("  xfail " + m)
if bad:
    print("\nFAILED:")
    for m in bad:
        print("  FAIL " + m)
print(f"\nrules: {len(ok)} ok, {len(xf)} expected to fail, {len(bad)} failed")
sys.exit(1 if bad else 0)
