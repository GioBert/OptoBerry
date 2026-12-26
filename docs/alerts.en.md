# Messages and alerts

[Italiano](alerts.md) · [Setup](quickstart.en.md)

A banner appears across pages. The badge counts active signals. Open **Messages** for recent episodes. **Mark as read** records a local browser acknowledgement for that episode. Active warnings remain visible. Only the controller can acknowledge its own messages.

Levels are info (no current signal), attention (check the display), warning (identified warning) and lockout (reserved for verified blocking conditions, none mapped yet). Missing or stale data means unknown. Always check the display. Brief signals may fall between samples.

On WO1C 204D a display warning for interrupted defrost correlated with bit 2 of byte 21 in 0700, both zero-based. Only 0700-AA has this mapping. Other suffixes denote hexadecimal bit positions within their own blocks. Never transfer meanings between 0700, 0704 and 0708. Stored code 0710 alone never activates a warning.

The timeline uses SQLite samples every 30 seconds, refreshes every 30 seconds and shows up to 80 episodes from the last 24 hours in browser time. Gaps over 70 seconds break continuity. ≥ indicates a lower bound. After AA, a measured stop followed by two running samples within 15 seconds with recent positive power after clearance indicates a restart. The next defrost requires separate verification. The live view may update before history.

## Home Assistant

The all profile adds four Discovery entities from alert on the existing state topic. Check the actual IDs after Discovery.

- `binary_sensor.vitocal_alert_active` indicates any active signal.
- `sensor.vitocal_alert_level` shows the highest priority.
- `sensor.vitocal_alert_it` provides the Italian description.
- `sensor.vitocal_alert_codes` lists up to 20 positions or none.

Availability requires the publisher, all three current blocks and telemetry within 45 seconds. Import the [optional persistent notification](../examples/alert-notification.yaml) as a single automation after checking IDs. It retains the latest notification with its time. Consult live sensors for current state. To roll back, disable the automation and clear only the four alert Discovery configurations with empty retained payloads.

To extend [alerts.py](../src/alerts.py), match display text, controller variant, source block and both transitions. Test a synthetic sample and the same bit in a different block.
