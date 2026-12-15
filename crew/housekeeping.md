---
title: Housekeeping
schedule: *-*-* 00,06,12,18:00
kind: script
script: housekeeping
min_free_mb: 0
mem_wait: 0
lock_wait: 900
timeout: 600
---
No model. scripts/crew.py run_housekeeping, scripts/housekeeping.py: four times a day, the box's memory, swap
(and the cgroups holding it), /tmp (a tmpfs: RAM, then swap) and its biggest entries, both disks, the biggest
directories in home, journald, the caches and the worktrees' build outputs, measured; and only known, old
scratch deleted - what engineer.py's reap knows (Claude sessions' scratch split by reap_scratch: the
regenerable deleted, the rest moved to research/<engineer>/scratch-<date>/), engineer logs past their keep time, Playwright builds no
installed Playwright names, npx's cache unused for 30 days, crash dumps - through a guard that never touches
the captain's data, a checkout, a database file or anything a process holds. `min_free_mb: 0`: a box short of
memory is when it is wanted most.

Past the swap threshold, or with /tmp over 1GB in all, it reaps again before it measures: sessions' scratch of
100MB or more, untouched for two hours, by reap_scratch's own rules (held by no process, named by no job, Number
One's never, split as above). What that took, or that there was nothing to take, is on the entry and in the log,
never in the notice.

Writes the run's own entry, kind `crew_housekeeping`, value_int the MemAvailable MB after the sweep. Past a
threshold (memory at rest under 2GB, swap under pressure, a disk over 80%, /tmp over 1GB of unknown files) it
also tells Number One, naming the biggest unknown items without deleting them; the notice is those alarms alone.
Swap used is only information (the kernel parks cold daemon pages there): the swap alarm, since 2026-12-12, needs
pressure - memory stalls (PSI `some` avg300 over 10% or `full` avg60 over 5%), swap traffic since the last run
over 64 pages/s (kept in the engineer state dir's housekeeping.json; none on a first run or after a reboot), or
under 2GB available with swap over 60% whatever the load. `crew.py run housekeeping --dry-run`,
or `scripts/housekeeping.py --dry-run`, deletes nothing.
