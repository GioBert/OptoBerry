# Messages and alerts

[Italiano](alerts.md) · [Setup](quickstart.en.md)

A banner appears across pages. The badge counts active signals. Open **Messages** for recent episodes. **Mark as read here** records a local browser acknowledgement for that episode. Active warnings remain visible. Only the controller can acknowledge its own messages.

Levels are info (no current signal), attention (check the display), warning (identified warning) and lockout (reserved for verified blocking conditions, none mapped yet). Missing or stale data means unknown. Always check the display. Brief signals may fall between samples.

On WO1C 204D a display warning for interrupted defrost correlated with bit 2 of byte 21 in 0700, both zero-based. 0700-AA refers to that signal. Other suffixes denote hexadecimal bit positions within their own blocks. Never transfer meanings between 0700, 0704 and 0708. Stored code 0710 alone never activates a warning.

The timeline uses SQLite samples every 30 seconds, refreshes every 30 seconds and shows up to 80 episodes from the last 24 hours in browser time. After AA, a measured stop followed by two running samples within 15 seconds with recent positive power after clearance indicates a restart. The next defrost requires separate verification. The live view may update before history.

### Automatic controller history

With the read-only WO1C monitor enabled and the revision verified, the reader uses idle time between other acquisitions for one A801 slot at a time. After the initial scan it checks the newest four positions after 30 seconds and all 30 after five minutes. Changes in those positions, the bit fields or 0710 trigger an earlier full scan. These are target waits. Scan duration and port contention add to the interval.

Before accepting a list the reader rechecks the last position and the first four. Changed snapshots are retained. Unstable scans and unfinished scans on orderly shutdown are kept separately as partial backup data and excluded from episodes. A serial fault triggers session resynchronization and an hour of A801 cooldown in the same process. Ambiguous rotations and unstable scans appear in the service log. Overwritten memory, indistinguishable events or power loss can leave gaps. Check the controller display.

## Three views of one system

- **Active signals** uses the 32-byte fields 0700, 0704 (EEV1) and 0708 (VV). The nominal interval is 30 seconds. Current status becomes unknown after 70 seconds without valid data.
- **Controller history** separates verified display transcriptions in slot order from changes in 0710. This nine-byte record may retain a code with a different time. Its BCD time is indicative, to the minute, with no time zone conversion. It cannot reliably establish clearance. The panel shows up to 30 recent changes. Only previously captured A801 records for 2C with suffix 0300 on the tested WO1C revision are interpreted. Other entries break continuity. Within a minute slot order matters and exact duration is unknown. The panel shows one snapshot at a time without querying the port. The demo shows two synthetic episodes.
- **OptoBerry observations** shows up to 80 intervals in the last 24 hours, refreshed every 30 seconds in the browser time zone. Invalid samples, clock reversal or more than 45 seconds between checks break continuity. Duration bounds use positive readings and the adjacent checks only when both limits are known. Multiple memory changes may indicate separate episodes. A cleared bit does not prove a repair.

SQLite also preserves runs of identical readings with raw values, sequence numbers, quality, endpoints and the latest available clock sample at the beginning of each run. The archive displays the latest 80 runs. The new tables survive ordinary sample pruning. [History v4 backups](backup.en.md) include these runs and stored snapshots. Old records are not automatically imported.

### Dictionary v1

In the general WO1C 204D field 0700, bit 4 of byte 5 is position 2C. If the controller confirms the reversible suction sensor message, the manual identifies a possible open Pt500A circuit. Heating remains operational and the compressor stops in cooling mode. A technician should check the sensor. Other subsystems require their own tables. Sources Viessmann 6150133 GB 09/2020 pp. 83 and 88 and 5841005 DE 09/2020 p. 93.

## Home Assistant

The all profile adds four Discovery entities from alert on the existing state topic. Check the actual IDs after Discovery.

- `binary_sensor.vitocal_alert_active` indicates any active signal.
- `sensor.vitocal_alert_level` shows the highest priority.
- `sensor.vitocal_alert_it` provides the Italian description.
- `sensor.vitocal_alert_codes` lists up to 20 positions or none.

Availability requires the publisher, all three current blocks and telemetry within 45 seconds. Import the [optional persistent notification](../examples/alert-notification.yaml) as a single automation after checking IDs. It retains the latest notification with its time. Consult live sensors for current state. To roll back, disable the automation and clear only the four alert Discovery configurations with empty retained payloads.

To extend [alerts.py](../src/alerts.py), match display text, controller variant, source block and both transitions. Test a synthetic sample and the same bit in a different block.
