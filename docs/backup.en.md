# OptoBerry backup and recovery

[Italiano](backup.md) · [Installation](quickstart.en.md)

| Situation | Procedure |
|---|---|
| The installation works and you want to save or merge data | [HTTPS browser](#in-a-browser-with-the-private-https-gateway) or [console](#prepare-backups-from-the-console) to create backups |
| The Pi storage failed | [Explicit restore](#explicit-restore) on a clean system, configuration first and history second |
| Only the software needs updating | [Upgrade](upgrade.en.md) while keeping the identity and database |

Standard setup asks for home and plant names before starting the reader. Use short labels without addresses or personal details. Each installation gets a private UUID v4 even when names match. Choose **Rename** in the console to change both names and refresh the system backup. The UUID stays the same. One instance per installation, no central directory or geolocation.

## In a browser with the private HTTPS gateway

Open **Configuration** to view or edit home and plant names. The UUID stays unchanged. Refresh your configuration backup after renaming. Protected actions require the shared password again. The heat pump remains read-only.

Under **Backup and restore**, choose **Configuration** or **History**.

1. Select **Create backup** and download the private .agekey file. Check the download. Each backup uses a different key.
2. Enter the panel password and download the matching .age file. Keep the key separately in a vault. Lost keys cannot be recovered.
3. To verify, select **Restore**, choose both files and enter the password. The Pi receives the key over HTTPS for verification. Close the preview to leave data unchanged.
4. Check the summary, enter the password again and confirm to apply. Configuration restores profile files for the same installation and restarts the panel. Restored MQTT settings stay pending and the existing connection remains active. Reader flags take effect on next startup. History adds missing samples and retains newer data. Conflicting sequences, a different identity or more than 30 distinct recovered surveys stop recovery. Recovered surveys are kept separately from reader rotation.

Use trusted files only. The ID identifies the installation without certifying file origin. One session at a time, 1 GiB per archive, 5 million records total. Allow at least 3600 MiB free on the Pi for history and enough device storage for downloads. Private job files expire after 20 minutes idle. Previous configuration files remain under /var/lib/optoberry-recovery for administrators only. Power loss may interrupt a multi-file restore. For empty storage use the administrative procedure below.

Requires age, initialized identity, standard panel with --installed-profile and gateway on the same host. Use a private proxy forwarding Origin, cookies, custom headers and 768 KiB POSTs. Keep the Unix socket and local panel private. Stop and disable optoberry-recovery.service to turn browser management off.

### Enable browser recovery

From the same revision as the reader, after checking the [gateway](../gateway/README.md#english), run on the Pi

```sh
sudo install -m 644 systemd/optoberry-recovery.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now optoberry-recovery.service
sudo systemctl is-active optoberry-access optoberry-panel optoberry-recovery
```

Sign back in and check the names in **Configuration → Backup**. If the profile changes after preview, reopen and verify the archive. Allow space for staging and the WAL. The service rechecks free space during preparation. On failure keep the originals and check space, size and key before retrying.

## Prepare backups from the console

Without the web recovery service, choose an action and archive under **Configuration → Backup**. Run the displayed command in the Pi admin console. Alternatively open the menu directly.

```sh
sudo python3 -B /opt/optoberry/current/optoberry.py backup
```

1. Prepare a dedicated [age](https://github.com/FiloSottile/age) key pair per installation on a trusted computer. With age installed, in a private directory on separate media run `age-keygen -o recovery.agekey` and `age-keygen -y recovery.agekey > recipient.txt`. Keep two protected copies of the private key separate from archives. Losing it prevents recovery. Only recipient.txt is needed on the Pi for export. Protect it against substitution.
2. **Export** system then history. For each, enter a new absolute .age path and the public file path. Use private local storage with Unix permissions, hard links, ample space and generic dated filenames. Keep a copy off the Pi. Record code revision, provenance and encrypted file SHA-256 separately.
3. **Verify** both archives on the matching instance or a trusted recovery host. Enter archive and private key paths. Use a regular key file with mode 600. Verification checks decryption, format, identity where available and SQLite integrity in private temporary storage. History requires the system identity. Check provenance against the separate record because anyone with the public key can create another archive. Disconnect key media afterwards. Rehearse recovery periodically.

## Explicit restore

Start with clean Debian and a compatible source revision containing this procedure. Keep Optolink disconnected. Skip ordinary installation.

```sh
sudo bash scripts/install.sh --recover
sudo python3 -B /opt/optoberry/current/optoberry.py backup restore system
sudo python3 -B /opt/optoberry/current/optoberry.py backup restore history
```

Setup leaves the reader disabled. Enter paths as for verification. Check date, kind and system names before typing RESTORE. A blank system adopts the system archive identity. History is optional and requires that identity and an empty data directory before first startup. No merge, overwrite, write permission or command replay. On failure, preserve originals and restart with fresh storage. Power loss during multi-file publication may leave an incomplete set.

Check profiles, permissions and hardware before connecting. Only after admin review, start separately with `sudo systemctl enable --now optoberry.service` and continue from [step 2](quickstart.en.md). Never run two readers against the same device.

## Scope and retention

- **system** includes admin-only installation.json, optional equipment.json, initial.json, display-reference.json, display-observations.json and the presence of wo1c.enabled, survey.enabled and display-preferences.enabled under /etc/optoberry. Write permissions always start disabled. Reinstall software and units from source.
- **history** contains committed data.sqlite samples in sequence order and optional `surveys.json` and `restored-surveys.json` under `/var/lib/optoberry`. Surveys are read separately. New samples expire after seven days. Up to 30 current surveys are retained. The restored sequence range and a separate copy of the imported surveys survive rotation. Keep encrypted originals for previous intervals only as long as needed.
- **Excluded** commands and outcomes, caches, attempts and temporary campaigns, custom catalogs, OS, networking, overrides, photos, users, keys, sessions, MQTT credentials and Home Assistant data. Configure access and integrations separately. Panel JSON and CSV remain reference exports. No automatic replication.

## Recovered settings

Only two config.toml permissions are supported. The archive normalizes them to writes_enabled=false and allow=[] and recovery checks the standard installer already supplied those values. Unknown configuration fields stop export.

The standard unit loads panel-profile.json on startup. The exporter recognizes the documented single-line ExecStart and drop-ins under /etc/systemd/system, including --live-display and --equipment-file with a regular JSON file directly in /etc/optoberry. The inventory becomes equipment.json. Shell instructions and original paths are excluded. Review the two booleans live and equipment before installing the panel. Set either to false to disable that view. Restoring equipment makes its contents visible to panel readers when enabled.

For MQTT only the DNS host and validated 23-channel mapping are staged as mqtt.env.pending and channels.json.pending, admin-only. Check them against the intended broker and sensor identifiers. To reconnect explicitly, follow [MQTT setup](quickstart.en.md) with those reviewed files as the source for mqtt.env and channels.json instead of regenerating the mapping. Supply the certificate and credentials separately. No automatic connection or discovery.

## Read the recovered archive

The panel keeps its rolling window. Use the private console to list UTC dates and counts, inspect a register on a listed date or read the original restored surveys. Replace the sample date and address. Output is private. Rows include UTC seconds, local time, address, value, unit, quality and raw hex.

```sh
sudo python3 -B /opt/optoberry/current/optoberry.py backup browse
sudo python3 -B /opt/optoberry/current/optoberry.py backup browse 2025-01-06 0105
sudo python3 -B /opt/optoberry/current/optoberry.py backup browse surveys
```

The imported rows remain on disk and are included in later exports. Check capacity before recovery. The older reader does not honor retention boundaries. Keep the encrypted original before any downgrade.

## Format

age X25519 recipient, UTF-8 JSON Lines. The optoberry header (system v3, history v4) holds kind, UUID, Unix creation time, names (placeholders for history) and allowed files. Each sample contains sequence, UTC, local ISO time with offset, address, hex payload, value, unit, quality and hex frame. Diagnostic runs and snapshots already in the database follow the samples, including recorded A801 frames and display transcriptions. Photos are excluded. The v4 trailer counts samples (rows), intervals (run) and snapshots (batch) separately. Web recovery skips duplicates, extends compatible runs and rejects conflicting overlaps. Legacy v3 history remains readable without these records. Reading v4 requires an updated application. Limits are 4 MiB header, five million records total, 2 KiB per sample and 8 KiB per diagnostic row. Trial v1 home and plant fields migrate to names in memory. Version 2 remains readable without the new options. Unknown versions are rejected. Only these schemas are supported, excluding disk images and arbitrary databases.
