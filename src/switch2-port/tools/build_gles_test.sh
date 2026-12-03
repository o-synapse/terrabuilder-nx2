#!/bin/bash
set -euxo pipefail
rm -rf /root/gles-triangle
cp -r /ounce-devkit/examples/gles-triangle /root/gles-triangle
cd /root/gles-triangle
make -j"$(nproc)"
cp gles-triangle.nro /out/
ls -la /out/gles-triangle.nro
