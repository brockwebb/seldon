#!/bin/sh
# DIAG-008 ADDENDUM 01: what on this machine may subscribe to file events for the
# folders the suites write in. Read-only; every command only reads.
H="$HOME"
echo "== date"; date -u
echo "== Spotlight indexing status"
mdutil -s /System/Volumes/Data 2>&1
mdutil -s / 2>&1
echo "== Time Machine"
tmutil destinationinfo 2>&1 | head -8
tmutil isexcluded "$H/GitHub" "$H/.cache" "$TMPDIR" 2>&1
tmutil latestbackup 2>&1 | head -2
echo "== the on-disk event log directories"
ls -ld /System/Volumes/Data/.fseventsd /.fseventsd 2>&1
ls /System/Volumes/Data/.fseventsd 2>&1 | head -3
echo "== Spotlight metadata flags on the folders"
ls -d "$H/GitHub/.metadata_never_index" "$H/.cache/.metadata_never_index" "$TMPDIR/.metadata_never_index" 2>&1
echo "== processes by name that commonly hold an FSEvents stream"
ps -axo pid,etime,rss,comm | grep -E -i "mds|backupd|fileproviderd|bird|Finder|Claude|node|Chrome|Code|docker|Virtualization|cloudd|revisiond|coreservicesd|lsd$|photolibraryd|Dropbox|Drive|iTerm|Terminal" | grep -v grep | awk '{n=split($4,a,"/"); print $1, $2, $3, a[n]}' | sort -k4 | uniq -c -f3 | sort -rn | head -40
