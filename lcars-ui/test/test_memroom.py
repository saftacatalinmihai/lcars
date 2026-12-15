#!/usr/bin/env python3
"""memroom.sh, run.sh's memory gate for the Duo column walk, on stubbed
meminfo files (~0.1s).

    python3 test/test_memroom.py

A gigabyte or more available: room (exit 0, the MB printed), and run.sh
starts the walk once keyboard.py ends; less, no MemAvailable line or no
file: no room, and the walk waits for the rest of the screens stage.
"""
import pathlib
import subprocess
import sys
import tempfile

GATE = pathlib.Path(__file__).resolve().parent / "memroom.sh"
HEAD = "MemTotal:        8000000 kB\nMemFree:          300000 kB\n"
CASES = [  # (meminfo text or None for no file, exit wanted, MB printed)
    (HEAD + "MemAvailable:    2097152 kB\n", 0, "2048"),
    (HEAD + "MemAvailable:    1048576 kB\n", 0, "1024"),  # exactly 1 GB
    (HEAD + "MemAvailable:    1048575 kB\n", 1, "1023"),
    (HEAD + "MemAvailable:     409600 kB\n", 1, "400"),
    (HEAD, 1, "0"),  # a kernel without the line
    (None, 2, ""),
]

fails = 0
with tempfile.TemporaryDirectory(prefix="lcars-memroom-") as d:
    for i, (text, want, mb) in enumerate(CASES):
        f = pathlib.Path(d) / f"meminfo{i}"
        if text is not None:
            f.write_text(text)
        r = subprocess.run(["sh", str(GATE), "1024"], capture_output=True, text=True,
                           env={"MEMINFO": str(f), "PATH": "/usr/bin:/bin"})
        ok = r.returncode == want and r.stdout.strip() == mb
        if not ok:
            fails += 1
            print(f"  FAIL case {i}: exit {r.returncode} (want {want}), printed {r.stdout.strip()!r} (want {mb!r})")
print(f"test_memroom: {len(CASES) - fails}/{len(CASES)} passed")
sys.exit(1 if fails else 0)
