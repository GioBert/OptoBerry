# OptoBerry principles and decision log

OptoBerry connects domestic heating and home automation. Residents should understand what is happening. Technicians should be able to trace every reading to its source. These principles apply to the panel, data, MQTT, Home Assistant, examples and documentation. [Italian decision log](principi.md).

## Record the decision before changing the implementation

Before changing data semantics, navigation, calculations or integration behavior, review the current decision and add an entry. A fix restoring agreed behavior needs a regression test. Record the ID, date, status, audience and problem, choice and rationale, alternatives, consequences and limits, sources, superseded decisions, examples and expected tests. Specify impacts on users, automation, history and translations. Distinguish proposals from accepted requirements and identify open questions.

Then prepare synthetic examples and tests, implement a preview, check the acceptance criteria and update both language versions. Record actual results, version and rollback separately. Preserve superseded decisions and link to replacements. A preview is separate from deployment approval.

## OB-001 · 26 December 2026 · Accepted principle

Selecting between two plant views required prior knowledge. Use one default view with plain labels and relevant values, short component explanations on selection and expandable technical details. This replaces the dual entry design for future versions. The 0.4.2 documentation remains valid for that release.

Plant explains where heat goes. Trends show changes over time. Messages identify what needs checking. Energy explains electricity use. Configuration shows targets and differences. System shows data freshness. Keep diagrams, codes, scales, quality, timestamps and sources accessible on demand.

Distinguish measurements from targets, kW from kWh, estimates from measurements and commands from physical confirmation. Keep important uncertainty visible. Missing or stale readings cannot imply zero. A relay cannot establish flow. Preserve MQTT and Home Assistant IDs and document migrations in advance. Keep the interface read-only and simulations clearly separate.

Verify desktop, mobile, both languages, keyboard use and lost communication. Users should identify heating demand and distinguish targets from readings without opening technical details. Registers must remain reachable through components. Color alone must never convey essential information.

Source · User feedback on the 0.5.0 preview and request for project-wide guidance.

## OB-002 · 26 December 2026 · Accepted in 0.5.0

Apply OB-001 to Energy and Configuration. Leading with a register table assumes specialist knowledge. Lead with totals, period and coverage, then offer the calculation method. Separate target temperatures, weekly schedules and comparisons against a named reference. Use simulated examples in the preview. Protocol, IDs and history remain unchanged.

Acceptance checks cover a coherent 6/24-hour comparison, visible gaps, tank temperature and charge selection, reference changes, filtering and read-only exports. Check all six sections, both languages, 320 px layouts and automatic footer year changes.

Sources · User request, energy simulator and generic configuration catalog. Review before deployment remains open.

## OB-003 · 26 December 2026 · Released in 0.5.0

Apply OB-002 to real data. Keep current status, archived snapshots and estimates separate. Only heating and hot water schedules belong to configuration snapshots. Display the latest valid circulation week with its own timestamp, since attaching it to older snapshots would misrepresent them. Retain uncertain codes in details. Do not infer current faults from historical messages. Preserve routes, exports, history, acquisition services and HA identifiers.

Check events, settings.json and both energy windows, missing and stale readings, languages, keyboard, phone and desktop layouts, service continuity and rollback readiness. Source · user request after preview review and inspection of panel data sources.

## OB-004 · 26 December 2026

Heating difference. A tank charge can make comparison with the floor target misleading. Show the difference only during likely heating with readings within 15 seconds. Keep the underlying value in details and MQTT. Check that the summary hides the difference during charging, standby, defrost and data loss.

## OB-005 · 0.5.1 · Release candidate

A schedule permits circulation. Command 0490 remains separate. For WO1C 204D, comparing event 7543 with commissioning reports confirmed one period for 00C003, two 000002 and five 000000 slots in this exact order. Match the entire day only. Retain all bytes and flag other ambiguous patterns instead of treating 000002 as universally empty. Test exact and altered sequences, incomplete data, normal times and consistency across both views and MQTT. Only the matching pattern removes indices 2 and 3 from unresolved. IDs, history and write behaviour stay unchanged.

The first package supports one system per broker, offline Discovery generation and read-only initial installation. Check clean installation, simulated sensors and exclusion of private material. Owner review precedes publication.

## OB-006 · Alerts · 26 December 2026 · Approved for development

Residents need to see alerts across pages. Use a short banner, expandable details, 24-hour timeline and additive MQTT entities with common semantics. Distinguish information, attention, warning and documented lockout. AA evidence on 204D comes from the WO1C display, system block and stored code. Never infer a live fault from history or a repair from zero bits. Acknowledgement and recovery need separate evidence. Preserve IDs. Test AA, simultaneous and unknown messages, gaps, stale data, translations and desktop/mobile accessibility.

## OB-007 · Vitotronic controls · 26 December 2026 · Preview

For residents familiar with the WO1C display, add a bilingual view alongside the original register comparison using the same snapshot (5817955 IT, 11/2023, pp. 26–34, 39–43, 87–94). Separate daily readings, independent circulation and optional dated display evidence. Slope alone cannot reproduce a controller curve. Plot observed points only. No commands, MQTT or history changes. Test language and snapshot changes, missing data, overlapping slots, technical view and phone layout. Day order and unseen phase meanings remain provisional.

## OB-008 · 26 December 2026 · Reading status

Keep data quality in the Live slot so a missing reading cannot move controls under the pointer. On activation show the count, timestamp and missing or stale channels. Distinguish unavailable alert data from active alarms, which retain the OB-006 banner. Avoid both a variable row and an automatic overlay. Check stable coordinates on loss, expiry and recovery, keyboard, phone, IT/EN and AA. No changes to thresholds, MQTT, history or the reader.

## OB-009 · Vitotronic display · Phase 3 preview

Users can explore familiar WO1C paths in the Configuration demo. A dialog with touch rows and local keys preserves the return position and distinguishes targets, states and schedules. Pixel matching and remote operation are out of scope. Identify synthetic data, provide sources on demand and mark unfinished items under OB-001. No reader, history, identifier or MQTT changes. Test keys, touch, periods, production isolation, return paths and IT/EN on desktop and phone. Live integration requires phase 4. Functional reference WO1C user guide 5817955, standard and extended menus.

## OB-010 · Sharing technical knowledge

Publish all redistributable technical knowledge, including dictionaries, addresses, registers, conversions, tables, reproducible findings and limitations. Distinguish observations from hypotheses and explain ambiguity. Record the reason for technical exclusions and offer local reconstruction tools when possible.

Credit reference projects. For manuals give the manufacturer, title, document number, edition and pages where available. Prefer manufacturer links. Check provenance and rights before distributing third-party text, data or code. Citation alone does not grant permission.

Keep personal and household data, raw records, exports, credentials, images of the owner’s installation and devices, and copies or scans of manufacturer documentation out of Git and public packages. Use original illustrations and screenshots with synthetic data only. Review every file, metadata and the final archive with the owner before publication.

## OB-012 · rc.4 · Project link

Panel users can reach guides and updates through both the OptoBerry symbol and name. Existing footer links remain available. The logo opens the repository in a separate tab without sending a referrer. No remote resource is required on load. Check the target, keyboard access, IT/EN labels and mobile layout on all pages. Readings, history and automations are unaffected.

## OB-011 · 26 December 2026 · MQTT continuity

Share idle reader time between the daily survey and WO1C reads. Retry inconsistent pairs early. Keep the last confirmed MQTT target per field for up to 120 seconds with original timestamp, age and reuse flag. Never extend expiry to conceal gaps. No history rewrite or new controller addresses or commands. Expose read-only binary states from the P300 plan and panel logic. 048D is the HC1 command, not verified flow. 04C6 is a buffer signal. Together with active 0480 it suggests possible defrost only. Italian HA names, unchanged UI. Test expiry, partial results, concurrent survey, Discovery, recovery and live continuity.

## OB-013 · 27 December 2026 · One codebase · Approved

Production and GitHub must derive from the same versioned codebase. Maintaining two copies by hand risks losing fixes and makes results hard to reproduce. The deployed version may lead or lag the public release if its commit and any pending changes are recorded. Bring urgent fixes back to the shared codebase with a test.

Use configuration and profiles for installation differences, such as enabling an MQTT profile. Share features, synthetic examples, tests and guides in Italian and English. Keep actual settings, secrets, personal data, captures, photos, manufacturer documents and confidential research separate. OB-010 governs knowledge sharing.

During reconciliation, finish and document ongoing work before integrating one feature at a time. Preserve concurrent changes and check installation, readings, history, the panel and affected automations. Record version, results and rollback steps. This development decision makes no runtime changes. Sources include the rc.4 review and the maintainer’s decision. The next version is still open.

## OB-009 · Vitotronic display · Phase 4

Opt into a read-only view in Configuration. Use the existing stream for measurements, settings and confirmed targets and the latest daily survey for curve settings and schedules. Avoid serial load, mixing demo and actual data or showing unconfirmed states. Test per-field expiry, stream loss and recovery, demo isolation, navigation without commands and disabling without reader changes.

### OB-009 · Phase 5 · Schedules and status

Two read-only schedule paths, a day selector and direct access from Information. Distinguish overlapping periods, controller time and dated observations. Never extrapolate Monday to other days. Keep permissions, outputs and demands separate without inferring modes from uncertain codes. Test seven days, partial data, expiry, overlaps and navigation without additional requests.

### OB-009 · Phase 6 · Diagnostics and alerts

Inspect generators, loads and refrigerant data from existing measurements. Expose OB-006 alerts in the display and distinguish the first stored byte of 0710 from current signal bits. Avoid unverified mappings, extra queries, acknowledgement and reset. Test active and cleared AA, stale data, other codes, compressor on and off, sources and back navigation.

### OB-009 · Phase 7 · Operating log, settings and help

Allow an optional dated observation of the controller log and preferences. Never reconstruct weeks from counters or infer a year or operating mode. Only date and time in settings come from the stream. Provide contextual help without editors, resets or device operations. Test navigation, missing data, isolation from local data, stale clock, languages and the absence of commands.

## OB-014 · WO1C

Optional WO1C sampling to compare compressor phase and defrost output. One reader, verified revision, writes disabled and ordinary reads first. Matching signals do not prove cycle success. Test expiry, bounds and gaps with synthetic data. No additional entities or automations.

## OB-015 · 28 December 2026 · Current scope and data quality

**Approved for the current phase.** OptoBerry communicates with Viessmann systems. Prioritize reliable, efficient and verifiable reads and writes. Residents and integrators need trustworthy values and command outcomes. Register, entity and feature counts are not success criteria.

- **Reading.** Document the source, verified model and revision, units, scale, timestamp and validity. Distinguish measurements, setpoints, commands, confirmed states and estimates. Flag missing, expired or unvalidated data. A pump request does not establish flow. Keep decoding hypotheses in technical trials.
- **Writing.** Keep read-only defaults. For explicitly enabled commands, check compatibility, limits, initial value and readback. Distinguish requested, confirmed and uncertain outcomes. Keep writes blocked after an uncertain result and never retry automatically. This decision enables no writes.
- **Energy.** Include a Viessmann system balance when the source, interval, coverage, method and limitations are clear. Separate electricity from heat. Estimated compressor energy does not cover the entire system. Keep gaps and unassigned amounts visible. Omit unsupported results.
- **Boundary.** OptoBerry exposes data and permitted commands. External systems handle household consumption analysis, solar generation, batteries, tariffs, habits, forecasts, schedule suggestions and automatic strategies. Embedding these would tie the bridge to household choices and local assumptions. Independent comparisons may validate readings without becoming product features.

**Expected checks.** Compare readings with independent references. Test units and scales, missing or expired data, disconnections, rejected commands and missing confirmations with simulated responses. Measure latency, serial traffic, errors and coverage before and after changes. Check that the panel, history and MQTT preserve these distinctions.

Source · project owner guidance on 28 December 2026. Complements OB-001, OB-008 and OB-011. No automatic changes to the interface, translations, history or automations. Document any future scope expansion as a new decision.

## OB-016 · 2026-12-28 · HTTPS

Household HTTPS panel access. Replace Basic prompts with revocable server sessions for autofill and effective sign-out. Recovery uses a short-lived single-use administrator console code without email or personal questions. Reset affects everyone and revokes all sessions. Test expiry, replay, open streams and back navigation. Read-only, demo unchanged.

## OB-017 · 29 December 2026 · Local recovery candidate

After disk loss, reinstall from GitHub. At the owner's request the admin console separates age-encrypted settings and history bound to a private UUID independent of editable names. The panel guides without acquiring privileges. Avoid disk images and web uploads to exclude secrets, commands and implicit restores. No HA transfer, replication, location or automatic startup during recovery. Test clean installation, rename, separation, migration, tampering, foreign identities, explicit non-overwriting restore and IT/EN guidance. Existing retention remains. No release.

## OB-018 · 29 December 2026 · Personalization and archive access

Owner-requested addition to OB-017. Ordinary expiry would remove restored records. Persist a sequence boundary and keep restored surveys separately for private console access. New data retains its rolling window. Allow for restored storage until decommissioning. Recover only declarative panel options, read-only permissions and inactive MQTT settings to avoid reconnecting integrations. Exclude service commands and secrets. Test customized recovery, reopen, pruning past seven days and isolation from external services.

## Maintaining shared code

GitHub is the source of shared code. Identify each installation by its deployed commit. Record documentation-only updates separately. Bring urgent fixes back into the repository promptly after testing and privacy review. Use synthetic examples and keep profiles and data outside Git.

Describe component states in natural language and distinguish a control signal from physical confirmation. An expired or uncertain reading does not mean off. Measure read and write costs before optimizing. Verify continuity, recovery and retention with repeatable tests.
