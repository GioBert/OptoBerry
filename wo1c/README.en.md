# WO1C reading reference

[Italiano](README.md) · [OptoBerry](../README.en.md) · [Energy](../docs/energy.en.md)

Scope: CU401B_S, controller ID 204D, software index 26, Vitosoft 300 SID1 8.0.6.4. This offline reference does not change the polling plan. Other firmware may differ.

Look up a hexadecimal address in [addresses.csv](addresses.csv) or a decimal Vitosoft event ID in [events.csv](events.csv). Import all fields as text using a semicolon delimiter. A vertical bar separates multiple entries. Several fields can share one address. Never treat a software ID as an address.

To add local names, data types and units from a trusted type 356 XMLV export, run these commands from the repository root. Choose a new output file outside the repository. Keep original exports and the resulting index private.

```sh
python wo1c/join_export.py ../export.xmlv ../local-index.csv
python wo1c/test_reference.py
```

The index covers nine programmes and 504 slots. HC1, DHW and circulation matched uniquely in this sample. For the other six, candidate_addresses is a proposal and matching_bases lists alternatives among the nine bases. Local joins return all alternatives. Never use the index as a polling plan.

[Dictionary and sources](KNOWLEDGE.md#english)

## 0.4.2 · Readings and charts

The reader uses idle slots between the 51 regular channels. The extension requires the verified profile, disabled writes, an empty command allowlist and `/etc/optoberry/wo1c.enabled`. Keep trials disabled. Allow time for the first pass and all 56 schedule slots after restart. The panel and publisher share a snapshot.

| Register | Field | Nominal minimum interval |
|---|---|---|
| 160D | Mean outdoor temperature | 90 s |
| 1180, 1185 | Heating and DHW demand at byte 2, active DHW target at bytes 4–5 of 1185 | 45 s |
| 03C1 | Flow switch code | 45 s |
| 01C3, B404 | Primary supply and liquid refrigerant | 45 s |
| B434, B40B | Actual and target superheat in K | 45 s |
| 1620, 1622, 1624, 1626, 1628 | Hours in load classes 1–5 | 6 h |

Offsets start at zero. Probe readings use signed little-endian tenths. A nonzero third byte excludes the reading. Demand remains coded. Switch polarity needs confirmation and does not indicate flow rate. Percentages use the sum of the five classes, which can differ from 0580. No automatic energy scaling change.

Compare 0105 with 1280 and B434 with B40B under stable compressor operation. B404 is also selectable. Four new series start at upgrade time. Aggregates are available as CSV. Statistics use 0480 over the last 24 hours. Every observed 0→1 transition counts as a start. Only cycles with a subsequent stop enter the mean. Invalid records and gaps over 20 s break cycles. Runtime sums observed intervals starting in state 1. Coverage shows the fraction of the day observed.

`python3 -B src/wo1c_plus.py` lists the 14 Discovery configurations. Check identifiers, topics and permissions before publishing. The 47 entities comprise 23 base sensors, 3 WO1C sensors, 14 extra readings, 4 alert entities and 3 binary states. Each `wo1c.extra` entry in `optoberry/v1/state` holds [Unix seconds, value]. Expiry is 180 s, 300 s for the outdoor mean and 7 h for load classes. Charts and statistics live in the panel. For rollback restore the previous reader and panel, remove only newly created configurations and restart the reader, publisher and panel. The SQLite schema is unchanged.

## Verification on the controller

In the initial read-only run all 56 circulation slots matched event 7543. All 14 pairs of 1800 and 1280 within 15 seconds agreed with the compressor idle. The third byte was 00 in all 66 B404/B407/B408/B434/B40B samples. Check active operation and invalid sensor states before adding sensors.

The exported energy events specify NoConversion. Alternate definitions at 1650 and 1670 specify a 0.1 scale. Verify the accounting period and units against the display before relying on absolute totals.

| Basis | Meaning |
|---|---|
| candidate | Identical data at multiple bases. Tentative HC2 9238, HC3 9270, ventilation 93C0, cooling buffer 93F8. Buffer 92A8 and electric backup 9350 also match each other. |
| array | All 168 bytes match the weekly XMLV array. The event links to its base address. |

## Candidate channels

For three-byte temperature and pressure responses, test the first two bytes as little-endian tenths and retain the third status byte. Confirm negative temperatures, missing sensors and invalid values before use. Counts below are same-second matches against changing XMLV values from the same software. They do not establish independent measurement accuracy.

| Address | Candidate | Pairs |
|---|---|---|
| 1800 / 1280 | HC1 target flow, two bytes at offsets 0 / 4 respectively | 2 / 2 |
| 01C1 / 01C3 | Outside / primary flow temperature | 8 / 8 |
| 01C5 / 01C6 | Secondary flow / return | 8 / 7 |
| 01C8 / 01CB | Hot gas / buffer | 7 / 8 |
| 01CD / 01DE | Upper DHW / EEV1 suction | 8 / 7 |
| B404 | Liquid refrigerant temperature | 8 |
| B407 / B408 | Evaporation / condensation | 7 / 8 |
| B409 / B40A | Suction / hot gas | 8 / 8 |
| B434 / B40B | Actual / target superheat | 8 / 8 |
| 06B0 / 06B2 | EEV1 suction / condenser pressure in tenths of a bar | 7 / 7 |
| B410 / B411 | Suction / discharge pressure in tenths of a bar | 8 / 8 |

Compare 1800 with 1280 across modes. Zeroes do not prove a mapping. A800 and A801 are indexed records and should stay outside periodic polling.

## Energy and schedules

Candidate compressor 1 totals: space heat 1640, DHW heat 1650, space electricity 1660, DHW electricity 1670. With observed factor 163F equal to 1, estimate kWh as four-byte little-endian count × factor / 10. Event 8946 also labels 1640 as kW. Retain the raw count. Compare the same period with the controller’s weekly totals. A ratio cannot detect common scaling. For example, 12,000 and 4,000 counts yield 1,200 and 400 kWh at factor 1, with ratio 3 either way. Avoid daily differences until the accounting window is known. OptoBerry integrates 16A4 in watts separately.

16A0 / 16A1 are thermal output candidates for stages 1 / 2. 16A4 / 16A5 are their electrical counterparts. Do not assign 16A1 to DHW. Check valve state and transitions. Validate stage 2 on suitable equipment.

Schedule bases 9200, 92E0 and 9318 cover HC1, DHW and circulation. Each has seven days of eight slots each. Indices start at 1. Matches are unique within the observed sample. Verify on each controller.

The CSV files were rebuilt by matching observed bytes to exported events. Earlier research also consulted ViessData DP_CU401B_S, the [pinned Vitohome profile](https://github.com/SoulSolistice/esphome_vitohome/blob/56efb072ca6ee7402a68418be5c0fea93ee1bf58/example/catalogs/en/cu401b_s.yaml) and [OpenV issue 480](https://github.com/openv/openv/issues/480).

## Second read-only trial

All 16 additional addresses responded on one compatible controller, covering 21 experimental fields. Offsets start at zero. No new MQTT entities are published.

| Addresses | Bytes per request | Interpretation to verify |
|---|---:|---|
| 160D, 01C3 | 3 | Mean outside and primary flow temperatures in tenths of a degree with separate status |
| 1180, 1185 | 10 | HC1 and DHW demand at byte 2, target at bytes 4–5 in tenths of a degree. Mode at byte 1 and 0 respectively. DHW nominal output at bytes 6–7 |
| B446, 03C1, 03C3 | 1 | Defrost output, flow switch and external lockout. Check polarity and transitions |
| 0671 | 2 | EEV1 position in the first byte |
| 1620, 1622, 1624, 1626, 1628 | 2 | C1 load class hours. Compare increments against 0580. The initial sum differs from the total |
| 0582, 0502 | 4 | Primary source runtime in seconds and count. Zero values remain unconfirmed |
| 0A06 | 3 | Humidity with observed status 06. Exclude from publication |

Initial observations with the compressor idle require further tests in active modes. Run python -B tests/run.py from the repository root for synthetic tests.

## Diagnostics from saved captures

Run `python -B src/wo1c_snapshot.py path/live.jsonl path/live2.jsonl` from the repository root with private files from the same controller and run. The JSON contains two HC1 target histories and raw DHW circulation data. No serial access is needed.

Bytes 4–5 of 1280 are checked against 1800. Bytes 2–3 are checked against bytes 4–5 of 1180. References must be within 15 seconds and cannot be reused. Only matching tenths strictly between 0 and 100 °C pass the preview filter. These are targets. Check timestamps and quality before use. The weekly schedule is grouped into seven days only when all 56 slots are present. XMLV comparison is separate.

## Panel and Home Assistant · experimental option

The reader checks the revision and uses idle time for reads only. It requires writes disabled, an empty allowlist, /etc/optoberry/wo1c.enabled present and validation.until absent at startup. The separate /run/optoberry/wo1c.json file leaves the 51 channels intact. Targets are checked about every 45 seconds and expire after 120 seconds. Flow minus target uses readings within 15 seconds. Only complete schedules are exposed, refreshed daily and valid for 25 hours.

Run `python src/wo1c_discovery.py` to generate six local discovery documents without publishing. The existing MQTT state gains an optional wo1c field. Requested entity IDs are sensor.vitocal_mandata_richiesta, sensor.vitocal_ambiente_richiesto and sensor.vitocal_programma_ricircolo. The last reports the capture time. Attributes lun through dom contain raw bytes, provisional periods with mode codes and unresolved slot indices. A programme does not establish actual pump operation.

Both targets matched in 17 comparisons each during heating. A difference of one tenth of a degree while idle during a target change supports dropping mismatched pairs. Circulation slots were checked byte for byte. DHW production and defrost still require testing.

## DHW circulation and the commissioning report

Event 7543 spans 56 registers from 0x9318 through 0x934F. Each day contains eight three-byte slots. For the first two bytes, hour = byte >> 3 and minutes = (byte & 7) × 10. An end byte of C0 means 24:00. The third byte identifies the programme mode.

On the tested profile, 00 C0 03 followed by two 00 00 02 slots and five zero slots produced a single enabled all-day period in the Vitosoft report. Both zero-duration slots remain available for inspection. Other combinations require separate evidence. Read command 0490 separately. An enabled period cannot establish pump operation or water flow.

## OB-011 · MQTT

The generator emits six configurations, three WO1C entities and three read-only binary states. On optoberry/v1/state, plant.pompa_cr1 is the HC1 command 048D, plant.accumulo_sbrinamento is flag 04C6 and plant.possibile_sbrinamento requires both 04C6 and 0480 active. Invalid or expired inputs yield null. A command does not prove circulation. Possible defrost is an inference. Sources include protocol.PLAN and panel.js refreshMode.

Cross-checks continue during daily surveys. Incomplete pairs trigger a retry after at least 10 seconds. MQTT wo1c.flow_info and wo1c.room_info provide independent confirmed_at (Unix), age_s and reused attributes. Reuse preserves the original 120-second expiry and never adds a historical sample.
