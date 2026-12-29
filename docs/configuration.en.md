# Configuration · WO1C 204D

For home and plant names and encrypted archives open **Configuration → Backup**. The [recovery guide](backup.en.md) explains how configuration and history archives differ from the JSON and CSV reports described here.

**0.5.2** · Targets, heating and hot water schedules belong to the selected snapshot. Circulation has its own date and shows the latest valid week. An asterisk flags uncertain slots. Expand **All settings and technical details** for raw values, JSON, CSV and printing.

[Italiano](configuration.md) · [Diagnostics](diagnostics.en.md)

Open **Configuration**. Select the snapshot to export on the right, and another date or **Factory · M1** on the left. Swap dates with the arrows. Expand a row to inspect evidence, time and raw bytes. Searching by code or name spans all groups. Summary counts cover the full catalog.

## Backup scope

The [base catalog](../src/catalog.json) includes twelve bilingual entries covering room and hot water targets, heating curve, flow limit, DHW hysteresis, two permission codes and the first circuit program. Permission codes do not indicate actual consumption. An address returning data does not establish that the accessory is fitted. Eleven settings have indicative defaults. Check them against the local display.

* **JSON** includes all readings from the right snapshot, the catalog, units, version, Unix timestamps and raw hex. SHA-256 covers the UTF-8 bytes of `JSON.stringify(data)` before wrapping. It detects accidental corruption but does not authenticate the source.
* **CSV** includes all comparison rows with semicolon delimiters. Import codes as text. Filters affect the view and printout only.
* **Print** uses the browser, including its PDF option.

A sequential logical snapshot excludes firmware, full memory and registers outside the profile. The base profile also excludes weekly schedules. These files cannot be imported into the controller. Use [encrypted archives](backup.en.md) to recover OptoBerry. Store files privately. Anyone who can read the panel can export them.

## Experimental weekly schedules

Version 0.4 shows heating and domestic hot water schedules only with a compatible extended profile. The two sets of seven daily blocks appear separately. Comparisons use the original bytes. A missing day in an older snapshot cannot establish a change. JSON retains the readings and CSV includes the daily blocks. Expand a parameter to read its explanation.

Check intervals against the controller display. Phase meanings, weekday order and overlap precedence are provisional. The reader checks the full controller ID before the extended cycle. The panel sends no commands.

[Vitosoft XML](https://github.com/sarnau/InsideViessmannVitosoft/blob/main/VitosoftXML.md) · [Vitohome](https://github.com/SoulSolistice/esphome_vitohome/blob/main/scripts/README.md) · [CU401B_S](https://github.com/SoulSolistice/esphome_vitohome/blob/56efb072ca6ee7402a68418be5c0fea93ee1bf58/example/catalogs/en/cu401b_s.yaml)

These independent references help interpret events and conversions. CU401B_S is an XML-derived catalogue. Conflicting lengths or multiple events at one address require additional evidence.

## Installation and retention

Use matching collector and [panel](diagnostics.en.md) releases. Run `python3 src/diagnostics.py --demo` and open `http://127.0.0.1:8787/configuration` for two synthetic samples. Before enabling real reads, verify the model, sizes and suitability of each entry. The optional profile targets WO1C 204D.

With `writes_enabled = false` and `allow = []`, create an empty root-owned `/etc/optoberry/survey.enabled` and restart the optoberry service. The identified reader reuses eight ordinary samples and reads the others between polls. Browsers cannot issue serial requests. The collector attempts a cycle every 24 hours from the previous start without replaying missed cycles. Check timestamps after interruptions. Only complete cycles appear. Rename the enable file while stopped to suspend sampling.

Up to 30 snapshots persist in `/var/lib/optoberry/surveys.json`. The panel reads a RAM mirror and serves `GET /settings.json` through the same diagnostic routes. Use authenticated TLS or a local tunnel. Archive data separately before changing controllers or profiles. Extended site definitions and real readings remain private.

## Sources and limits

- [M1 · Viessmann 6137072 DE, pp. 100–111](https://heizungstechnik-online.de/wp-content/uploads/downloads/Montage-und-Serviceanleitung-200-S-AWB-M-E-AC-201-D.pdf#page=100) lists family defaults. [WO1C pp. 205–207](https://community.viessmann.de/viessmann/attachments/viessmann/customers-heatpump-hybrid/33274/1/Vitotronic%20200%20WO1C_2020.PDF#page=205) describes the coding plug and device-specific limits.
- [OpenV P300](https://github.com/openv/openv/wiki/Protokoll-300) and [vcontrold](https://github.com/openv/vcontrold) are community references. In this GPL-3.0 C daemon, [vcontrold.xml](https://github.com/openv/vcontrold/blob/master/xml/300/vcontrold.xml) defines units and protocols. [vito.xml](https://github.com/openv/vcontrold/blob/master/xml/300/vito.xml) maps commands to devices, addresses and lengths. Its DHW target example uses 6300. Our WO1C uses 6000. Never import addresses blindly or run two daemons on one serial port.
- [InsideViessmannVitosoft](https://github.com/sarnau/InsideViessmannVitosoft/blob/main/VitosoftSoftware.md) distinguishes installer XML from updated files. Track version and provenance of ecnDataPointType.xml, ecnEventType.xml and ecnVersion.xml in future studies. No proprietary XML is bundled or required.
