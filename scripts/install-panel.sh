#!/bin/sh
# Run as root from this directory after installing Debian python3-aiohttp.
set -eu
cd "$(dirname "$0")/.."
(cd src && python3 -B -c 'import aiohttp, diagnostics, history')
getent passwd optoberry >/dev/null
if ! getent passwd optoberry-panel >/dev/null; then
    useradd --system --user-group --no-create-home --shell /usr/sbin/nologin optoberry-panel
fi
root=/opt/optoberry/panel
install -d -m 755 "$root" "$root/panel"
install -m 644 src/alerts.py src/message_log.py src/diagnostics.py src/equipment.py src/protocol.py src/history.py src/energy.py src/balance.py src/day_balance.py src/survey.py src/wo1c_live.py src/wo1c_plus.py src/cycles.py src/catalog.json "$root/"
install -m 644 panel/display.js panel/display.css panel/alerts.* panel/energy.* panel/configuration.* panel/index.html panel/panel.css panel/panel.js panel/schedule.js panel/mark.svg panel/favicon.ico panel/apple-touch-icon.png "$root/panel/"
install -m 644 systemd/optoberry-panel.service systemd/optoberry-history.socket systemd/optoberry-history@.service /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/optoberry-panel.service /etc/systemd/system/optoberry-history.socket /etc/systemd/system/optoberry-history@.service
systemctl daemon-reload
systemctl enable --now optoberry-history.socket optoberry-panel.service
systemctl restart optoberry-panel.service
systemctl is-active optoberry-history.socket optoberry-panel.service
