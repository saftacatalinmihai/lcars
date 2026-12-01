#!/usr/bin/env python3
"""Number One's context gauge in Hermes (docs/design/hermes-harness.md,
"The context gauge"): the profile's `post_api_request` shell hook, run
after every model call of the main loop (auxiliary calls - titles,
compression - fire `post_auxiliary_call`, not this). It writes the
prompt's size as the model saw it beside the session's mirror, for
harness_hermes.context_tokens:

    no1_hermes_ctx.py <state dir>     # stdin: the hook's JSON

`extra.usage.prompt_tokens` is CanonicalUsage.prompt_tokens (Hermes's
agent/usage_pricing.py): input + cache read + cache write, the sum Claude
Code's gauge takes. Run on every call, so cheap: harness_hermes (the
stdlib only) for the file's name, and nothing of engineer.py's. Prints
nothing and exits 0 whatever happens: an observer hook never fails a turn.
"""

import json
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main(argv, stdin):
    try:
        import harness_hermes as H
        if len(argv) != 1:
            return
        h = json.loads(stdin.read() or "{}")
        if not isinstance(h, dict):
            return
        x = h.get("extra") if isinstance(h.get("extra"), dict) else {}
        u = x.get("usage") if isinstance(x.get("usage"), dict) else {}
        n = u.get("prompt_tokens")
        sid = str(h.get("session_id") or "")
        if not (isinstance(n, int) and n > 0 and H.is_sid(sid)):
            return
        H.write_ctx(sid, argv[0], {"prompt_tokens": n, "model": str(x.get("response_model") or x.get("model") or ""),
                                   "at": int(time.time())})
    except Exception:  # noqa: BLE001 - see the docstring
        return


if __name__ == "__main__":
    main(sys.argv[1:], sys.stdin)
    sys.exit(0)
