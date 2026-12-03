#!/bin/bash
set -euo pipefail

PORT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$(dirname "$PORT")"
DEST=/opt/tb/terrabuilder

mkdir -p /opt/tb/bin
rsync -a --delete --exclude .git "$SRC/terrabuilder-nx/" "$DEST/"
chmod +x "$DEST/terrabuilder" "$DEST"/scripts/native/*.sh "$DEST"/scripts/*.sh

cp "$PORT/link-arguments.switch2.json" "$DEST/native/interpreter/link-arguments.json"

for f in scripts/launcher/build_launcher.py scripts/native/compile_main.sh; do
    sed -i \
        -e 's#/opt/devkitpro/libnx/include#/opt/devkitpro/libounce/include#g' \
        -e 's#-mtune=cortex-a57#-mtune=cortex-a78c#g' \
        "$DEST/$f"
done

if grep -n '/opt/devkitpro/libnx/include\|cortex-a57\|/opt/devkitpro/libnx/switch.specs\|toolchain/mesa' \
        "$DEST/scripts/launcher/build_launcher.py" "$DEST/scripts/native/compile_main.sh" \
        "$DEST/native/interpreter/link-arguments.json"; then
    echo "setup: Switch 1 paths left (above)" >&2
    exit 1
fi

python3 "$PORT/tools/apply_steam_support.py" "$DEST" "$PORT/patches"
python3 "$PORT/tools/apply_chat_support.py" "$DEST"
python3 "$PORT/tools/apply_diagnostics.py" "$DEST"

install -m 755 "$PORT/tools/podman-chroot.py" /opt/tb/bin/podman
echo "working copy: $DEST"
echo "podman stand-in: /opt/tb/bin/podman ($(/opt/tb/bin/podman info))"
