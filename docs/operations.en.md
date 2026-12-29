# Operating OptoBerry 0.5.2

**Already using rc.4?** [Upgrade and rollback](upgrade.en.md)

[New installation and Discovery](quickstart.en.md)

[Italiano](operations.md) · [Project](../README.en.md)

The service reads 51 channels on a WO1C controller with ID 204D. Use Linux with systemd, Python 3.11+ and pySerial. Check the device path in src/optoberry.py and connect exactly one CH340 adapter (1a86:7523). Stop other readers first.

## Fresh install

From the source folder run [the installer](../scripts/install.sh) with `sudo bash scripts/install.sh`. It stops if the account, configuration or service already exists. The collector needs no broker and opens no network ports.

```sh
sudo systemctl status optoberry
sudo python3 -B /opt/optoberry/current/optoberry.py status
sudo journalctl -u optoberry -n 25
```

Wait for a complete cycle. Columns show address, value or raw bytes, optional unit, quality and age in seconds. Snapshots update every five seconds. Polling intervals range from 5 to 300 seconds. Three-byte temperature and pressure readings preserve their status code. Energy values are estimates. Check readings against the display before using them in automation.

The private database at `/var/lib/optoberry/data.sqlite` keeps seven days of samples with sequence, UTC and local time, frame and quality. The commands table retains the audit trail separately. Collection stops below 1 GB free. After repeated failures check the cable and log before running `systemctl reset-failed optoberry` and `systemctl start optoberry`.

## Optional local writes

**Keep the read-only defaults.** Writes have been tested in simulation only. Hardware write compatibility remains unverified. There are no network or MQTT commands. The only supported request targets normal room temperature for the first circuit (2000). Confirm model, address, circuit, units and current value on the display before enabling it. Stop if anything differs.

Only after these checks and explicit authorization, set `writes_enabled = true` and `allow = ["room_normal"]` in `/etc/optoberry/config.toml`, then restart the service. Run `sudo python3 -B /opt/optoberry/current/optoberry.py room_normal CURRENT NEW` with integer degrees. Software limits are a one-degree change, target 18–22 °C, maximum request age 15 seconds and more than five minutes between commands.

The service reads the setting before and after sending. An uncertain result leaves a pending entry that blocks changes across restarts. Do not retry. Check the display and audit log first. Restore `writes_enabled = false` and `allow = []`, then restart the service. This does not revert an applied change.

## Maintenance and rollback

Use `sudo systemctl disable --now optoberry` to stop and disable automatic startup. Check the log for EOT confirmation and serial closure. Back up configuration and database with the service stopped. Stage updates in separate version directories, run `python3 -B tests/run.py`, keep writes disabled, check schema compatibility and update the `/opt/optoberry/current` link. To roll back, restore the previous link, unit and compatible data while stopped. Run `sudo systemctl daemon-reload` and `sudo systemctl enable --now optoberry`. Check controller ID, channel count and freshness.

## Optional MQTT

The base install starts only the collector. Publishing requires Paho MQTT 2, a TLS broker and a local mapping of 23 channels. The separate optoberry-mqtt.service uses systemd credentials and a user without serial access. Allow the optoberry client to publish only to optoberry/v1/state and optoberry/v1/availability. Do not retain telemetry. Provision MQTT Discovery separately with an administrator account. For history continuity check existing IDs, set default_entity_id and assign stable unique_id values. Keep site configuration, certificates and secrets out of the repository.

## Optional diagnostic capture

Off by default. The read-only WO1C monitor checks the revision before sampling. Only for a separately authorized experiment, supply an external `/etc/optoberry/frost24.until` at reader startup containing a Unix deadline in seconds, up to 86,700 seconds ahead. Keep separate runs apart. Samples append to `/var/lib/optoberry/frost24.jsonl`. The reader checks a 24 MB threshold before each sample. Removing the deadline file stops capture at the next check. A failure marker prevents resumption. After completion keep the deadline available and run `frost24_report.py` as the service user. Keep samples and reports private. The summary skips 130B/B446 pairs more than 5 seconds apart and splits episodes across gaps longer than 30 seconds. See OB-014 and the sampling code for scope and limits. No MQTT publication.

## Checks before an update

Record the running commit and keep the private configuration separate. Check for active backup jobs before switching versions. Check available storage, services, sample freshness and MQTT entity availability before and after the change. To roll back, restore the previous code by commit and keep the current database.

The panel reuses history responses for 25 seconds and energy responses for five minutes. After a clock rollback the graph omits intervals with overlapping acquisition sequences. The original samples remain subject to normal retention.

For browser recovery, repeat the preview if the profile changes. During larger jobs the service periodically checks free space and stops preparation below 128 MiB. This margin supplements the initial checks in the [backup guide](backup.en.md).
