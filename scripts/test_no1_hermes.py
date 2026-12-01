#!/usr/bin/env python3
"""Number One's Hermes profile (docs/design/hermes-harness.md): the guard
(scripts/no1_hermes_guard.py) on engineer.py's deny list and the shadow
rule, as the hook process Hermes runs; and the seed
(scripts/no1_hermes_seed.py) on a scratch profile home with a stand-in
no1.py and memory folder - the files, the limits, a re-run keeping
Number One's own memory entry, the guard's rules beside it. No hermes
config is touched (--no-config), no journal reached.

    python3 scripts/test_no1_hermes.py
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no live journal, scratch engineer state
import engineer as E  # noqa: E402
import no1_hermes_seed as S  # noqa: E402

GUARD = os.path.join(HERE, "no1_hermes_guard.py")
HOME = os.path.expanduser("~")
N1 = S.NO1_PY
FAILS = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def guard(rules_path, tool, args):
    """The guard as Hermes runs it: the call on stdin, its exit and stdout."""
    env = dict(os.environ, NO1_GUARD_RULES=rules_path, NO1_GUARD_LOG=os.devnull)
    r = subprocess.run([sys.executable, GUARD], input=json.dumps({"tool_name": tool, "tool_input": args}),
                       capture_output=True, text=True, env=env, timeout=10)
    return r.returncode, r.stdout


def test_guard(tmp):
    rules = os.path.join(tmp, "rules.json")
    with open(rules, "w") as f:
        json.dump({"deny": [*E.no1_denies(), *S.HERMES_DENIES], "shadow": S.SHADOW}, f)
    m = E.media_root()
    blocked = [
        ("terminal", f"{E.LIVE}/scripts/db-push.sh"), ("terminal", "ls; scripts/db-swap.sh status"),
        ("terminal", "vps-rebuild.sh"), ("terminal", "python3 scripts/db-prune.py --apply"),
        ("terminal", "ssh root@host"), ("terminal", "X=1 scp a b"), ("terminal", "rsync -a a b"),
        ("terminal", "cat ~/.env"), ("terminal", f"cat {HOME}/.config/lcars/x"),
        ("terminal", "cat ~/.claude/.credentials.json"), ("terminal", "cat ~/.hermes/auth.json"),
        ("terminal", "head ~/.hermes/profiles/no1/.env"), ("terminal", "cp ~/lcars/lcars.db /tmp/x"),
        ("terminal", "sqlite3 /tmp/copy.db .dump"), ("terminal", f"rm -rf {m}/reports"),
        ("terminal", "rm /tmp/x"), ("terminal", f"cd {E.LIVE} && make"), ("terminal", "cd ~/lcars-eng/x"),
        ("terminal", "pushd ~/lcars"), ("terminal", "echo x > ~/lcars/f"), ("terminal", "git commit -m x"),
        ("terminal", "git -C ~/lcars push"), ("terminal", "ls | xargs git add"), ("terminal", "bash -c 'git push'"),
        ("terminal", f"{N1} crew say kim hi"), ("terminal", f"{N1} crew deploy kim"),
        ("terminal", f"python3 {N1} log t x"), ("terminal", f"{N1} journal set 17798 --file f"),
        ("terminal", f"{N1} api PATCH /entries/1"), ("terminal", f"{N1} sync"),
        ("terminal", f"{E.LIVE}/scripts/engineer.py retitle number-one x"),
        ("read_file", {"path": f"{HOME}/.env"}), ("read_file", {"path": f"{E.LIVE}/lcars.db"}),
        ("read_file", {"path": f"{HOME}/.hermes/auth.json"}),
        ("write_file", {"path": f"{E.LIVE}/lcars-ui/index.html"}),
        ("patch", {"path": f"{E.wt(E.NO1)}/scripts/no1.py"}),
    ]
    allowed = [
        ("terminal", f"{N1} crew list"), ("terminal", f"{N1} journal get 17798 --raw"),
        ("terminal", f"{N1} crew poll kim"), ("terminal", f"{N1} api GET /theme"), ("terminal", f"{N1} logs 5"),
        ("terminal", "git log -3"), ("terminal", "ls ~/lcars"), ("terminal", "cat ~/lcars/CLAUDE.md"),
        ("read_file", {"path": f"{E.LIVE}/scripts/engineer.py"}),
        ("write_file", {"path": f"{E.research_dir(E.NO1)}/notes.md"}),
        ("web_search", {"query": "db-push.sh"}),
    ]
    for tool, a in blocked:
        args = a if isinstance(a, dict) else {"command": a}
        rc, out = guard(rules, tool, args)
        check(rc == 2 and json.loads(out).get("decision") == "block", f"blocked: {tool} {a}")
    for tool, a in allowed:
        args = a if isinstance(a, dict) else {"command": a}
        rc, out = guard(rules, tool, args)
        check(rc == 0 and json.loads(out) == {}, f"allowed: {tool} {a}")
    # off the shadow rule (the switch), no1.py's writes pass; the deny list holds
    with open(rules, "w") as f:
        json.dump({"deny": E.no1_denies(), "shadow": None}, f)
    check(guard(rules, "terminal", {"command": f"{N1} crew say kim hi"})[0] == 0, "live: crew say passes")
    check(guard(rules, "terminal", {"command": "cat ~/.env"})[0] == 2, "live: the secrets still refused")
    # no rules file: the guard fails, and the hook's fail_closed blocks
    env = dict(os.environ, NO1_GUARD_RULES=os.path.join(tmp, "none.json"))
    r = subprocess.run([sys.executable, GUARD], input="{}", capture_output=True, text=True, env=env)
    check(r.returncode not in (0,), "no rules: the guard exits non-zero (fail_closed blocks)")


STAND_IN = """#!/usr/bin/env python3
import json, sys
a = sys.argv[1:]
if not a:
    print("Number One's controls: usage")
elif a[:2] == ["journal", "get"] and a[2] == "17798":
    print("The master page.\\n\\n## Going public\\n\\n- **The landing page** - waiting. Page #1. Left: x.\\n"
          "- **The demo** - live. Page #2.\\n- **The shorts** - filmed, waiting; more.\\n")
elif a[:2] == ["journal", "list"]:
    print(json.dumps([{"id": 9, "title": "Context restored"}, {"id": 8, "title": "Handover"}]))
elif a[:2] == ["journal", "get"] and a[2] == "8":
    print("Handover text.")
else:
    sys.exit(1)
"""


def test_seed(tmp):
    home = os.path.join(tmp, "profile")
    os.makedirs(os.path.join(home, "memories"))
    stand = os.path.join(tmp, "no1.py")
    with open(stand, "w") as f:
        f.write(STAND_IN)
    os.chmod(stand, 0o755)
    memd = os.path.join(tmp, "memory")
    os.makedirs(memd)
    with open(os.path.join(memd, "rule-one.md"), "w") as f:
        f.write('---\nname: rule-one\ndescription: "The first rule, \\"quoted\\""\nmetadata:\n  type: feedback\n---\n\nBody.\n')
    args = [sys.executable, os.path.join(HERE, "no1_hermes_seed.py"), "--home", home, "--no-config",
            "--no1", stand, "--memory-dir", memd]
    r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, f"the seed runs ({r.stderr.strip()[-200:]})")
    rd = lambda *p: open(os.path.join(home, *p), encoding="utf-8").read()  # noqa: E731
    soul = rd("SOUL.md")
    check("You are Number One" in soul and "## In the Hermes harness" in soul, "SOUL.md: the brief and the Hermes note")
    check(f"- `{N1} crew list`" not in soul, "SOUL.md: the command bullets moved to the skill")
    check("Shadow running" in soul, "SOUL.md: the shadow note")
    check(f"- `{N1} crew list`" in rd("skills", "number-one", "number-one-ops", "references", "commands.md"),
          "the skill's commands.md holds them")
    check("usage" in rd("skills", "number-one", "number-one-ops", "references", "no1-usage.txt"), "no1.py's usage")
    check("Handover text." in rd("skills", "number-one", "number-one-ops", "references", "latest-handover.md"),
          "the latest Handover (by its title, not the restore line)")
    check(os.path.isfile(os.path.join(home, "skills", "number-one", "lcars-crew", "SKILL.md")), "lcars-crew")
    mem, user = rd("memories", "MEMORY.md"), rd("memories", "USER.md")
    check(len(mem) <= S.MEMORY_LIMIT and len(user) <= S.USER_LIMIT, "the memory files within their limits")
    check(mem.startswith("READ FIRST") and "17798" in mem, "MEMORY.md: the master page first")
    check('The first rule, "quoted"' in mem, "MEMORY.md: a memory file's rule, its quotes unescaped")
    check("The landing page: waiting (page #1)" in mem and "The shorts: filmed, waiting" in mem,
          "MEMORY.md: the moving projects, each with its page")
    check("Live or dropped (the master page has each): The demo #2" in mem, "MEMORY.md: the live ones, by name")
    tz = E.setting("LCARS_TZ")
    check(HOME not in user and (not tz or tz not in json.dumps(S.USER_ENTRIES)),
          "USER.md's texts name no path, the zone only from LCARS_TZ")
    rules = json.loads(rd("hooks", "no1-guard.json"))
    check(set(E.no1_denies()) <= set(rules["deny"]) and rules["shadow"], "the guard's rules: no1_denies(), shadow on")
    check(os.access(os.path.join(home, "hooks", "no1-guard.py"), os.X_OK), "the guard executable")
    # Number One's own entry survives a re-seed; the seed's are not doubled
    with open(os.path.join(home, "memories", "MEMORY.md"), "a", encoding="utf-8") as f:
        f.write(S.DELIM + "My own note.")
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    mem2 = rd("memories", "MEMORY.md")
    check(r.returncode == 0 and mem2.rstrip().endswith("My own note.") and mem2.count("READ FIRST") == 1,
          "a re-seed keeps Number One's own entry, the seed's once")
    check("Shadow running" not in rd("SOUL.md") and json.loads(rd("hooks", "no1-guard.json"))["shadow"] is None,
          "--live: no shadow note, no shadow rule")
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    check(rd("memories", "MEMORY.md") == mem2 or "Live version" in rd("memories", "MEMORY.md"),
          "a third run settles")
    # the refresh rule (the captain, 11-05): only the captain triggers Number One's handover
    ops = os.path.join(home, "skills", "number-one", "number-one-ops", "SKILL.md")
    check("Only the captain triggers your handover" in mem2 and "past 200k" not in rd(ops)
          and "only the captain triggers your handover" in rd(ops), "the refresh rule: the captain's, in MEMORY and the skill")
    # a SKILL.md Number One edited in place survives a re-seed, the seed's beside it
    with open(ops, "a", encoding="utf-8") as f:
        f.write("\nMy own procedure.\n")
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and rd(ops).endswith("My own procedure.\n") and "kept " + ops in r.stdout
          and "only the captain triggers" in rd(ops + ".seed-new"), "an edited SKILL.md kept, the seed's as .seed-new")
    os.unlink(ops)
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and "My own procedure." not in rd(ops) and not os.path.exists(ops + ".seed-new"),
          "deleted, the seed's comes back and the .seed-new goes")
    crew = os.path.join(home, "skills", "number-one", "lcars-crew", "SKILL.md")
    check("kept " + crew not in r.stdout, "an unedited one is updated as before")
    # config_sets: the backend, the fallback, the hook, fail_closed
    cs = dict(S.config_sets("no1", home))
    check(cs["model.provider"] == S.PROVIDER and cs["model.default"] == "fable", "config: the subscription, fable")
    check(json.loads(cs["fallback_providers"]) == [{"provider": S.PROVIDER, "model": "opus"}], "config: opus fallback")
    hook = json.loads(cs["hooks.pre_tool_call"])[0]
    check(hook["fail_closed"] and "terminal" in hook["matcher"] and hook["command"].startswith(home),
          "config: the guard on the terminal, fail_closed")
    check(cs["terminal.cwd"] == E.wt(E.NO1), "config: the terminal in Number One's worktree")
    # lcars-live: Number One's reply as it streams (voice-live-narration.md 11)
    check(json.loads(cs["plugins.enabled"]) == [S.PROVIDER, S.LIVE_PLUGIN], "config: the provider and lcars-live enabled")
    check(rd("plugins", "lcars-live", "__init__.py") == open(os.path.join(HERE, "no1_hermes_live", "__init__.py")).read()
          and "on_stream_delta" in rd("plugins", "lcars-live", "plugin.yaml"), "the plugin copied into the profile")


def main():
    # no1-test-: engineer.py's TEST_TMP_RE reaps one a kill leaves behind
    with tempfile.TemporaryDirectory(prefix="no1-test-") as tmp:
        test_guard(tmp)
        test_seed(tmp)
    print(f"\n{len(FAILS)} failed" if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
