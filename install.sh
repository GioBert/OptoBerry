#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ]
[ ! -e /opt/optoberry ]
[ ! -e /etc/optoberry ]
[ ! -e /var/lib/optoberry ]
[ ! -e /etc/systemd/system/optoberry.service ]
if getent passwd optoberry >/dev/null; then exit 1; fi
apt-get update
apt-get install -y --no-install-recommends python3 python3-serial python3-aiohttp
python3 -B -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
python3 -B -m unittest discover
python3 -B wo1c/test_reference.py
useradd -r -M -U -d /var/lib/optoberry -s /usr/sbin/nologin optoberry
install -d -m755 /etc/optoberry /opt/optoberry/0.5.1
install -m644 alerts.py publisher.py test_publisher.py optoberry-mqtt.service protocol.py survey.py wo1c_live.py wo1c_plus.py cycles.py validation.py test_validation.py catalog.json optoberry.py test_optoberry.py optoberry.service config.toml /opt/optoberry/0.5.1/
ln -s 0.5.1 /opt/optoberry/current
install -m640 -o root -g optoberry config.toml /etc/optoberry/config.toml
install -m644 optoberry.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now optoberry.service
