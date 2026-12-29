# OptoBerry · main · 30 dicembre 2026 / 30 December 2026

## Italiano · Modifiche successive alla 0.5.2-rc.1

- [Backup e ripristino](docs/backup.md) dal browser con gateway HTTPS privato. Nomi modificabili con identità stabile, copie cifrate separate per configurazione e storico, anteprima e conferma con password. Le sequenze recuperate sono protette dalla rotazione.
- Stati dei componenti più chiari, con distinzione fra comandi e funzionamento osservato. Preferenze display facoltative e diagnostica temporanea richiedono un profilo compatibile.
- Il pannello riusa le risposte già pronte e sospende i flussi secondari nelle schede nascoste. Nei grafici vengono esclusi gli intervalli ambigui dopo un arretramento dell’orologio.
- Verifiche dello spazio durante la preparazione delle copie, controllo del profilo tra anteprima e conferma e meno scansioni dello storico. [Procedura di aggiornamento](docs/upgrade.md).

## English · Changes since 0.5.2-rc.1

- Browser [backup and recovery](docs/backup.en.md) through the private HTTPS gateway. Rename without changing identity, encrypt configuration and history separately, preview and confirm with a password. Restored sequences survive rotation.
- Clearer component states distinguish control signals from observed operation. Optional display preferences and time-limited diagnostics require a compatible profile.
- The panel reuses ready responses and pauses secondary streams in hidden tabs. Graphs omit ambiguous intervals after clock rollback.
- Space checks during archive preparation, a profile check between preview and confirmation and fewer history scans. [Upgrade procedure](docs/upgrade.en.md).

# OptoBerry · 0.5.2-rc.1

## Italiano

### Display Vitotronic e nuove funzionalità Home Assistant

[Esplora la demo](README.md#prova-la-demo) dal computer o dallo smartphone. Il [display Vitotronic](docs/display.md) è sperimentale, facoltativo e in sola lettura. Puoi consultare temperature, curva di riscaldamento, orari, diagnostica e avvisi. La guida indica l’origine dei dati. Il protocollo d’esercizio usa osservazioni datate, quando disponibili.

![Display Vitotronic con dati simulati](images/vitotronic-it.png)

### Home Assistant

Il profilo base mantiene 23 entità. Il completo passa da 44 a **47**, conservando gli identificativi esistenti. Tre nuovi sensori binari aiutano a interpretare l’impianto.

| Segnale | Come leggerlo |
|---|---|
| Comando pompa CR1 | La regolazione richiede la pompa del circuito di riscaldamento. La portata non è misurata. |
| Accumulo sbrinamento | La regolazione segnala l’uso dell’accumulo per lo sbrinamento. |
| Possibile sbrinamento | Il segnale dell’accumulo e il compressore sono attivi insieme. Verifica lo sbrinamento sulla centralina. |

Il lettore continua i controlli incrociati durante la scansione giornaliera. [MQTT Discovery](docs/quickstart.md#segnali-dellimpianto) aggiunge agli obiettivi di mandata e ambiente l’ora di conferma, l’età e l’indicazione di riuso. Un valore riutilizzato scade dopo 120 secondi dalla conferma originale.

### Prima di aggiornare

Candidata per Vitocal 200-S con Vitotronic WO1C 204D. Pacchetto provato in isolamento con servizi simulati. I test sull’impianto reale riguardano versioni precedenti. Salva configurazione, dati e Discovery prima di seguire la [guida dalla rc.4](docs/upgrade.md).

[README](README.md) · [Dizionario dei registri](wo1c/KNOWLEDGE.md) · [Fonti](NOTICE.md)

## English

### Vitotronic display and new Home Assistant features

[Try the demo](README.en.md#try-the-demo) on a computer or phone. The [Vitotronic display](docs/display.en.md) is experimental, optional and read only. Browse temperatures, the heating curve, schedules, diagnostics and alerts. Contextual help identifies data sources. The operating log uses dated observations when available.

![Vitotronic display with simulated data](images/vitotronic-en.png)

### Home Assistant

The base profile keeps 23 entities. The full profile grows from 44 to **47** with existing identifiers preserved. Three new binary sensors help interpret system activity.

| Signal | Meaning |
|---|---|
| HC1 pump command | The controller requests the heating circuit pump. Flow is not measured. |
| Defrost buffer | The controller signals buffer use for defrosting. |
| Possible defrost | Both the buffer signal and compressor are active. Verify defrosting on the controller. |

The reader continues cross-checks during the daily survey. [MQTT Discovery](docs/quickstart.en.md#plant-signals) adds confirmation time, age and reuse status to flow and room targets. A reused value expires 120 seconds after the original confirmation.

### Before upgrading

Release candidate for Vitocal 200-S with Vitotronic WO1C 204D. Package tested in isolation with simulated services. On-site tests covered previous versions. Back up settings, data and Discovery messages before following the [upgrade guide from rc.4](docs/upgrade.en.md).

[README](README.en.md) · [Register dictionary](wo1c/KNOWLEDGE.md) · [Sources](NOTICE.md)

---

# OptoBerry · 0.5.1-rc.4

## Italiano

- Dalla rc.3 i moduli sono in `src/`, gli installatori in `scripts/` e le guide in `docs/`. I percorsi installati restano invariati. Il logo del pannello apre il progetto su GitHub in una nuova scheda.

Quarta candidata alla pubblicazione. Pannello, lettore e installazione usano 0.5.1. La sigla rc.4 identifica il pacchetto in revisione.

- [Regolazione Vitotronic](docs/diagnostics.md#regolazione-vitotronic), confronto dei registri e disponibilità delle misure in Impianto.
- [Avvisi](docs/alerts.md), cronologia e quattro entità aggiuntive.
- Impianto, Energia e Configurazione con demo locale e dettagli espandibili.
- Per il ricircolo la sequenza verificata mostra una sola fascia 00:00–24:00. Gli otto blocchi restano consultabili. Solo in questo caso gli indici 2 e 3 escono da `unresolved`.
- Dipendenze dei test installate su Debian. Generatore offline per 23 o 44 entità. Dizionario, esiti di lettura e nove programmi con livello di evidenza.
- Limiti e prove in [README](README.md). La versione precedente del pannello era 0.5.0 con lettore 0.4.2. Non eseguire l’installazione iniziale sopra un sistema attivo.

## English

- Since rc.3, modules live in `src/`, installers in `scripts/` and guides in `docs/`. Installed paths are unchanged. The panel logo opens the project on GitHub in a new tab.

Fourth publication candidate. Panel, reader and installation use 0.5.1. The rc.4 suffix identifies the review package.

- [Vitotronic settings](docs/diagnostics.en.md#vitotronic-settings), register comparison and reading availability in Plant.
- [Alerts](docs/alerts.en.md), timeline and four additional entities.
- Plant, Energy and Configuration with a local demo and expandable details.
- One confirmed circulation pattern displays a single 00:00–24:00 period. All eight slots remain available. Only this pattern removes indices 2 and 3 from `unresolved`.
- Debian test dependencies, offline generator for 23 or 44 entities and a register dictionary, read outcomes and nine programmes with evidence levels.
- See [README](README.en.md) for limitations and checks. The previous panel was 0.5.0 with reader 0.4.2. Do not run first installation over a live system.
