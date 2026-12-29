#!/bin/bash
set -euo pipefail
test -e /.dockerenv
test "$PWD" = /src
export DEBIAN_FRONTEND=noninteractive
mkdir -p /tmp/ob-stub
printf '#!/bin/sh\ncase "$*" in *optoberry.service*) exit 1 ;; *) exit 0 ;; esac\n' > /tmp/ob-stub/systemctl
chmod +x /tmp/ob-stub/systemctl
export PATH="/tmp/ob-stub:$PATH"
bash scripts/install.sh --recover
python3 -B ci/recovery.py
