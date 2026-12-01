#!/usr/bin/env python3
"""The rules in docs/design/code-rules.md that a static read of index.html's
script can hold: the census of the code the console's redesign compresses
(Data's audit of 19 Nov 2026, section 6, step 5), so the page does not grow
back the way it did.

rules.py's discipline, for the code instead of the screen. Each line is
tagged with its rule's slug (`[frames]`), the slug code-rules.md's Check
line names, so a failure leads to its rule and back. A census is pinned at
today's count and may only go down: a change that raises it fails, naming
the sites; a change that lowers it fails too until it lowers the pin here
(in the same commit, so the ratchet holds what was won). Raising a pin is a
decision, named in code-rules.md with its reason, never a way to a green
run. A check a later slice fixes is marked `until=` (xfail; XPASS fails).
Nothing is deleted or loosened to make the run green.

The counts are index.html's alone: no server, no network, no clock, the
same on any branch. Comments are not code: a line is read with its /* */
and // comments taken out first. `--list` prints every site of every
census, for a reader working through one."""
import bisect, os, re, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(D)
T = os.path.join(D, "test")
src = open(os.path.join(D, "index.html"), encoding="utf-8").read()
rules_md = open(os.path.join(ROOT, "docs/design/code-rules.md"), encoding="utf-8").read()
LIST = "--list" in sys.argv[1:]

ok, bad, xf = [], [], []
SLUGS = set()


def chk(slug, cond, msg, until=None):
    """One check of rule `slug` (rules.py's): `until` names the slice that
    will make it pass, failing then is xfail, passing is XPASS and fails."""
    SLUGS.add(slug)
    line = f"[{slug}] {msg}"
    if until:
        if cond:
            bad.append(line + f" — XPASS: it holds now; remove until={until!r}")
        else:
            xf.append(line + f" (expected to fail until {until})")
    else:
        (ok if cond else bad).append(line)


# ---------------------------------------------------------------- the code
# (line number in index.html, the line with its comments taken out), every
# line inside a <script> block. A block comment is cut wherever it opens;
# a // comment only after whitespace and before a space or the line's end,
# so "https://" and a regex's "\//" stay code. Strings holding "/*" would
# confuse it; the page has none outside a regex, and the counts only need
# to be the same for the same file.
CODE = []
in_script = in_cmt = False
for n, ln in enumerate(src.split("\n"), 1):
    if not in_script:
        if re.match(r"\s*<script>\s*$", ln):
            in_script = True
        continue
    if re.match(r"\s*</script>", ln):
        in_script = False
        continue
    out, i = "", 0
    while i < len(ln):
        if in_cmt:
            j = ln.find("*/", i)
            if j < 0:
                i = len(ln)
            else:
                in_cmt, i = False, j + 2
            continue
        j = ln.find("/*", i)
        # a regex like /\/*/ or a "/*" in a string: only a "/*" with
        # whitespace or the line's start before it opens a comment
        while j >= 0 and j > 0 and not ln[j - 1].isspace() and ln[j - 1] not in ";,({":
            j = ln.find("/*", j + 2)
        if j < 0:
            out += ln[i:]
            break
        out += ln[i:j]
        in_cmt, i = True, j + 2
    out = re.sub(r"(^|\s)//(\s.*|)$", "", out)
    CODE.append((n, out))
KOF = {n: k for k, (n, _) in enumerate(CODE)}

# the top-level block a line sits in: from the last column-0 declaration
# (a function, a const/let/var, a wiring statement) to the next one
START_RE = re.compile(r"^(async )?function\*? |^(const|let|var) [\w$]+ = |^\$\(|^window\.|^document\.|^[\w$.]+\.(on\w+|addEventListener)")
starts = [k for k, (_, c) in enumerate(CODE) if START_RE.match(c)]


def block_of(k):
    """(name, first index, last index) of the top-level block holding CODE[k]."""
    j = bisect.bisect_right(starts, k)
    lo = starts[j - 1] if j else 0
    hi = (starts[j] if j < len(starts) else len(CODE)) - 1
    m = re.match(r"^(?:async )?function\*? ([\w$]+)|^(?:const|let|var) ([\w$]+)", CODE[lo][1])
    return ((m.group(1) or m.group(2)) if m else CODE[lo][1][:30].strip()), lo, hi


def call_span(k, col):
    """The text of the call whose "(" is at CODE[k][1][col], to its ")",
    strings and brackets skipped (a comma or paren in them does not count)."""
    s = "\n".join(c for _, c in CODE[k:k + 60])
    depth, q, i = 0, None, col
    while i < len(s):
        ch = s[i]
        if q:
            if ch == "\\":
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'`":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                return s[col:i + 1]
        i += 1
    return s[col:]


def sites(pat, skip_fns=()):
    """Every code line matching `pat`, as (line, function), outside the
    functions named in skip_fns (a shared piece's own body is not a copy)."""
    out = []
    for k, (n, c) in enumerate(CODE):
        if re.search(pat, c):
            fn = block_of(k)[0]
            if fn not in skip_fns:
                out.append((n, fn))
    return out


def census(slug, what, found, pin):
    n = len(found)
    msg = f"{what}: {n}, pinned at {pin}"
    if n > pin:
        msg += f" — {n - pin} more than the pin: use the shared piece (code-rules.md [{slug}]); the sites: " + \
            ", ".join(f"{fn}:{ln}" for ln, fn in found)
    elif n < pin:
        msg += f" — lower the pin in code_rules.py to {n} (the ratchet keeps what was won)"
    chk(slug, n == pin, msg)
    if LIST:
        print(f"[{slug}] {n}:")
        for ln, fn in found:
            print(f"    index.html:{ln}  {fn}")


# ---------------------------------------------------------------- [frames]
# A dialog's frame typed by hand: an openDialog( call outside the shared
# frame, frame() (step 4's frame family), which types the heading, the
# footer and the Close once. The audit's 54 was the file at 0.420; 0.422's
# deletes took one; the family moves 36 of the rest in three deploys (the
# plain lists first) and the pin is at its end, FRAME_EXEMPT's 17: the sites that
# keep a frame of their own, each with why (docs/design/code-rules.md).
FRAME_FNS = ("frame",)
FRAME_EXEMPT = {
    # not the family's to touch
    "clsDialog": "the classified block, the captain's",
    "clsCodeShow": "the classified block, the captain's",
    "openMediaView": "Data's views-as-layouts take it into the pane",
    "calOpen": "Data's views-as-layouts take it into the pane",
    "openPlanner": "Data's views-as-layouts take it into the pane",
    # a frame of their own
    "openThread": "its heading shares a row with its meta",
    "openDay": "its heading sits between the day's arrows; its own .dayfoot",
    "openTrend": "its heading carries overflow-wrap for a long search",
    "voiceHelp": "its footer's gap is 10px, not the row's 6",
    "openGraph": "its footer is space-between, with the hints",
    "openStars": "its footer is space-between, with the hint",
    "openPicker": "the pickers' own frame, .pkfoot, already one function",
    "crsOpen": "the course's map layout, its heading h2.cvh",
    "rtSheet": "a section around it, its .rtfoot with the why",
    "chatsUp": "the chats' two-pane shell",
    "openCode": "the code view's own header, tabs and Back",
}
frames = [s for s in sites(r"(?<![\w$.])openDialog\(", FRAME_FNS)
          if not re.match(r"^(async )?function openDialog\(", CODE[KOF[s[0]]][1])]
census("frames", "dialog frames typed by hand (openDialog( calls outside a shared frame)", frames, 16)
_fx = {fn for _, fn in frames}
chk("frames", not (set(FRAME_EXEMPT) - _fx),
    f"FRAME_EXEMPT names only sites still typing their frame (gone: {sorted(set(FRAME_EXEMPT) - _fx)})")
ok.append(f"[frames] (not pinned) {sum(1 for _, fn in frames if fn in FRAME_EXEMPT)} of the {len(frames)} "
          f"keep their own frame by name (FRAME_EXEMPT), {sum(1 for _, fn in frames if fn not in FRAME_EXEMPT)} still to move")

# ---------------------------------------------------------------- [revision]
# The journal's revision spelled as a signature string: a line building a
# key from st.all.length and st.bodyGen (with or without the newest id or a
# feature's own counter) instead of asking the shared one, journalSig(). The
# audit counted 9 of the full three-part form, this 12 (every line joining
# the two); step 4's revision family moved all 12 to journalSig(), the four
# with a part of their own as journalSig() + ":" + it, and deleted varJSig.
REVISION_FNS = ("journalSig",)
revision = sites(r"st\.all\.length\b.*st\.bodyGen\b|st\.bodyGen\b.*st\.all\.length\b", REVISION_FNS)
census("revision", "the journal's revision spelled as a signature string (st.all.length with st.bodyGen)", revision, 0)

# ---------------------------------------------------------------- [guarded]
# A guarded change written by hand: each place a request body is given its
# if_modified key, outside the shared guarded change (step 4's `patch`,
# named in GUARD_FNS when it lands). Counted where the guard is typed, not
# by the sequence around it (read fresh, PATCH, again on a 412, read back),
# because the key is the one part every copy has, and the part a shared
# piece takes over; scan3's 37 counted the write sites whose function holds
# the word, comments included, and the audit's 14-18 the whole sequence by
# eye. How many of these handle a 412 is printed beside, not pinned.
GUARD_FNS = ("patch",)
guarded = sites(r"\bif_modified\s*:", GUARD_FNS)
census("guarded", "guarded writes typed by hand (an if_modified: key in a request body)", guarded, 8)
g412 = set()
for ln, fn in guarded:
    _, lo, hi = block_of(KOF[ln])
    if re.search(r"\b412\b", "\n".join(c for _, c in CODE[lo:hi + 1])):
        g412.add(fn)
ok.append(f"[guarded] (not pinned) {len(g412)} of the {len({fn for _, fn in guarded})} functions typing one handle a 412")

# ---------------------------------------------------------------- [failwords]
# A write whose failure toasts the error's words and offers nothing: a
# write call (api( or apiNet( with method POST, PATCH, PUT or DELETE in
# its arguments) in a function that toasts an error's .message, and has no
# Retry and no outbox (ob*( or "outbox") anywhere in it. The rule
# (CLAUDE.md, immediate feedback): a failure says so where the optimistic
# result was, with Retry and the text given back. Counted by write site,
# as scan3 did (142 write sites at 0.422). A call of the guarded change
# (`patch(`, GUARD_FNS) is a write site too: its PATCH is inside it, and a
# site that moved there would otherwise leave this census without being
# fixed (step 4, 20 Nov 2026).
write_sites = []
for k, (n, c) in enumerate(CODE):
    for m in re.finditer(r"(?<![\w$.])api(?:Net)?\(", c):
        if re.search(r"""method\s*:\s*["'](POST|PATCH|PUT|DELETE)["']""", call_span(k, m.end() - 1)):
            write_sites.append((k, n))
    for g in GUARD_FNS:
        for m in re.finditer(r"(?<![\w$.])" + re.escape(g) + r"\(", c):
            if not re.search(r"\bfunction\s+$", c[:m.start()]):
                write_sites.append((k, n))
failwords = []
for k, n in write_sites:
    fn, lo, hi = block_of(k)
    body = "\n".join(c for _, c in CODE[lo:hi + 1])
    if re.search(r"\btoast\([^\n]*\.message", body) and not re.search(r"Retry|\bob[A-Z]\w*\(|outbox", body):
        failwords.append((n, fn))
census("failwords", f"writes whose failure toasts the error's words, no Retry, no outbox (of {len(write_sites)} write sites)",
       failwords, 49)   # 49 -> 50 on 20 Nov 2026: oqUndo, hidden inside oqPut until then, counted once patch( is a write; 50 -> 49 on 21 Nov: oqUndo's toast has Retry

# ---------------------------------------------------------------- [checked]
# code-rules.md: every rule names its check, and the check exists
heads = re.split(r"(?m)^## ", rules_md)[1:]
for h in heads:
    title = h.split("\n", 1)[0].strip()
    m = re.search(r"(?ms)^Check: (.+?)(?:\n\n|\Z)", h)
    if not m:
        continue                      # a heading that is not a rule (Why, How to read a failure)
    line = " ".join(m.group(1).split())
    refs = re.findall(r"`([\w./]+)` \[([\w-]+)\]", line)
    chk("checked", bool(refs), f"«{title}»: its Check line names a file and a [slug]")
    for f, slug in refs:
        if f == "code_rules.py":
            chk("checked", slug in SLUGS, f"«{title}»: code_rules.py checks [{slug}]")
        else:
            path = os.path.join(T, f) if "/" not in f else os.path.join(ROOT, f)
            body = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            chk("checked", f"rule:{slug}" in body, f"«{title}»: {f} holds rule:{slug}")
named = set(re.findall(r"`code_rules.py` \[([\w-]+)\]", rules_md))
chk("checked", SLUGS - {"checked"} <= named,
    "every census here has its rule in code-rules.md" + (": " + ", ".join(sorted(SLUGS - {"checked"} - named)) if SLUGS - {"checked"} - named else ""))

for m in ok:
    print("  ok   " + m)
for m in xf:
    print("  xfail " + m)
if bad:
    print("\nFAILED:")
    for m in bad:
        print("  FAIL " + m)
print(f"\ncode rules: {len(ok)} ok, {len(xf)} expected to fail, {len(bad)} failed")
sys.exit(1 if bad else 0)
