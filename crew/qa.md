---
title: QA, nightly suite
schedule: *-*-* 01:40
kind: script
script: qa
min_free_mb: 3584
memory_high: 3584M
memory_max: 4G
timeout: 1200
heavy: true
---
No model. scripts/crew.py run_qa: the web suite (`PERF=0 KB=0 lcars-ui/test/run.sh`) on the committed tree of
the live checkout, whole (`git archive HEAD` with the suite's downloaded qjs and esbuild: the suite reads the docs,
the manual and C headers too), unpacked into a scratch directory, against a copy of the newest hourly backup. The
keyboard and frame-budget stages are skipped (KB=0, PERF=0); the screens stage runs in Chromium. URGENT when the
suite fails.

Its memory is its own (memory_high, memory_max: `crew.py install` writes them into
lcars-crew@qa.service.d/memory.conf), the job line's bound for the same PERF=0 run.sh. Measured 11-23 on the hourly
backup: 1.8 GB peak and no swap under 3584M/4G (186 s); under the template's 1G, 22k memory.high events and 631 MB
swapped (279 s on a quiet box, 1200 s and a timeout every night from 11-12).
