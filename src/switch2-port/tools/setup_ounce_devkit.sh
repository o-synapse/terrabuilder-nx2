#!/bin/bash
set -euxo pipefail

sed -i 's/^CheckSpace/#CheckSpace/' /opt/devkitpro/pacman/etc/pacman.conf

dkp-pacman -Sy --noconfirm devkitA64
/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc --version | head -n 1

apt-get update
apt-get install -y --no-install-recommends glslang-tools curl ca-certificates
rm -rf /var/lib/apt/lists/*

sh /ounce-devkit/install.sh

test -f /opt/devkitpro/libounce/switch.specs
test -f /opt/devkitpro/libounce/switch2_rules
ls /opt/devkitpro/portlibs/switch2/lib
