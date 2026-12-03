#!/bin/bash
set -euo pipefail
root=$1; shift
workdir=/
mounts=()
while [ $# -gt 0 ]; do
    case "$1" in
    -w) workdir=$2; shift 2 ;;
    -v) mounts+=("$2"); shift 2 ;;
    --) shift; break ;;
    *) break ;;
    esac
done

mounted=()
cleanup() {
    for ((i=${#mounted[@]}-1; i>=0; i--)); do
        umount -l "${mounted[$i]}" 2>/dev/null || true
    done
}
trap cleanup EXIT

bind() {
    mkdir -p "$2"
    mount --bind "$1" "$2"
    mounted+=("$2")
    if [ "${3:-}" = ro ]; then
        mount -o remount,bind,ro "$2"
    fi
}

bind /proc "$root/proc"
bind /sys "$root/sys"
bind /dev "$root/dev"
cp -L /etc/resolv.conf "$root/etc/resolv.conf"
for m in "${mounts[@]}"; do
    IFS=: read -r src dst mode <<<"$m"
    bind "$src" "$root$dst" "$mode"
done

exec_env=(
    HOME=/root
    TERM="${TERM:-xterm}"
    PATH=/opt/devkitpro/tools/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
    DEBIAN_FRONTEND=noninteractive
    LANG=en_US.UTF-8
    DEVKITPRO=/opt/devkitpro
    DEVKITARM=/opt/devkitpro/devkitARM
)
chroot "$root" /usr/bin/env -i "${exec_env[@]}" /bin/bash -c 'cd "$1" && shift && exec "$@"' _ "$workdir" "$@"
