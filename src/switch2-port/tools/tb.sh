#!/bin/bash
set -euo pipefail
export PATH=/opt/tb/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
cd /opt/tb/terrabuilder
exec ./terrabuilder "$@"
