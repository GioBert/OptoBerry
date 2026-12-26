#!/bin/bash
# ONLY inside the disposable Debian container. Never start real services.
set -euo pipefail
test -e /.dockerenv
test "$PWD" = /src
export DEBIAN_FRONTEND=noninteractive
mkdir -p /tmp/test-bin
printf '%s\n' '#!/bin/sh' 'echo "systemctl (simulated) $*"' > /tmp/test-bin/systemctl
chmod +x /tmp/test-bin/systemctl
export PATH="/tmp/test-bin:$PATH"
bash install.sh
sh install-panel.sh
test -f /opt/optoberry/panel/panel/schedule.js
test "$(readlink /opt/optoberry/current)" = 0.5.1
cmp config.toml /etc/optoberry/config.toml
if bash install.sh; then exit 1; fi
cd /opt/optoberry/current
python3 -B -c 'import optoberry, publisher, wo1c_live, serial, survey, validation'
cd /opt/optoberry/panel
python3 -B -c 'import diagnostics; diagnostics.create(); assert all((diagnostics.ROOT / f).is_file() for f in diagnostics.FILES.values())'
systemd-analyze verify /etc/systemd/system/optoberry.service /opt/optoberry/current/optoberry-mqtt.service
echo "Installed files and units OK"
cd /src
bash ci/broker.sh
