#!/usr/bin/env python3
"""The growth gate (docs/design/sdlc-agents.md): how much production code a
feature adds, against its acceptance criteria and against the features
before it, so each new feature costs no more than the last. The SDLC-Agents
package's scripts/growth.mjs, in Python like every script here.

    growth.py measure [--json] [--top N]   today's tree: code lines by
        pathspec, the duplication %, the function lengths, the longest named
    growth.py history [--n 20] [--json]    the net production lines of the
        last N minor releases (CHANGELOG.md's sections, against git)
    growth.py baseline <id>                keep the tree's numbers for <id>,
        a point mid-branch (refactor-before); else the baseline is the
        branch's merge-base with main, read from git
    growth.py check <id>                   the tree against <id>'s baseline
        and the budgets; WARN (exit 0) while enforcing is off
    growth.py record <id>                  check, then keep the feature in
        .sdlc/features/<id>.json, the record the trend is read from
    growth.py report                       the recorded features, in order
    growth.py line [--base REV]            the deploy's one `growth:` line:
        the tree against REV (default the merge-base), always exit 0

Production code is decision 2's (budgets.json `prodPathspecs`, less
`excludeGlobs`): the C, the two pages and the scripts (scripts/*.py and
scripts/*/*.py), never a test, a doc or vendor/. A line counts when it holds code once its comments are taken
out: blank lines, comments and Python docstrings are not code, as
lcars-ui/test/code_rules.py reads the page ("comments are not code"). That
keeps the count from punishing this codebase's thorough comments, and from
rewarding their removal.

The numbers are read from git and the files alone: no server, no network.
What it writes is the gate's state, on disk because the hooks read it with
no server (docs/design/sdlc-agents.md 7): `.sdlc/features/<id>.json`,
committed, one file per recorded feature so two branches never write the
same one; and `.sdlc/local/` (ignored: a worktree's own baselines).
budgets.json is the captain's, edited by hand: the hook refuses it to
every Claude session, his own too.

Function lengths are measured and the longest named, as information for
the architect and the refactorer: the captain dropped the per-function cap
(2026-11-28), so no length is ever a budget line."""
import argparse, ast, fnmatch, functools, hashlib, io, json, os, re, subprocess, sys, tokenize
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Used when budgets.json is missing (a fresh clone of an older tree, the
# tests' fixture): decision 2's pathspecs and no numbers, so nothing fails.
DEFAULTS = {"enforce": False, "warnFeatures": 5,
            "prodPathspecs": ["lcars*.h", "lcars.c", "lcars_cli.c", "lcars-ui/index.html",
                              "lcars-ui/deck.html", "scripts/*.py", "scripts/*/*.py"],
            "excludeGlobs": ["scripts/test_*.py", "scripts/*/test_*.py"],
            "maxNetLocPerFeature": None, "maxNetLocPerCriterion": None, "maxRefactorNetLoc": 0,
            "maxDuplicationPct": None, "maxDupIncreasePct": 0.0, "trendWindow": 3, "trendTolerance": 1.25,
            "dup": {"minLines": 6, "minChars": 3},
            "maxLoops": {"critique": 2, "review": 3, "bugfix": 3, "visual": 2}, "maxSubagentCalls": 30}


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def budgets(root=ROOT):
    p = os.path.join(root, ".sdlc/budgets.json")
    b = dict(DEFAULTS)
    if os.path.exists(p):
        b.update(json.loads(read(p)))
    return b


# ---------------------------------------------------------------- which files
def glob_match(path, pat):
    """A pathspec as a shell reads it: "*" never crosses "/" (scripts/*.py is
    the folder's own scripts, not scripts/mcp/'s), segment by segment."""
    a, b = path.split("/"), pat.split("/")
    return len(a) == len(b) and all(fnmatch.fnmatchcase(x, y) for x, y in zip(a, b))


def is_prod(path, b):
    return (any(glob_match(path, p) for p in b["prodPathspecs"])
            and not any(glob_match(path, p) for p in b["excludeGlobs"]))


def git(*args, root=ROOT):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=True).stdout


def prod_files(b, root=ROOT):
    """The working tree's production files: tracked and new (untracked, not
    ignored), so a feature's new file counts before its commit."""
    out = git("ls-files", "-co", "--exclude-standard", root=root).split("\n")
    return sorted(f for f in set(out) if f and is_prod(f, b) and os.path.isfile(os.path.join(root, f)))


def tree_texts(b, root=ROOT, rev=None):
    """{path: text} of the production files: the working tree's, or a
    commit's (rev) read in one `git cat-file --batch`, so a baseline at the
    merge-base costs one process however many files there are."""
    if rev is None:
        return {f: read(os.path.join(root, f))
                for f in prod_files(b, root)}
    names = [f for f in git("ls-tree", "-r", "--name-only", rev, root=root).split("\n") if f and is_prod(f, b)]
    p = subprocess.run(["git", "-C", root, "cat-file", "--batch"], input="".join(f"{rev}:{f}\n" for f in names).encode(),
                       capture_output=True, check=True)
    out, buf, i = {}, p.stdout, 0
    for f in names:
        nl = buf.index(b"\n", i)
        size = int(buf[i:nl].split()[2])
        out[f] = buf[nl + 1:nl + 1 + size].decode("utf-8", errors="replace")
        i = nl + 1 + size + 1
    return out


def merge_base(root=ROOT, main="main"):
    return git("merge-base", main, "HEAD", root=root).strip()


# ---------------------------------------------------------------- code lines
# C: strings first (a "//" in a URL or a "/*" in a string is not a
# comment), then the two comment forms, replaced by as many newlines as they
# held so line numbers stay. C has no regex literal to mislead it; the pages
# do, so they are read by strip_js below instead.
C_TOK = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/', re.S)


def strip_c(text):
    def sub(m):
        s = m.group(0)
        if s.startswith("//"):
            return ""
        if s.startswith("/*"):
            return "\n" * s.count("\n")
        return s
    return C_TOK.sub(sub, text)


def strip_js(text):
    """A page's script or style, read as code_rules.py reads the console's
    script, line by line with no notion of strings (a regex literal holding
    a quote would throw a tokenizer's reading of every line after it): a
    block comment opens at a "/*" with whitespace, the line's start or one
    of ;,({ before it, a // comment only after whitespace and before a space
    or the line's end, so "https://" and a regex's "\\//" stay code."""
    out, in_cmt = [], False
    for ln in text.split("\n"):
        o, i = "", 0
        while i < len(ln):
            if in_cmt:
                j = ln.find("*/", i)
                if j < 0:
                    i = len(ln)
                else:
                    in_cmt, i = False, j + 2
                continue
            j = ln.find("/*", i)
            while j > 0 and not ln[j - 1].isspace() and ln[j - 1] not in ";,({":
                j = ln.find("/*", j + 2)
            if j < 0:
                o += ln[i:]
                break
            o += ln[i:j]
            in_cmt, i = True, j + 2
        out.append(re.sub(r"(^|\s)//(\s.*|)$", "", o))
    return "\n".join(out)


HTML_PART = re.compile(r"(<script\b[^>]*>)(.*?)(</script>)|(<style\b[^>]*>)(.*?)(</style>)|<!--.*?-->", re.S | re.I)


def strip_html(text):
    """A page: its scripts' and styles' comments out (strip_js), and
    markup's <!-- --> comments; the markup itself is code (it is what is
    shipped)."""
    def sub(m):
        if m.group(1):
            return m.group(1) + strip_js(m.group(2)) + m.group(3)
        if m.group(4):
            return m.group(4) + strip_js(m.group(5)) + m.group(6)
        return "\n" * m.group(0).count("\n")
    return HTML_PART.sub(sub, text)


def strip_py(text):
    """Python: comments and docstrings (a bare string as a module's, class's
    or function's first statement) blanked, by tokenize and ast, so a line
    number keeps its meaning. A file that does not parse is read with only
    its # lines taken out."""
    lines = text.split("\n")
    try:
        tree = ast.parse(text)
        for node in ast.walk(tree):
            body = getattr(node, "body", None)
            if isinstance(body, list) and body and isinstance(body[0], ast.Expr) \
                    and isinstance(getattr(body[0], "value", None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                for i in range(body[0].lineno - 1, body[0].end_lineno):
                    lines[i] = ""
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type == tokenize.COMMENT:
                r, c = t.start
                lines[r - 1] = lines[r - 1][:c]
    except (SyntaxError, tokenize.TokenError, IndentationError):
        lines = ["" if ln.lstrip().startswith("#") else ln for ln in lines]
    return "\n".join(lines)


def kind_of(path):
    return "page" if path.endswith(".html") else "py" if path.endswith(".py") else "c"


@functools.lru_cache(maxsize=256)
def code_lines(path, text):
    """The file's lines with comments out (blank where nothing is left), a
    tuple; kept for the run, as measure reads each file three ways."""
    k = kind_of(path)
    s = strip_html(text) if k == "page" else strip_py(text) if k == "py" else strip_c(text)
    return tuple(s.split("\n"))


def loc(path, text):
    return sum(1 for ln in code_lines(path, text) if ln.strip())


# ---------------------------------------------------------------- functions
C_START = re.compile(r"^(?!(?:typedef|struct|enum|union|if|for|while|switch|return|#)\b)[A-Za-z_][\w \t\*]*?\b([A-Za-z_]\w*)\s*\(")
PAGE_START = re.compile(r"^(async )?function\*? |^(const|let|var) [\w$]+ = |^\$\(|^window\.|^document\.|^[\w$.]+\.(on\w+|addEventListener)")
PAGE_FN = re.compile(r"^(?:async )?function\*? ([\w$]+)")


def functions(path, text):
    """[(name, first line, code lines)] for one file. C: a definition at
    column 0 (clang-format's LLVM style puts each there) to the next "}" at
    column 0. The pages: a top-level `function` to the next column-0
    declaration, code_rules.py's block_of. Python: every def, by ast, its
    own lines (an inner def's lines count in its outer one too)."""
    k, out = kind_of(path), []
    cl = code_lines(path, text)
    if k == "py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return out
        def walk(node, pre):
            for ch in ast.iter_child_nodes(node):
                if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    n = sum(1 for ln in cl[ch.lineno - 1:ch.end_lineno] if ln.strip())
                    out.append((pre + ch.name, ch.lineno, n))
                    walk(ch, pre + ch.name + ".")
                elif isinstance(ch, ast.ClassDef):
                    walk(ch, pre + ch.name + ".")
                else:
                    walk(ch, pre)
        walk(tree, "")
        return out
    if k == "c":
        i = 0
        while i < len(cl):
            m = C_START.match(cl[i])
            if m and ";" not in cl[i] and "=" not in cl[i].split("(")[0]:
                j = i
                while j < len(cl) and not cl[j].rstrip().endswith("{") and ";" not in cl[j]:
                    j += 1
                if j < len(cl) and cl[j].rstrip().endswith("{") and ";" not in cl[j]:
                    e = j + 1
                    while e < len(cl) and cl[e].rstrip() != "}":
                        e += 1
                    out.append((m.group(1), i + 1, sum(1 for ln in cl[i:e + 1] if ln.strip())))
                    i = e + 1
                    continue
            i += 1
        return out
    # the page: only inside a <script> block, as code_rules.py reads it
    in_s, cur = False, None
    def close():
        if cur:
            out.append(tuple(cur))
    for n, ln in enumerate(cl, 1):
        if not in_s:
            in_s = bool(re.match(r"\s*<script\b[^>]*>\s*$", ln))
            continue
        if re.match(r"\s*</script>", ln):
            close()
            cur, in_s = None, False
            continue
        if PAGE_START.match(ln):
            close()
            m = PAGE_FN.match(ln)
            cur = [m.group(1), n, 0] if m else None
        if cur and ln.strip():
            cur[2] += 1
    close()
    return out


# ---------------------------------------------------------------- duplication
def norm(ln):
    return re.sub(r"\s+", " ", ln.strip())


def duplication(texts, b):
    """A clone detector of our own (no jscpd: it would need node, and reads a
    page's script as markup): every run of minLines consecutive code lines,
    whitespace collapsed and lines of under minChars (a lone "}") left out,
    hashed; a line is duplicated when a run holding it appears twice or more,
    in one file or across them. Returns (dup %, duplicated lines, code lines,
    the largest clone groups)."""
    w, mc = b["dup"]["minLines"], b["dup"]["minChars"]
    seqs = {}
    for path, text in texts.items():
        seqs[path] = [(i, norm(ln)) for i, ln in enumerate(code_lines(path, text), 1) if len(norm(ln)) >= mc]
    where = {}
    for path, s in seqs.items():
        for k in range(len(s) - w + 1):
            h = hashlib.blake2b("\n".join(x for _, x in s[k:k + w]).encode(), digest_size=8).digest()
            where.setdefault(h, []).append((path, k))
    dup = {p: set() for p in seqs}
    groups = []
    for h, occ in where.items():
        if len(occ) > 1:
            for path, k in occ:
                dup[path].update(range(k, k + w))
            groups.append(occ)
    total = sum(len(s) for s in seqs.values())
    nd = sum(len(v) for v in dup.values())
    top = sorted(groups, key=len, reverse=True)[:5]
    top = [[(p, seqs[p][k][0]) for p, k in g[:4]] + ([("...", len(g))] if len(g) > 4 else []) for g in top]
    return (round(100.0 * nd / total, 2) if total else 0.0), nd, total, top


# ---------------------------------------------------------------- the tree
def measure(b, root=ROOT, top=10, dup=True, rev=None):
    """The numbers of the working tree, or of a commit (rev)."""
    texts = tree_texts(b, root, rev)
    by_spec = {}
    for f, t in texts.items():
        spec = next(p for p in b["prodPathspecs"] if glob_match(f, p))
        by_spec[spec] = by_spec.get(spec, 0) + loc(f, t)
    fns = [(kind_of(f), f, name, line, n) for f, t in texts.items() for name, line, n in functions(f, t)] if top else []
    dist = {}
    for k in ("c", "page", "py"):
        ns = sorted(n for kk, *_, n in fns if kk == k)
        if ns:
            q = lambda p: ns[min(len(ns) - 1, int(p * len(ns)))]
            dist[k] = {"count": len(ns), "median": q(0.5), "p90": q(0.9), "p99": q(0.99), "max": ns[-1],
                       "over60": sum(1 for n in ns if n > 60), "over100": sum(1 for n in ns if n > 100),
                       "over200": sum(1 for n in ns if n > 200)}
    r = {"loc": sum(by_spec.values()), "bySpec": by_spec, "files": len(texts), "functions": dist,
         "longest": [{"kind": k, "file": f, "function": nm, "line": ln, "lines": n}
                     for k, f, nm, ln, n in sorted(fns, key=lambda x: -x[4])[:top]]}
    if dup:
        r["dupPct"], r["dupLines"], r["dupOf"], r["clones"] = duplication(texts, b)
    return r


# ---------------------------------------------------------------- history
def history(b, n=20, root=ROOT):
    """The last n minor releases (CHANGELOG.md's `## X.Y.0 — date`), each
    the commits whose subject ends in its number (the deploy stamps every
    commit it lands, docs/design/version-at-deploy.md), and the net code
    lines of decision 2's files across them: each commit against its parent,
    only the production files it changed, so a release's review fixes count
    with it and nothing between releases does."""
    ch = read(os.path.join(root, "CHANGELOG.md"))
    vers = re.findall(r"(?m)^## (\d+\.\d+\.0) — (\S+)", ch)[:n]
    log = git("log", "--format=%H %P\t%s", root=root).split("\n")
    by_ver = {}
    for ln in log:
        if "\t" not in ln:
            continue
        ids, subj = ln.split("\t", 1)
        m = re.search(r"\((\d+\.\d+\.\d+)\)\s*$", subj)
        if m:
            by_ver.setdefault(m.group(1), []).append(ids.split()[:2])
    blob = lambda c, f: subprocess.run(["git", "-C", root, "show", f"{c}:{f}"], capture_output=True,
                                       text=True, errors="replace").stdout
    out = []
    for v, date in vers:
        net = add = 0
        files = set()
        for c, *par in by_ver.get(v, []):
            p = par[0] if par else None
            if not p:
                continue
            changed = [f for f in git("diff-tree", "--no-commit-id", "-r", "--name-only", p, c,
                                      root=root).split("\n") if f and is_prod(f, b)]
            for f in changed:
                d = loc(f, blob(c, f)) - loc(f, blob(p, f))
                net += d
                add += max(d, 0)
                files.add(f)
        title = re.search(r"(?ms)^## " + re.escape(v) + r" — \S+\n+(.*?)(?=^## |\Z)", ch)
        head = re.sub(r"\s+", " ", title.group(1)).strip()[:90] if title else ""
        out.append({"version": v, "date": date, "commits": len(by_ver.get(v, [])), "net": net,
                    "files": sorted(files), "headline": head})
    return out


def stats(xs):
    s = sorted(xs)
    if not s:
        return {}
    q = lambda p: s[min(len(s) - 1, int(p * len(s)))]
    return {"n": len(s), "min": s[0], "p25": q(0.25), "median": q(0.5), "p75": q(0.75), "max": s[-1]}


# ---------------------------------------------------------------- the gate
def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def features(root=ROOT):
    """The recorded features, oldest first (by when each was recorded)."""
    d = os.path.join(root, ".sdlc/features")
    out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith(".json"):
            out.append(json.loads(read(os.path.join(d, f))))
    return sorted(out, key=lambda x: x.get("at", ""))


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def baseline_of(fid, b, root=ROOT):
    """<id>'s kept baseline (.sdlc/local/baselines/), else the merge-base's
    numbers, measured from git: a check then needs no state at all."""
    p = os.path.join(root, f".sdlc/local/baselines/{fid}.json")
    if os.path.exists(p):
        return json.loads(read(p))
    rev = merge_base(root)
    r = measure(b, root, top=0, rev=rev)
    return {"loc": r["loc"], "dupPct": r["dupPct"], "head": rev, "from": "merge-base"}


def criteria(fid, root=ROOT):
    p = os.path.join(root, f"docs/features/{fid}/spec.md")
    if not os.path.exists(p):
        return 0
    return sum(1 for ln in read(p).split("\n") if re.match(r"\s*-\s*AC-\d+", ln))


def judge(fid, base, now, recent, b, ac):
    """The budget lines this tree breaks against its baseline: a list of
    sentences, empty when it is within every budget that has a number."""
    fails, net = [], now["loc"] - base["loc"]
    per = round(net / max(1, ac), 1)
    if b["maxDuplicationPct"] is not None and now["dupPct"] > b["maxDuplicationPct"]:
        fails.append(f"duplication {now['dupPct']}% > {b['maxDuplicationPct']}%")
    if now["dupPct"] > round(base["dupPct"] + b["maxDupIncreasePct"], 2):
        fails.append(f"duplication rose {base['dupPct']}% -> {now['dupPct']}% (the ratchet: +{b['maxDupIncreasePct']} at most)")
    if fid.startswith("refactor-"):
        if net > b["maxRefactorNetLoc"]:
            fails.append(f"a refactor grew the code by {net} lines (<= {b['maxRefactorNetLoc']})")
    else:
        if b["maxNetLocPerFeature"] is not None and net > b["maxNetLocPerFeature"]:
            fails.append(f"net +{net} lines > the feature budget {b['maxNetLocPerFeature']}")
        if b["maxNetLocPerCriterion"] is not None and ac and per > b["maxNetLocPerCriterion"]:
            fails.append(f"{per} lines per acceptance criterion > {b['maxNetLocPerCriterion']}")
        if ac and len(recent) >= b["trendWindow"]:
            med = sorted(recent)[len(recent) // 2]
            if per > med * b["trendTolerance"]:
                fails.append(f"{per} lines per criterion > {b['trendTolerance']}x the recent median {med}: "
                             "extend or extract a shared piece first")
    return net, per, fails


def enforcing(b, root=ROOT):
    """Warn-only (decision 3) until the captain sets enforce and
    warnFeatures features are recorded."""
    return bool(b["enforce"]) and len(features(root)) >= b["warnFeatures"]


def evaluate(fid, b, root=ROOT, base=None):
    base = base or baseline_of(fid, b, root)
    now, ac = measure(b, root, top=0), criteria(fid, root)
    recent = [f["locPerAC"] for f in features(root) if f.get("ac")][-b["trendWindow"]:]
    net, per, fails = judge(fid, base, now, recent, b, ac)
    return {"feature": fid, "loc": now["loc"], "base": base["loc"], "net": net, "ac": ac, "locPerAC": per,
            "dupPct": now["dupPct"], "baseDupPct": base["dupPct"], "recentLocPerAC": recent, "fails": fails,
            "mode": "enforce" if enforcing(b, root) else "warn", "baseFrom": base.get("from", "baseline")}


def cmd_gate(cmd, fid, b, root=ROOT):
    if cmd == "baseline":
        r = measure(b, root, top=0)
        rec = {"loc": r["loc"], "dupPct": r["dupPct"], "at": now_iso(), "head": git("rev-parse", "HEAD", root=root).strip()}
        write_json(os.path.join(root, f".sdlc/local/baselines/{fid}.json"), rec)
        print(json.dumps(rec))
        return 0
    v = evaluate(fid, b, root)
    print(json.dumps(v, indent=2))
    if v["fails"]:
        print(("GROWTH GATE FAILED" if v["mode"] == "enforce" else "GROWTH GATE (warn only, would fail)")
              + ":\n- " + "\n- ".join(v["fails"]), file=sys.stderr)
        if v["mode"] == "enforce":
            return 1
    if cmd == "record" and not fid.startswith("refactor-"):
        write_json(os.path.join(root, f".sdlc/features/{fid}.json"),
                   {"feature": fid, "loc": v["loc"], "net": v["net"], "ac": v["ac"], "locPerAC": v["locPerAC"],
                    "dupPct": v["dupPct"], "wouldFail": v["fails"], "at": now_iso()})
    return 0


def line(b, root=ROOT, base_rev=None):
    """The deploy's line: the branch against base_rev (the merge-base by
    default), the feature's ACs if the branch adds a docs/features/<id>/
    spec.md. One line, never an error: a deploy never fails on it while
    enforcing is off, and the caller says so when it is on."""
    rev = base_rev or merge_base(root)
    r = measure(b, root, top=0, rev=rev)
    added = [f for f in git("diff", "--name-only", "--diff-filter=A", rev, root=root).split("\n")
             if re.match(r"^docs/features/[a-z0-9-]+/spec\.md$", f)]
    fid = added[0].split("/")[2] if added else "deploy"
    v = evaluate(fid, b, root, base={"loc": r["loc"], "dupPct": r["dupPct"]})
    s = f"growth: net {v['net']:+d} code lines (budget {b['maxNetLocPerFeature']}), duplication {v['baseDupPct']}% -> {v['dupPct']}%"
    if v["ac"]:
        s += f", {v['ac']} ACs, {v['locPerAC']} per AC ({fid})"
    if v["fails"]:
        s += (" - FAILS: " if v["mode"] == "enforce" else " - warn, would fail: ") + "; ".join(v["fails"])
    return s, v


def cmd_report(root=ROOT):
    cum = 0
    for f in features(root):
        cum += f["ac"]
        print(f"{f['feature']}\tLOC={f['loc']}\tnet={f['net']:+d}\tAC={f['ac']}\tcumAC={cum}\tLOC/AC={f['locPerAC']}"
              f"\tdup={f['dupPct']}%" + ("\twould fail" if f.get("wouldFail") else ""))
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["measure", "history", "baseline", "check", "record", "report", "line"])
    ap.add_argument("id", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--base")
    a = ap.parse_args(argv)
    b = budgets()
    if a.cmd in ("baseline", "check", "record"):
        if not a.id or not re.match(r"^[a-z0-9][a-z0-9-]{0,60}$", a.id):
            ap.error("a feature id: lowercase letters, digits and dashes")
        return cmd_gate(a.cmd, a.id, b)
    if a.cmd == "report":
        return cmd_report()
    if a.cmd == "line":
        try:
            s, v = line(b, base_rev=a.base)
        except Exception as e:  # noqa: BLE001 - the deploy's line, never its failure
            s, v = f"growth: not measured ({type(e).__name__}: {str(e)[:120]})", None
        print(json.dumps({"line": s, "result": v}) if a.json else s)
        return 0
    if a.cmd == "measure":
        r = measure(b, top=a.top)
        if a.json:
            print(json.dumps(r, indent=2))
            return 0
        print(f"production code: {r['loc']} lines in {r['files']} files")
        for s, n in r["bySpec"].items():
            print(f"  {s:24} {n:7}")
        print(f"duplication: {r['dupPct']}% ({r['dupLines']} of {r['dupOf']} lines in runs of "
              f"{b['dup']['minLines']} seen twice or more)")
        for k, d in r["functions"].items():
            print(f"functions ({k}): {d}")
        print("longest (information, never a budget):")
        for x in r["longest"]:
            print(f"  {x['lines']:5}  {x['file']}:{x['line']}  {x['function']}")
        return 0
    h = history(b, a.n)
    if a.json:
        print(json.dumps({"releases": h, "stats": stats([x["net"] for x in h])}, indent=2))
        return 0
    for x in h:
        print(f"{x['version']:9} {x['date']}  {x['net']:+6}  {x['commits']:2} commits  {x['headline'][:70]}")
    print("net lines:", stats([x["net"] for x in h]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
