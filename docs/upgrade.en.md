# Update an existing installation

[Italiano](upgrade.md) · [Operations](operations.en.md) · [Backups](backup.en.md)

## Updates from main

1. Record the running SHA and resolve the targets of `/opt/optoberry/current` and `/opt/optoberry/panel`. Check units, overrides and local files. Stop on unexplained differences. Keep profiles and credentials outside the repository.
2. Stage the new [GitHub](https://github.com/GioBert/OptoBerry) revision separately. Check CI, compare commits with `git diff --stat OLD NEW` and run `python3 -B tests/run.py` in isolation. Rehearse recovery on a copy before any schema or format change.
3. Check free space and active backup jobs. Secure a rollback copy of code, units, configuration and data. For live SQLite use the Online Backup API and run `PRAGMA integrity_check` on the copy. Copying an open database file alone can miss WAL transactions.
4. Keep writes disabled. Switch affected components during the agreed window. The panel may have separate copies of Python modules. Reload systemd if units changed and restart only processes using changed code. Restarting the gateway ends sessions.
5. Compare active files against the target SHA. Check services, incoming samples, previous sequences, protected history and absence of commands. Test sign-in, graphs and profile. With MQTT, allow slower readings to complete, including all 56 circulation slots, then compare entities against the baseline.

On regression restore the previous code and units. Keep the latest database when schemas are compatible. Otherwise preserve both copies and reconcile samples in isolation before resuming. Never run the first-install script on a live installation.

## Historical procedure from 0.5.1-rc.4 to 0.5.2-rc.1

The commands below apply only to those tags. Use the rc.1 sources for this historical procedure. Follow the checks above for main.

These steps cover a standard installation with the reader and panel running and optional MQTT. For a [new Raspberry Pi](quickstart.en.md), use the installer. Compare custom paths, users and units with the package first. Never rerun `scripts/install.sh` over rc.4.

### Before stopping services

Allow for a short gap in readings. Close the panel, check for pending commands and keep writes disabled. Record which services are active, save current Discovery messages and check backup space. If the balance timer is enabled, pause it and wait for any active calculation to finish. Run these blocks from the candidate root in the same root Bash session. Stop on the first error. Use a new backup directory.


```bash
set -e
base=/opt/optoberry
backup=/root/optoberry-before-052rc1
test "$(readlink "$base/current")" = 0.5.1
test ! -e "$base/0.5.2"
python3 -B tests/run.py
python3 -B wo1c/test_reference.py
mkdir -m 700 "$backup"
install -d -m 755 "$base/0.5.2"
install -m 644 src/*.py src/catalog.json systemd/optoberry*.service "$base/0.5.2/"
```

### Back up and upgrade

If MQTT is running, stop it first with `systemctl stop optoberry-mqtt`. Wait for history connections to close. The backup includes private data and credentials. Keep it on the protected system. The panel installer also updates history units and starts the panel.


```bash
systemctl stop optoberry-panel.service optoberry-history.socket
systemctl stop optoberry.service
cp -a /etc/optoberry "$backup/config"
cp -a /var/lib/optoberry "$backup/data"
cp -a "$base/panel" "$backup/panel"
mkdir "$backup/units"
cp -a /etc/systemd/system/optoberry* "$backup/units/"
ln -sfn 0.5.2 "$base/current"
systemctl start optoberry.service
sh scripts/install-panel.sh
systemctl is-active optoberry.service optoberry-panel.service optoberry-history.socket
```

### Check the system and Home Assistant

[Check](operations.en.md) all 51 channels and timestamps. Allow at least five minutes for slow channels. Open the panel through the tunnel. Enable the [display](display.en.md) separately. The candidate panel reports 0.5.2. Keep the tag and checksum to identify the build.

Only if previously active, restart MQTT with `systemctl start optoberry-mqtt`. Check reception before [updating Discovery](quickstart.en.md#plant-signals). The base profile stays at 23. For the full profile, keep the IDs, update flow and room target attributes and add the three binary sensors if absent. Check all 47 entities and resume the timer if paused.

### Rollback

To disable just the display, follow the [guide](display.en.md). To return to rc.4, stop active optional services again as above. Use the verified complete backup. If the shell closed, set only the `base` and `backup` variables from the first block. Remove only overrides added after backup. Keep the current database if compatible. If recovery is needed, save newer data separately before restoring the backup with services stopped. The backup omits later samples.


```bash
set -e
test -f "$backup/panel/diagnostics.py"
test -f "$base/0.5.1/optoberry.py"
test ! -e "$base/panel-withdrawn-052rc1"
systemctl stop optoberry-panel.service optoberry-history.socket
systemctl stop optoberry.service
mv "$base/panel" "$base/panel-withdrawn-052rc1"
cp -a "$backup/panel" "$base/panel"
cp -a "$backup/units/." /etc/systemd/system/
ln -sfn 0.5.1 "$base/current"
systemctl daemon-reload
systemctl start optoberry.service optoberry-history.socket optoberry-panel.service
systemctl is-active optoberry.service optoberry-panel.service optoberry-history.socket
```

This restores rc.4 display.js and display.css together. If configuration changed, restore it before starting affected services. Resume only previously active optional services. Restore saved Discovery messages and withdraw only newly added topics. Recheck channels and entities.
