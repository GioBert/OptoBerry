# Vitotronic display

[Italiano](display.md) · [Diagnostics](diagnostics.en.md) · [Project](../README.en.md)

**Browse heat pump menus without changing settings.** This experimental display is read only. Use the controller to acknowledge an alert or verify the active mode.

## Try the demo

[Start the demo](../README.en.md#try-the-demo) and open [Configuration → Vitotronic display](http://127.0.0.1:8787/configuration#display) on the same computer. All data is simulated.

[Home screen](../images/vitotronic-en.png) · [Mobile view](../images/vitotronic-mobile-en.png)

## Using the controls

Press ☰ to open the menu. Use ▲ and ▼ to select an item, OK to open it, ↩ to go back and ? for help. You can also tap items.

![Demo menu with Heating selected](../images/menu-en.png)

- **Heating** · Check target temperatures, the heating curve and schedules.
- **Hot water** · Check the target temperature and production and circulation schedules. Check pump status separately to see whether it is running.
- **System** · Browse available buffer, electric heating and quiet mode schedules.

## Enable on Raspberry Pi

Use the [panel tunnel](diagnostics.en.md#access) to open [the display](http://127.0.0.1:8788/configuration#display) after restarting. On rc.4, [upgrade the panel and reader first](upgrade.en.md).

The display is experimental and read-only. It uses the existing stream. For systemd installations, check the current command with `systemctl cat optoberry-panel`. For the standard unit, open `sudo systemctl edit optoberry-panel` and add the following override.

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/python3 -B /opt/optoberry/panel/diagnostics.py --live-display
```

Restart only the panel with `sudo systemctl restart optoberry-panel`. To disable the feature remove only the added block, reload systemd and restart the panel. Keep local observations out of Git.

### Running from source

Start the panel with `python src/diagnostics.py --live-display` and open Configuration → Vitotronic display (`/configuration#display`). To disable it restart the panel without the option and reload the page. With `--demo` the synthetic profile always takes precedence. The view sends no commands. It only uses the event stream and survey already loaded by Configuration. HA is optional.

## Data sources and freshness

The house shows the normal room setting. Separate HC1 targets expire after 120 seconds. Stream readings disappear after 16 seconds without updates. Curve settings and indicative schedules use the latest loaded survey, valid for 25 hours. Reload to pick up a newer survey. Historical comparisons do not affect this display. Open help for sources and timestamps. Check the active program on the controller.

## Schedules and status

Choose a day from Heating, Hot water or System. Information opens the controller’s day directly, or Monday if the clock is unavailable. Use left and right for days and up and down for periods. The yellow line shows controller time from 08E0. Overlapping periods do not establish priority. No mode is inferred in gaps.

HC1 and DHW use the daily survey. Circulation uses the latest WO1C week, valid for 25 hours. Buffer, electric and quiet schedules show only Monday from the optional dated reference. Curve points are also dated. Permissions 6015 and 7902 are separate from shared outputs 0488 and 0489. B000 and demands 1180 and 1185 are codes. Demands and active DHW target expire after 180 seconds. Check unconfirmed states on the controller.

## Diagnostics and alerts

Open Diagnostics on the display or hold ? on the home screen. Use ◀ and ▶ to browse six pages. ▼ goes to the refrigerant circuit and from there to the loads. Measurements may have different timestamps. A dash means missing, stale or invalid data. Unconfirmed actuator percentages are excluded.

Alerts uses the same status as Messages. Blocks 0700, 0704 and 0708 must be available and recent. The first byte of 0710 is shown separately as the last stored code, even after clearance. Use ▲ and ▼ in Details to browse up to 20 codes. The Messages link opens the history in a new panel tab. Check alerts on the controller. No acknowledgement, deletion or changes are available.

## Operating log, settings and help

Under Information → Operating log use ▲▼ for weeks, ◀▶ for four rows, OK or tap for details. Press ? for contextual help and ↩ to restore your selection. CW is the displayed week number. The yellow date identifies the observation. The year of each week and the specific channel meanings are unconfirmed. No totals are computed and no gaps are filled.

Settings reads the clock from 08E0. With read-only WO1C monitoring, optional `/etc/optoberry/display-preferences.enabled` at reader startup and live display enabled, three settings can come from Optolink. Language (7001, one byte), unit (B200, byte 3 of 6) and HC1 name (B280, bytes 2–41 UTF-16LE) expire independently. The reader samples each every 15 minutes. Missing values or values older than 30 minutes fall back to dated observations where available. Bars remain descriptive. The circuit name can be private and is excluded from MQTT. The panel language remains independent. Editing is unavailable.

With --live-display an optional /etc/optoberry/display-observations.json file can be supplied separately from display-reference.json. Keep it outside the repository. Accepted data, including the circuit name, will be visible to Configuration users. Reload after updates. Synthetic example with one row in CW, T.in °C, T.out °C, HP1 h, HP2 h, AC h, NC h order

```json
{"day":"2025-01-06","weeks":[[1,6.5,4.5,24,0,1,0]],"settings":{"language":"EN","unit":"C","contrast":"middle","control":"above","saver":"below","circuit":"HC 1"}}
```

An ISO date is required. Up to 53 distinct week numbers are accepted in supplied order. An invalid row invalidates the entire table. Preferences are checked independently. Levels below, middle and above refer to the midpoint. Missing data stays unavailable. Withdraw the local reference and reload to return to the view without observations.
