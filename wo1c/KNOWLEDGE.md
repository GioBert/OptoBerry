# Dizionario WO1C 204D · [English](#english)

| Risorsa | Come usarla |
|---|---|
| [Registri e formule](registers.csv) | 51 letture ordinarie e 15 indirizzi dell’estensione. Le 56 posizioni del ricircolo sono nella tabella oraria. |
| [Osservazioni](observations.csv) | 1.821 indirizzi osservati nei tracciati. Solo operazione, byte richiesti ed esito. Le 104 risposte di errore non provano che il registro sia assente. |
| [Programmi](events.csv) e [posizioni](addresses.csv) | 7 giorni × 8 fasce × 3 byte per programma. [Metodo e ambiguità](README.md). |
| [Impostazioni](../src/catalog.json) | 12 voci spiegate in italiano e inglese con fonti puntuali. |
| [Avvisi](../docs/alerts.md) e [bilancio](../docs/energy.md) | Distinguere storico e avviso attivo, potenza ed energia, misure e stime. |

Importare i CSV come testo con separatore punto e virgola. Le alternative sono separate da una barra verticale. Gli indirizzi sono esadecimali. Gli ID evento sono decimali. Il tipo i16 indica un intero con segno a 16 bit, uint un intero senza segno. Ordine little-endian. Gli intervalli di byte partono da zero ed escludono l’estremo destro. Giorni e fasce partono da 1. Le durate sono intervalli nominali in secondi.

Un esito ok dimostra una risposta nella sessione osservata. Non certifica l’interpretazione, l’unità o la sicurezza di altre interrogazioni. I byte richiesti dal software di servizio possono differire dal piano OptoBerry. Non riprodurre le richieste in blocco. Per 1280 verificare i campi con 1180 e 1800 entro 15 secondi. Senza fattore 163F valido l’energia è indisponibile. Per i campi a tre byte conservare lo stato. Consultare [lettore](../src/protocol.py), [obiettivi](../src/wo1c_live.py) e [estensione](../src/wo1c_plus.py) per controlli e scadenze.

## Fonti da cercare

Cercare il codice e la revisione adatta alla macchina nel [portale Viessmann](https://www.viessmann.it/it/servizi-per-te/istruzioni-d-uso.html). Le edizioni differiscono. I riferimenti riguardano il comportamento atteso e i menu. La codifica dei registri richiede riscontri separati.

| Documento Viessmann | Uso / Purpose |
|---|---|
| Vitotronic 200 WO1C · Istruzioni d’uso · 5817955 IT, 11/2023 | pp. 26–34, 39–43, 87–94 · Orari, curva, ACS, menu / Schedules, curve, DHW, menus |
| WO1C · Bedienungsanleitung · 5855225 DE, 06/2020 | pp. 24–32 · Programmi e curva / Programmes and curve |
| Vitocal 200-S 201.D · Montage- und Serviceanleitung · 6137072 DE, 07/2021 | pp. 100–111 · Valori di fabbrica / Factory values |
| WO1C · Serviceanleitung · 5841005 DE, 09/2020 | pp. 93, 162, 167, 174, 197 · Contesto dei messaggi / Message context |
| Vitocal 200-S · Dati tecnici · 5833079 IT, 04/2022 | pp. 1–3 · Varianti / Variants |

[Progetti e documentazione](../README.md#fonti-e-progetti-di-riferimento) · [Profilo e provenienza](README.md#programmi-e-provenienza) · [Licenze](../NOTICE.md)

## English

[Registers](registers.csv) cover 51 standard reads and 15 extension addresses. The 56 circulation slots are listed separately in [schedules](addresses.csv). [Read observations](observations.csv) give operation, requested length and outcome at 1,821 addresses. The 104 errors do not establish absence. A reply proves neither the meaning nor safe use on other controllers. Service software lengths can differ from OptoBerry. Never replay the table as a polling plan.

Import fields as text with semicolon delimiters and pipe-separated alternatives. Addresses are hexadecimal, [event IDs](events.csv) decimal. Values are little-endian. i16 is signed, uint unsigned. Byte ranges are zero-based and end-exclusive. Days and slots start at one. Intervals are nominal seconds. Match 1280 against 1180 and 1800 within 15 seconds. Energy requires a valid 163F factor. Preserve status on three-byte fields. See [protocol](../src/protocol.py), [targets](../src/wo1c_live.py), [extension](../src/wo1c_plus.py), [settings](../src/catalog.json), [alerts](../docs/alerts.en.md) and [energy](../docs/energy.en.md).

Search the [Viessmann portal](https://www.viessmann.it/it/servizi-per-te/istruzioni-d-uso.html) using the document numbers above. Match your own revision. Manuals describe device behaviour. Register encoding needs independent checks. [Projects](../README.en.md) · [Evidence and limitations](README.en.md) · [Licences](../NOTICE.md)
