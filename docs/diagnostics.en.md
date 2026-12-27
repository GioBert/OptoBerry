# Local diagnostics

**0.5.2** · Plant shows the likely operating mode first. The heating difference appears only during probable heating when readings are within 15 seconds of each other. Select a component for details. Expand the technical section for the diagram and raw values.

[Energy](energy.en.md) · DHW charging, tank temperature trends and estimated compressor electricity use.

[OptoBerry](../README.en.md) · [Italiano](diagnostics.md)

The optional read-only page uses the existing collector. It works without MQTT, Home Assistant or Internet access. The WO1C 204D profile has 51 channels. Opening a page adds no requests to the heat pump.

## Access

With the collector already installed on Debian with systemd, install the distribution package `python3-aiohttp`. Check that the source protocol matches the collector version. Run `sudo sh scripts/install-panel.sh` from the repository directory. This enables optoberry-panel.service and optoberry-history.socket. HTTP listens only on 127.0.0.1 port 8787.

On your computer run `ssh -N -L 127.0.0.1:8788:127.0.0.1:8787 user@host` with your authorised account and host. Verify the host key before accepting it. Open [the local page](http://127.0.0.1:8788/). Stop forwarding with Ctrl+C. Use the same approach on a VPN. Anyone able to access the local port can see the data. Keep it off public networks.

For a separate demonstration, use Python 3.11 or later with aiohttp 3.x, run `python src/diagnostics.py --demo` from the source directory and open http://127.0.0.1:8787/. The DEMO badge identifies synthetic data.

For links from another site, use `/open` behind an authenticated HTTPS proxy. Only an explicit top-level GET navigation without a query can fetch the static page at this path. The source of the click is not verified. Fetch metadata does not replace authentication. Bookmark the root URL. Cross-site requests to the APIs remain blocked.

## Views

* **Plant** shows temperatures and power. The diagram represents functions. Actual piping may differ. The operating mode is inferred from two consistent compressor and power samples. Other components may run while the compressor is off.
* **Trends** compares up to two series with at most 480 buckets per series. Lines show averages, vertical bars show extremes. The table and CSV contain aggregates. CSV timestamps use UTC. Average numeric states are not instantaneous codes. The seven-day window depends on available samples. Detected interleaved bins are excluded after clock changes. Avoid calculating durations across gaps.
* **Messages** distinguishes historical codes from status blocks. The 2C alternatives refer to the September 2020 WO1C manual. Check the controller display. The page does not include a comprehensive fault dictionary.
* **System** supports lookup by address or label. Technical view adds raw bytes. A indicates a specific cross-check, B a catalogue interpretation and C a hypothesis. Technical view grants no extra privileges.

## Operation

The browser receives an initial snapshot and incremental events over SSE every five seconds. Hidden tabs close the connection. The page indicates loss of contact after 15 seconds and hides values older than twice the sampling interval plus ten seconds. History refreshes every 30 seconds to five minutes. A socket-activated process reads SQLite in read-only mode. The web service cannot access the control socket or serial device.

Check the services with `systemctl status optoberry-panel optoberry-history.socket`. To stop and disable the panel run `sudo systemctl disable --now optoberry-panel.service optoberry-history.socket`. Collection and MQTT remain independent.

## Vitotronic settings

Open the [local demo](http://127.0.0.1:8787/configuration#vitotronic) and explore Heating, Hot water, System and Information. The experimental Vitotronic display is included in the demo and can be enabled on a real system. The demo simulates schedules. The public base profile has 12 parameters. Some fields require additional snapshots. Circulation uses a separate reading.

Use this [synthetic example](../examples/display-reference.example.json) to record your own display. Enter the ISO date, five flow temperatures at +20, +10, 0, −10 and −20 °C outdoors, slope, offset and room target. Optional Monday entries contain start and end in minutes from midnight and the phase code. Omit unknown periods. Keep your completed file outside Git and readable by the panel service. Anyone with panel access can see these values.

Configuration shows daily settings alongside current readings. Selecting a different snapshot only affects archive values. Open Compare and registers (/configuration#registers) for original bytes, comparisons and exports. Overlapping periods use separate lanes. Monday labels require matching observations. Controller commands are excluded.

The optional local /etc/optoberry/display-reference.json contains dated observations only. No curve is estimated when absent. Never distribute private readings. Demo data is synthetic. To roll back, restore src/diagnostics.py, panel/configuration.html, panel/configuration.js, panel/configuration.css and panel/alerts.js from the same previous release. No database migration.

In Plant select Live or Partial data to check availability and stale readings. Controller alerts remain separate.

## Vitotronic display

The display is experimental and read-only. It uses the existing stream. For systemd installations, check the current command with `systemctl cat optoberry-panel`. For the standard unit, open `sudo systemctl edit optoberry-panel` and add the following override.

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/python3 -B /opt/optoberry/panel/diagnostics.py --live-display
```

Restart only the panel with `sudo systemctl restart optoberry-panel`. To disable the feature remove only the added block, reload systemd and restart the panel. Keep local observations out of Git.

### Running from source

Start the panel with `python src/diagnostics.py --live-display` and open Configuration → Vitotronic display (`/configuration#display`). To disable it restart the panel without the option and reload the page. With `--demo` the synthetic profile always takes precedence. The view sends no commands. It only uses the event stream and survey already loaded by Configuration. HA is optional.

The house shows the normal room setting. Separate HC1 targets expire after 120 seconds. Stream readings disappear after 16 seconds without updates. Curve settings and indicative schedules use the latest loaded survey, valid for 25 hours. Reload to pick up a newer survey. Historical comparisons do not affect this display. Open help for sources and timestamps. Check the active program on the controller.

### Phase 5 · Schedules and status

Choose a day from Heating, Hot water or System. Information opens the controller’s day directly, or Monday if the clock is unavailable. Use left and right for days and up and down for periods. The yellow line shows controller time from 08E0. Overlapping periods do not establish priority. No mode is inferred in gaps.

HC1 and DHW use the daily survey. Circulation uses the latest WO1C week, valid for 25 hours. Buffer, electric and quiet schedules show only Monday from the optional dated reference. Curve points are also dated. Permissions 6015 and 7902 are separate from shared outputs 0488 and 0489. B000 and demands 1180 and 1185 are codes. Demands and active DHW target expire after 180 seconds. Check unconfirmed states on the controller.

### Phase 6 · Diagnostics and alerts

Open Diagnostics on the display or hold ? on the home screen. Use ◀ and ▶ to browse six pages. ▼ goes to the refrigerant circuit and from there to the loads. Measurements may have different timestamps. A dash means missing, stale or invalid data. Unconfirmed actuator percentages are excluded.

Alerts uses the same status as Messages. Blocks 0700, 0704 and 0708 must be available and recent. The first byte of 0710 is shown separately as the last stored code, even after clearance. Use ▲ and ▼ in Details to browse up to 20 codes. The Messages link opens the history in a new panel tab. Check alerts on the controller. No acknowledgement, deletion or changes are available.

### Phase 7 · Operating log, settings and help

Under Information → Operating log use ▲▼ for weeks, ◀▶ for four rows, OK or tap for details. Press ? for contextual help and ↩ to restore your selection. CW is the displayed week number. The yellow date identifies the observation. The year of each week and the specific channel meanings are unconfirmed. No totals are computed and no gaps are filled.

Under Settings only Time/date reads register 08E0. Language, units, name and qualitative levels come from the physical display observation. The OptoBerry language remains independent. No edits or resets are available.

With --live-display an optional /etc/optoberry/display-observations.json file can be supplied separately from display-reference.json. Keep it outside the repository. Accepted data, including the circuit name, will be visible to Configuration users. Reload after updates. Synthetic example with one row in CW, T.in °C, T.out °C, HP1 h, HP2 h, AC h, NC h order

```json
{"day":"2025-01-06","weeks":[[1,6.5,4.5,24,0,1,0]],"settings":{"language":"EN","unit":"C","contrast":"middle","control":"above","saver":"below","circuit":"HC 1"}}
```

An ISO date is required. Up to 53 distinct week numbers are accepted in supplied order. An invalid row invalidates the entire table. Preferences are checked independently. Levels below, middle and above refer to the midpoint. Missing data stays unavailable. Withdraw the local reference and reload to return to the view without observations.
