#!/bin/bash
set -uo pipefail
logdir=$1; shift
mkdir -p "$logdir"
: > "$logdir/mem.log"
(
    while true; do
        {
            echo "$(date +%T) $(free -m | awk '/Mem/{print "used=" $3 " avail=" $7} /Swap/{print "swap=" $3}' | tr '\n' ' ')"
            ps -eo rss=,comm= --sort=-rss | head -3 | awk '{printf "    %6d MB %s\n", $1/1024, $2}'
        } >> "$logdir/mem.log"
        sync -f "$logdir/mem.log" 2>/dev/null || sync
        sleep 1
    done
) &
monitor=$!
export PYTHONUNBUFFERED=1
if [ -f /swapfile ] && ! swapon --show=NAME --noheadings | grep -qx /swapfile; then
    swapon /swapfile
fi
echo "swap: $(swapon --show=NAME,SIZE --noheadings | tr '\n' ' ')" >> "$logdir/build.log"
systemd-run --scope --quiet -p MemoryMax="${TB_MEMORY_MAX:-2G}" -p MemoryHigh="${TB_MEMORY_HIGH:-1800M}" \
        -p MemorySwapMax=infinity \
        bash "$(dirname "$0")/tb.sh" "$@" 2>&1 | while IFS= read -r line; do
    printf '%s\n' "$line" >> "$logdir/build.log"
    sync -f "$logdir/build.log" 2>/dev/null || true
done
status=${PIPESTATUS[0]}
echo "build_exit=$status" >> "$logdir/build.log"
kill $monitor
exit "$status"
