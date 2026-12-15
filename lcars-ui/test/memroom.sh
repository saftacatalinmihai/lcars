#!/bin/sh
# memroom.sh MB - is there room for one more Chromium walk?
#
# Prints MemAvailable in MB (0 when /proc/meminfo has no such line) and
# exits 0 when it is at least MB, 1 when not (2 when the file cannot be
# read, which a caller reads as "no room" too). run.sh's screens stage asks
# it, with 1024, before it starts the Duo gate's column walk early beside
# targets, axe and the rest of the gate: on 2026-12-08 that overlap took the
# suite's peak PSS 17% over the walk run last, so it starts early only with
# a gigabyte to spare. $MEMINFO stands in for /proc/meminfo
# (test_memroom.py's stubs).
awk -v need="$1" '/^MemAvailable:/ { mb = int($2 / 1024); found = 1 }
  END { print mb + 0; exit !(found && mb >= need) }' "${MEMINFO:-/proc/meminfo}"
