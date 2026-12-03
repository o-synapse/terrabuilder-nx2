#!/bin/bash
set -euo pipefail
archive=$1
root=$2
blobs="${archive}.blobs"

if [ -e "$root" ]; then
    echo "make_rootfs: $root exists; remove it first" >&2
    exit 1
fi
mkdir -p "$root"

layers=$(tar -xOf "$archive" manifest.json | python3 -c '
import json, sys
for l in json.load(sys.stdin)[0]["Layers"]:
    print(l.split(".")[0])')

for digest in $layers; do
    src="$blobs/sha256_$digest"
    echo "layer ${digest:0:12}"
    { tar -tzf "$src" | grep -E '(^|/)\.wh\.' || true; } | while read -r wh; do
        dir=$(dirname "$wh")
        base=$(basename "$wh")
        if [ "$base" = ".wh..wh..opq" ]; then
            find "$root/$dir" -mindepth 1 -maxdepth 1 -exec rm -rf {} + 2>/dev/null || true
        else
            rm -rf "$root/$dir/${base#.wh.}"
        fi
    done
    tar -xzf "$src" -C "$root" --numeric-owner --exclude='.wh.*' --exclude='*/.wh.*'
done
echo "rootfs ready: $root"
