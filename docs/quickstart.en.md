# Install on a new Raspberry Pi

**Already running?** [Upgrade and rollback](upgrade.en.md)

[Italiano](quickstart.md) · [Home](../README.en.md)

**Recovering an installation?** Follow [recovery](backup.en.md) before running the installer. Standard setup asks for home and plant names and creates a new private identity.

## Get the code

Use Git to download the main branch and check that the selected commit passed the project checks on GitHub. Run the installation commands on the Pi from that revision. Record the full SHA privately.

```sh
git clone --branch main --single-branch https://github.com/GioBert/OptoBerry.git
cd OptoBerry
git rev-parse HEAD
```

## 1. Check hardware

Use Debian 12 or compatible Linux with systemd, Python 3.11+, one CH340 USB adapter (1a86:7523) and WO1C 204D. Confirm the adapter matches the path below. The extended profile requires revision 204d041a0000044e. Other controllers and cables require separate validation. Stop competing readers. Leave writes disabled. Use a fresh system. For an existing installation see [operations](operations.en.md).

Run from the extracted source directory on the Pi. The installer uses apt, creates a service account, runs tests and starts acquisition. Allow at least five minutes for slow channels.

```sh
ls -l /dev/serial/by-id/usb-1a86_USB_Serial-if00-port0
sudo bash scripts/install.sh
sudo systemctl status optoberry
sudo python3 -B /opt/optoberry/current/optoberry.py status
```

## 2. Open the panel

Confirm 51 channels. If the reader fails, inspect `sudo journalctl -u optoberry -n 25` locally. Check cable, controller ID and free space. On the Pi run the first line. Run the second on your computer with the correct SSH account and host.

```sh
sudo sh scripts/install-panel.sh
ssh -N -L 127.0.0.1:8788:127.0.0.1:8787 user@host
```

Open [Plant](http://127.0.0.1:8788/#plant) while the tunnel is active. The panel is local and unauthenticated. Stop the tunnel with Ctrl+C.

For browser name changes and backups, set up the [private HTTPS gateway](../gateway/README.md#english) and [recovery service](backup.en.md). The tunnel alone provides panel access.

## 3. Optional extended readings

After confirming the revision and read-only configuration, enable the schedule and additional channels with the first command. The second enables configuration snapshots. Omit either feature if unused. The restart briefly interrupts sampling. No complete configuration is available until the survey finishes.

```sh
sudo touch /etc/optoberry/wo1c.enabled
sudo touch /etc/optoberry/survey.enabled
sudo systemctl restart optoberry
```

For rollback on this new setup, rename only the flags you added and restart the reader. See [WO1C](../wo1c/README.en.md) and [Energy](energy.en.md) for the optional balance timer.

## 4. Optional MQTT and Home Assistant

One installation per broker. Use a TLS broker on 8883, account optoberry, access restricted to publishing state and availability. Prepare three private files outside the repository. Copy [the example](../examples/mqtt.env.example) to ~/mqtt.env with your broker DNS name, put the CA certificate in ~/mqtt.crt and the password alone in ~/mqtt.pass without a trailing newline. Protect them with mode 600. Use a new configuration only.

```sh
sudo apt-get install python3-venv
sudo python3 -m venv /opt/optoberry/mqtt-venv
sudo /opt/optoberry/mqtt-venv/bin/pip install paho-mqtt==2.1.0
sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin optoberry-mqtt
sudo install -m 600 ~/mqtt.env ~/mqtt.crt ~/mqtt.pass /etc/optoberry/
python3 -B src/mqtt_examples.py channels > ~/channels.json
sudo install -m 644 ~/channels.json /etc/optoberry/
sudo install -m 644 systemd/optoberry-mqtt.service /etc/systemd/system/
sudo mkdir -p /etc/systemd/system/optoberry-mqtt.service.d
printf '%s\n' '[Service]' 'ExecStart=' 'ExecStart=/opt/optoberry/mqtt-venv/bin/python -B /opt/optoberry/current/publisher.py' | sudo tee /etc/systemd/system/optoberry-mqtt.service.d/python.conf
sudo systemctl daemon-reload
sudo systemctl enable --now optoberry-mqtt
sudo systemctl status optoberry-mqtt
python3 -B src/mqtt_examples.py base > ~/discovery-base.json
python3 -B src/mqtt_examples.py all > ~/discovery-all.json
```

Choose **one** JSON file. Base provides 23 sensors. All provides 47 with the WO1C extension. The generator is offline. Verify MQTT Discovery is enabled in Home Assistant and the prefix is homeassistant. Check IDs before publishing. Using a separate authorized MQTT client, publish each object's value as JSON to its key (topic), retained, QoS 1. Never publish the whole file to a single topic. State on optoberry/v1/state is transient. Availability on optoberry/v1/availability is retained. Verify readings and timestamps. To withdraw, stop and disable optoberry-mqtt and send an empty retained payload only to the Discovery topics you created.

## Plant signals

The full profile adds three read-only binary sensors compared with rc.4. The base profile stays unchanged.

| Name | What it means |
|---|---|
| Heating pump command | The controller requests the heating circuit pump. This does not measure flow. |
| Defrost buffer | The controller signals buffer use for defrosting. |
| Possible defrost | Both the buffer signal and the compressor are active. Check the controller display before drawing conclusions. |

A missing or stale input makes the corresponding sensor unavailable. A temperature target may reuse its last confirmation for up to 120 seconds. Check its age and reuse attributes.

<details>
<summary>Upgrading from 44 to 47 entities</summary>

Save existing Discovery messages. Generate the full profile as shown above and compare topics and identifiers. After updating the publisher, update the two temperature targets and add the three new binary topics. If already present, check identifiers before replacing them. To revert, restore changed messages and withdraw only newly added topics. See [MQTT details](../wo1c/README.en.md#ob-011--mqtt).

</details>
