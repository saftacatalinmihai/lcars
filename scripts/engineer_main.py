#!/usr/bin/env python3
"""engineer.py, imported rather than run: what the server's /engineer routes
start (lcars_engineer.h), the same argv and the same answer.

Python compiles the file it is given to run from source every time, and never
caches it; a module it imports is compiled once and its bytecode kept.
engineer.py is 8000 lines, ~100 ms to compile - a third of a poll, which the
console's engineer chat makes every 2 s. Importing it here pays that once per
change of the file.

The bytecode goes under ~/.cache (sys.pycache_prefix), never a __pycache__
beside the file: this directory is the live checkout, kept free of one
(engineer.py's dont_write_bytecode). A stale entry is not a worry: the
import checks it against the source's mtime and size, and a deploy rewrites
the file. Everything engineer.py does with its own path uses __file__,
which is still engineer.py's."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.pycache_prefix = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"),
                                  "lcars-eng", "pycache")
sys.path.insert(0, HERE)
import engineer  # noqa: E402

engineer.cli(sys.argv[1:])
