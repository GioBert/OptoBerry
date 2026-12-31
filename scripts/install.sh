#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
[ "$(id -u)" = 0 ]
case "$#:${1:-}" in
    0:|1:--recover) ;;
    *) echo 'Usage: install.sh [--recover]' >&2; exit 2 ;;
esac
[ ! -e /opt/optoberry ]
[ ! -e /etc/optoberry ]
[ ! -e /var/lib/optoberry ]
[ ! -e /etc/systemd/system/optoberry.service ]
if getent passwd optoberry >/dev/null; then exit 1; fi
apt-get update
apt-get install -y --no-install-recommends age python3 python3-serial python3-aiohttp
python3 -B -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
python3 -B tests/run.py
python3 -B wo1c/test_reference.py
useradd -r -M -U -d /var/lib/optoberry -s /usr/sbin/nologin optoberry
install -d -m755 /etc/optoberry /opt/optoberry/0.5.2
install -m644 src/recovery.py src/backup.py src/equipment.py src/diagnostics.py src/alerts.py src/message_log.py src/message_scan.py src/publisher.py tests/test_publisher.py systemd/optoberry-mqtt.service src/protocol.py src/survey.py src/wo1c_live.py src/wo1c_plus.py src/cycles.py src/validation.py tests/test_validation.py src/catalog.json src/optoberry.py src/frost24.py src/frost24_report.py tests/test_optoberry.py systemd/optoberry.service examples/config.toml /opt/optoberry/0.5.2/
ln -s 0.5.2 /opt/optoberry/current
install -m640 -o root -g optoberry examples/config.toml /etc/optoberry/config.toml
install -m644 systemd/optoberry.service /etc/systemd/system/
systemctl daemon-reload
app=/opt/optoberry/current/optoberry.py
if [ "${1:-}" = --recover ]; then
    echo "Recovery only. Restore system, then history. Reader disabled."
    echo "sudo python3 -B $app backup"
else
    python3 -B "$app" backup init || {
        echo "Setup interrupted. Run sudo python3 -B $app backup init before enabling the reader." >&2
        exit 1
    }
    systemctl enable --now optoberry.service
fi
