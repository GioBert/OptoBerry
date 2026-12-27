# OptoBerry · 0.5.2-rc.1

## Italiano

- [Display Vitotronic](docs/diagnostics.md#display-vitotronic) in sola lettura, facoltativo sul pannello reale. Diagnostica, avvisi, programmi, guida e protocollo datato. Demo sintetica separata.
- [Home Assistant](docs/quickstart.md#segnali-dellimpianto) mantiene 23 entità di base e passa da 44 a 47 nel profilo completo. I nuovi segnali sono indicativi.
- Il lettore continua i controlli durante la scansione giornaliera. MQTT distingue gli obiettivi appena confermati da quelli riutilizzati entro 120 secondi.
- La candidata è stata provata in isolamento. Mantieni separati dati locali e configurazioni reali.

## English

- [Read-only Vitotronic display](docs/diagnostics.en.md#vitotronic-display), optional on a real panel. Diagnostics, alerts, schedules, help and dated observations. Separate synthetic demo.
- [Home Assistant](docs/quickstart.en.md#plant-signals) keeps 23 base entities and expands from 44 to 47 in the full profile. The new signals are indicative.
- The reader continues cross-checks during daily surveys. MQTT distinguishes new targets from values reused within 120 seconds.
- Tested in isolation. Keep local observations and real settings private.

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
