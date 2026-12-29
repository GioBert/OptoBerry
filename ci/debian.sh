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
printf "Home\nPlant\n" | bash scripts/install.sh
python3 -B -c 'import json, pathlib; p=pathlib.Path("/etc/optoberry/installation.json"); assert json.loads(p.read_bytes())["names"] == ["Home","Plant"] and p.stat().st_mode & 0o077 == 0'
sh scripts/install-panel.sh
test -f /opt/optoberry/panel/panel/schedule.js
test "$(readlink /opt/optoberry/current)" = 0.5.2
cmp examples/config.toml /etc/optoberry/config.toml
if bash scripts/install.sh; then exit 1; fi
cd /opt/optoberry/current
python3 -B -c 'import frost24, frost24_report, optoberry, publisher, wo1c_live, serial, survey, validation'
cd /opt/optoberry/panel
python3 -B -c 'import diagnostics; diagnostics.create(); assert all((diagnostics.ROOT / f).is_file() for f in diagnostics.FILES.values())'
systemd-analyze verify /etc/systemd/system/optoberry.service /opt/optoberry/current/optoberry-mqtt.service
test -f /opt/optoberry/panel/panel/index.html
test -f /opt/optoberry/current/optoberry-mqtt.service
test -f /opt/optoberry/panel/panel/display.js
test -f /opt/optoberry/panel/panel/display.css
python3 -B -c 'import diagnostics; diagnostics.create(live_display=True)'
echo "Installed files and units OK"
cd /src
bash ci/broker.sh
