#!/bin/sh
# DIAG-008 ADDENDUM 01: the machine's memory and fseventsd as they are now. Read-only.
# Usage: sh machine_now.sh   (prints; redirect to keep)
echo "== date (UTC)"; date -u
echo "== uptime, boot time"; uptime; sysctl -n kern.boottime
echo "== swap"; sysctl -n vm.swapusage
echo "== fseventsd (top's MEM counts compressed and swapped pages; TIME is its CPU time)"
PID=$(pgrep -x fseventsd)
top -l 1 -pid "$PID" -stats pid,command,mem,cmprs,time,threads,ports | tail -2
ps -o pid,ppid,etime,rss -p "$PID"
echo "== the eight largest holders of memory"
top -l 1 -o mem -n 8 -stats pid,command,mem,cmprs,time | tail -9
echo "== the data volume"; df -g /System/Volumes/Data | tail -1
