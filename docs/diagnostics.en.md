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

The optional local /etc/optoberry/display-reference.json contains dated observations only. No curve is estimated when absent. Never distribute private readings. Demo data is synthetic.

In Plant select Live or Partial data to check availability and stale readings. Controller alerts remain separate.

## Vitotronic display

[Display guide](display.en.md) · Demo, setup, menus and data sources.

To return to rc.4, restore the complete panel and matching units, including original overrides. Follow the [rollback instructions](upgrade.en.md#rollback).

## Icons and Safari sign-in

When a proxy uses HTTP Basic authentication, background icon requests may trigger a login prompt. With Nginx, include [this example](../examples/nginx-icons.conf) inside the server block. Copy only `mark.svg`, `favicon.ico` and `apple-touch-icon.png` from `panel/` to `/var/www/optoberry-icons/`. Keep network restrictions at server level and authentication in the protected panel location. Test the configuration before reloading Nginx. Without credentials, verify that only icons return 200 and that the page and APIs still require authentication. To roll back, remove the include and reload Nginx. This example does not change browser password storage.

## HTTPS panel access

[Sign in, sign out and recover a password](../gateway/README.md#english) on a private panel with the optional session gateway.
