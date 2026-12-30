# OptoBerry

[Italiano](README.md) · English · **main · 0.5.2** · [Vitotronic display](#explore-the-vitotronic-display) · [Alerts](docs/alerts.en.md) · [Changes](CHANGELOG.md) · [Installation](docs/quickstart.en.md)

**OptoBerry connects your Vitocal heat pump to Home Assistant** using a Raspberry Pi and an Optolink cable. See whether your system is heating your home or preparing hot water, check schedules and track the compressor’s estimated electricity use.

The panel works on your local network without Home Assistant or MQTT. By default, it reads data without changing your settings.

> [!NOTE]
> **AI-assisted development**
> This project includes code developed with AI assistance. The local recovery candidate has been tested with synthetic data on Debian, without physical hardware.

With the [private HTTPS gateway](gateway/README.md#english) and [backup and recovery service](docs/backup.en.md), open **Configuration** to edit names and save or restore configuration and history separately. Anyone who knows the shared password can confirm these actions. Keep the matching private key separate from each backup.

### Where to start

| Goal | Guide |
|---|---|
| Try the panel without hardware | [Local demo](#try-the-demo) |
| Set up a new Raspberry Pi | [Installation, panel and MQTT](docs/quickstart.en.md) |
| Save data or rebuild a system | [Backup and recovery](docs/backup.en.md) |
| Update an existing installation | [Checks and rollback](docs/upgrade.en.md) |

The shared code and these guides follow [main](https://github.com/GioBert/OptoBerry/tree/main). The historical v0.5.2-rc.1 tag predates browser backups. Record the installed commit and keep your profile and archives private.

The details distinguish controller commands from physical operation. The operating mode is inferred from available signals. A dash indicates missing data.

**Reference system** · Vitocal 200-S with a Vitotronic WO1C 204D controller.

Building an integration? The [register dictionary](wo1c/KNOWLEDGE.md#english) includes addresses, formulas and tables for interpreting readings and schedules.

[Vitotronic settings](docs/diagnostics.en.md#vitotronic-settings) · [Data sources and credits](NOTICE.md)

![Heating view with simulated data](images/plant.png)

## Try the demo

**Explore OptoBerry on your computer with simulated data.** You can try the panel without a heat pump, Raspberry Pi or Home Assistant.

### Start the demo

1. Install [Python 3.11 or later](https://www.python.org/downloads/).
2. On GitHub, select **Code → Download ZIP** and extract the archive.
3. Open a terminal in the folder containing `README.md` and the `src` folder. Select your operating system and run the commands.

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
py -3 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install "aiohttp>=3.9,<4"
& $py src/diagnostics.py --demo
```

</details>

<details>
<summary><strong>Linux and Raspberry Pi</strong></summary>

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "aiohttp>=3.9,<4"
python src/diagnostics.py --demo
```

On Debian and Raspberry Pi OS, if the `venv` module is missing, install the `python3-venv` package and run the commands again.

</details>

<details>
<summary><strong>macOS</strong></summary>

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "aiohttp>=3.9,<4"
python src/diagnostics.py --demo
```

</details>

**[Open the OptoBerry panel](http://127.0.0.1:8787/#plant)** on the same computer. Keep the terminal open while you explore. To stop the demo, press `Ctrl+C` in the terminal.

Select the OptoBerry logo in the panel to open the project on GitHub in a new tab.

### Explore the panel

| Page | What you can do |
|---|---|
| [Plant](docs/diagnostics.en.md) | Select a component to see how it works. [Mobile view](images/mobile.png) |
| [Trends](docs/diagnostics.en.md#views) | Compare two temperatures over time. |
| [Messages](docs/alerts.en.md) | Tell active alerts from past events. |
| [Energy](docs/energy.en.md) | Compare [estimated compressor electricity use and heat output](images/energy.png) over the last 6 or 24 hours. |
| [Configuration](docs/configuration.en.md) | Check [target temperatures and schedules](images/schedule.png). |
| [System](docs/diagnostics.en.md#views) | Find a parameter by name or address and open its technical details. |

## Schedules

Under **Configuration → Display preferences**, switch the default from **Week** to **Summary**. Summary groups consecutive days with identical schedules. The browser remembers this choice for the current site. Each calendar’s buttons switch only that schedule until the page reloads. Tap a bar or move the slider to inspect a time. Original periods remain available. Missing readings are distinct from days with no periods. A schedule does not confirm actual operation.

## Explore the Vitotronic display

**Browse familiar heat pump menus on your computer or phone.**

Check temperatures, schedules, the heating curve, diagnostics and alerts in an interface inspired by the Vitotronic controller.

![Vitotronic display showing the outdoor temperature, room setpoint and flow temperature](images/vitotronic-en.png)

*Vitotronic WO1C display with simulated data.*

After starting the demo, open [Configuration → Vitotronic display](http://127.0.0.1:8787/configuration#display) on the same computer. You can try it without connecting a heat pump.

> **Experimental feature · Read only**
>
> Browsing the menus leaves your heat pump settings unchanged. Some features are still in development.

[Mobile view](images/vitotronic-mobile-en.png) · [How to enable the display on a real system](docs/display.en.md#enable-on-raspberry-pi)

## Connect your heat pump

**Check your controller model first.** The reference system uses a Vitocal 200-S with a Vitotronic WO1C 204D controller. For other models, check compatibility before connecting the reader.

1. **Prepare your Raspberry Pi.** Follow the [installation guide](docs/quickstart.en.md) to connect the Optolink cable and start reading data.
2. **Check the first readings.** Open the panel and compare the temperatures with the heat pump display.
3. **Add Home Assistant if you wish.** MQTT provides 23 base entities or 47 in total with the [WO1C profile](wo1c/README.en.md). [Explore the three new signals](docs/quickstart.en.md#plant-signals).

<details>
<summary><strong>Technical requirements and limitations</strong></summary>

- The reference system uses a Raspberry Pi 3 running DietPi ARM64 and a single CH340 USB adapter. The reader samples 51 channels.
- The extended profile requires revision `204d041a0000044e`. Verify it before enabling the profile.
- This version supports one installation per MQTT broker. OptoBerry publishes data and accepts no commands over MQTT.
- Local writes are experimental, disabled by default and tested only in simulation.
- Automated tests cover Debian 12 installation, isolated MQTT and encrypted recovery with synthetic data. Always check your controller model and revision.

</details>

## Guides and contributions

- [Operations and rollback](docs/operations.en.md) · Update OptoBerry or restore a previous version.
- [Project principles](docs/principles.en.md) · Learn how we interpret and present data.
- [Contributing](.github/CONTRIBUTING.md) · Share findings and examples with simulated data.
- [Security](.github/SECURITY.md) · Report a problem privately.

Keep credentials, exports, inventories and photos of your installation private.

## Sources and inspiration

The [register dictionary](wo1c/KNOWLEDGE.md#english) includes addresses, formulas and schedule tables. See the [source notes](NOTICE.md) for provenance. Before reusing a conversion, check it against your controller display.

**Viessmann documentation** · Find the manual for your controller on [ViBooks](https://www.viessmann.it/it/servizi-per-te/istruzioni-d-uso.html). We used the [Viessmann 200-S and 222-S brochure](https://www.viessmann.it/content/dam/public-brands/it/prodotti/pompe-di-calore/vitocal-222-s/Vitocal%20200_222-S-R410-web.pdf/_jcr_content/renditions/original./Vitocal%20200_222-S-R410-web.pdf) and the [Vitocal 200-S data sheet, 5833079 IT](https://www.viessmann.ch/content/dam/public-brands/ch/assets_ch_it/fogli-dati-tecnici/pompe-di-calore/aria-acqua/Vitocal_200-S_IT.pdf/_jcr_content/renditions/original.media_file.download_attachment.file/Vitocal_200-S_IT.pdf) to identify model variants.

**Community projects**

- Optical communication and data interpretation · [Optolink Splitter](https://github.com/philippoo66/optolink-splitter/wiki), [OpenV](https://github.com/openv/openv/issues/480) and [vitocal200-s](https://github.com/ebonyandivory84/vitocal200-s).
- Controller profiles · [vcontrold](https://github.com/openv/vcontrold).
- MQTT command research · [Optolink Splitter](https://github.com/philippoo66/optolink-splitter).

OptoBerry is an independent project. Trademarks belong to their owners. [MIT license](LICENSE)

© 2026 GioBert · [GitHub](https://github.com/GioBert) · Built with AI

### WO1C schedule coverage

In **Configuration → System → System schedules**, choose heating circuit 2 or 3, heating or cooling buffer, ventilation or electric backup. Heating and Hot water retain their own views. Read-only collection requires daily surveys and the extended WO1C profile (or a validated local catalog) on revision 204d041a0000044e. Circulation runs on its own cycle. Older snapshots may lack services. Quiet hours rely on dated display observations when available.

Permissions refer to the selected snapshot. An excluded circuit may retain a schedule. Temporary overrides and physical operation need separate evidence. Technical references include Viessmann 6150133, pp. 204, 229, 234, 246, 256, 260, 289 and 5817955 IT, pp. 26, 30–45.
