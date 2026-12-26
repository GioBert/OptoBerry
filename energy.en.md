# Energy · Domestic hot water and space heating

**0.5.1** · Read the totals and coverage together. Move the chart cursor to inspect the tank temperature and charging periods. Gaps indicate missing samples. Expand the details for estimates and calculations.

[Italiano](energy.md) · [Diagnostics](diagnostics.en.md)

Open **Energy** from Diagnostics and choose 6 or 24 hours. Check coverage before comparing totals. **Refresh** requests a summary cached for five minutes per period. An idle page generates no polling traffic.

## Compressor balance

Use the balance table for allocation. The chart and recharge list track commands and valve position, including possible defrost and transitions. Never add the two views.

Method 1 integrates electrical input 16A4 in watts by trapezoids at valve samples (0494), with valid endpoints 1–15 seconds apart. Power and command 0480 expire after 8 seconds, temperatures and 04C6 after 15. Gaps and detected clock reversals break continuity. Each valid interval belongs to one row.

- An inactive command retains residual consumption. An active command with 04C6 set suggests possible defrost. This flag cannot prove cycle reversal.
- DHW (0494 set) and heating (clear) require an active command, 04C6 clear, supply above return, positive input and indicated output 16A0 above zero and at most 15 kW. This conservative profile threshold is not a physical rating. The calculation ignores 16A1.
- Changes between endpoints and inconclusive evidence leave consumption unassigned. Coverage measures time with valid electrical data regardless of classification.

The ratio compares indicated heat and compressor electricity on matching intervals after at least 300 seconds and 0.05 electrical kWh per service. It excludes possible heat extraction during defrost and cannot account for all auxiliaries. Net COP requires independent measurements.

### Optional MQTT

Install the updated panel and publisher, check local time zone and run the following as root from this directory. The daily worker uses read-only SQLite and a rebuildable RAM checkpoint. Optional objects `balance` and `balance_previous` on `optoberry/v1/state` contain today and yesterday, refreshed about once a minute. The original 23 fields work independently.

```sh
install -m 644 optoberry-balance.service optoberry-balance.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now optoberry-balance.timer
python3 -B -m unittest test_energy test_balance
```

## Chart

The solid line shows the maximum tank sensor reading per bin. The dashed line shows normal target 6000, which can differ from a special schedule target. Shading indicates charging activity. Click a point or use the slider to inspect minimum, maximum and target. The chart uses 288 bins of 75 seconds or five minutes in browser local time.

Cooling is the first reading minus the last in successive windows of at least 30 minutes without observed charging. Gaps reset the window. Negative values indicate warming. Draws, circulation and stratification can affect the result. A single probe cannot establish heat losses or water hygiene.

## Charging

Expand a row for observed boundaries, minimum temperature, peak power and metered duration. Filter the latest 60 segments by completeness. Totals include partial segments across the entire period.

- Charging requires both valve 0494 in DHW position and compressor command 0480 on. Other compressor runtime is attributed to the space circuit. The valve can switch before startup.
- Valve samples anchor the calculation. Maximum sample ages are 8 seconds for power and compressor, 15 for water and heaters, 45 for outdoor temperature and 90 for the target. Complete segments require at least two active samples and observed state changes on both sides. Completion does not imply target attainment.
- Coverage sums valid state intervals up to 15 seconds. Out-of-order records break continuity. Trapezoidal integration of 16A4 requires valid power at both ends in the same operating mode. Runtime can exceed power coverage.
- Supply and outdoor averages are time-weighted during space heating. Stages 0488 and 0489 are counted together with no double counting. Compressor kWh exclude auxiliaries. Total consumption and COP require additional measurements.

## Installation and tests

Use [install-panel.sh](install-panel.sh) to install the page, service and history reader together. The page uses only `GET /energy.json?hours=24` or `hours=6` through the protected diagnostics endpoints. The history worker opens SQLite read-only. No extra serial requests or new dependencies. Run `python3 diagnostics.py --demo` and open `/energy` for synthetic data. Run `python3 -m unittest test_energy` from the repository directory.
