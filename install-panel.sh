#!/bin/sh
# Run as root from this directory after installing Debian python3-aiohttp.
set -eu
cd "$(dirname "$0")"
python3 -B -c 'import aiohttp, diagnostics, history'
getent passwd optoberry >/dev/null
if ! getent passwd optoberry-panel >/dev/null; then
    useradd --system --user-group --no-create-home --shell /usr/sbin/nologin optoberry-panel
fi
root=/opt/optoberry/panel
install -d -m 755 "$root" "$root/panel"
install -m 644 alerts.py diagnostics.py protocol.py history.py energy.py balance.py day_balance.py survey.py wo1c_live.py wo1c_plus.py cycles.py catalog.json "$root/"
install -m 644 panel/alerts.* panel/energy.* panel/configuration.* panel/index.html panel/panel.css panel/panel.js panel/schedule.js panel/mark.svg "$root/panel/"
install -m 644 optoberry-panel.service optoberry-history.socket optoberry-history@.service /etc/systemd/system/
systemd-analyze verify optoberry-panel.service optoberry-history.socket optoberry-history@check.service
systemctl daemon-reload
systemctl enable --now optoberry-history.socket optoberry-panel.service
systemctl restart optoberry-panel.service
systemctl is-active optoberry-history.socket optoberry-panel.service
