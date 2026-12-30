# OptoBerry

Italiano · [English](README.en.md) · **main · 0.5.2** · [Display Vitotronic](#esplora-il-display-vitotronic) · [Avvisi](docs/alerts.md) · [Novità](CHANGELOG.md) · [Installazione](docs/quickstart.md)

**OptoBerry collega la tua pompa di calore Vitocal a Home Assistant** tramite un Raspberry Pi e un cavo Optolink. Dal pannello puoi vedere se l’impianto sta riscaldando la casa o preparando l’acqua calda, controllare gli orari e consultare i consumi stimati del compressore.

Il pannello funziona in rete locale anche senza Home Assistant o MQTT. Al primo avvio legge i dati senza modificare le impostazioni.

> [!NOTE]
> **Codice sviluppato con il supporto dell’AI**
> Il progetto include codice sviluppato con strumenti di intelligenza artificiale. Il recupero locale è stato provato su Debian con dati sintetici, senza apparati fisici.

Con il [gateway HTTPS privato](gateway/README.md) e il servizio di [backup e ripristino](docs/backup.md), apri **Configurazione** per modificare i nomi e salvare o ripristinare separatamente configurazione e storico. Chi conosce la password condivisa può confermare queste operazioni. Ogni backup richiede la propria chiave privata, da conservare separatamente.

### Da dove iniziare

| Obiettivo | Guida |
|---|---|
| Provare il pannello senza hardware | [Demo locale](#prova-la-demo) |
| Configurare il primo Raspberry Pi | [Installazione, pannello e MQTT](docs/quickstart.md) |
| Salvare i dati o ricostruire il sistema | [Backup e ripristino](docs/backup.md) |
| Aggiornare un impianto esistente | [Verifiche e rientro](docs/upgrade.md) |

Il codice comune è sul ramo [main](https://github.com/GioBert/OptoBerry/tree/main). Le guide qui descrivono quel ramo. Il tag storico v0.5.2-rc.1 precede i backup dal browser. Annota il commit installato e conserva profilo e archivi in privato.

I dettagli distinguono i comandi della centralina dal funzionamento fisico. La modalità è dedotta dai segnali disponibili. Un trattino indica un dato non disponibile.

**Impianto di riferimento** · Vitocal 200-S con regolazione Vitotronic WO1C 204D.

Per chi sviluppa altre integrazioni, il [dizionario dei registri](wo1c/KNOWLEDGE.md) raccoglie indirizzi, formule e tabelle per interpretare i dati e gli orari.

[Regolazione Vitotronic](docs/diagnostics.md#regolazione-vitotronic) · [Provenienza dei dati e fonti](NOTICE.md)

![Impianto in riscaldamento con dati simulati](images/plant.png)

## Prova la demo

**Esplora OptoBerry sul tuo computer con dati simulati.** Puoi provare il pannello anche senza pompa di calore, Raspberry Pi o Home Assistant.

### Avvia la demo

1. Installa [Python 3.11 o successivo](https://www.python.org/downloads/).
2. Su GitHub scegli **Code → Download ZIP** ed estrai l’archivio.
3. Apri il terminale nella cartella che contiene `README.md` e la cartella `src`. Scegli il tuo sistema e copia i comandi.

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
<summary><strong>Linux e Raspberry Pi</strong></summary>

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "aiohttp>=3.9,<4"
python src/diagnostics.py --demo
```

Su Debian e Raspberry Pi OS, se manca il modulo `venv`, installa il pacchetto `python3-venv` e ripeti i comandi.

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

**[Apri il pannello OptoBerry](http://127.0.0.1:8787/#plant)** sullo stesso computer. Lascia aperto il terminale mentre esplori la demo. Per fermarla, premi `Ctrl+C` nel terminale.

Dal pannello, seleziona il logo OptoBerry per aprire il progetto su GitHub in una nuova scheda.

### Cosa puoi esplorare

| Pagina | Cosa puoi fare |
|---|---|
| [Impianto](docs/diagnostics.md) | Seleziona un componente per vedere come funziona. [Vista su smartphone](images/mobile.png) |
| [Andamento](docs/diagnostics.md#consultazione) | Confronta due temperature nel tempo. |
| [Messaggi](docs/alerts.md) | Distingui gli avvisi attivi dagli eventi passati. |
| [Energia](docs/energy.md) | Confronta [consumo stimato del compressore e calore prodotto](images/energy.png) nelle ultime 6 o 24 ore. |
| [Configurazione](docs/configuration.md) | Consulta le [temperature impostate e le fasce orarie](images/schedule.png). |
| [Sistema](docs/diagnostics.md#consultazione) | Cerca un parametro per nome o indirizzo e apri i dettagli tecnici. |

## Programmi orari

In **Configurazione → Preferenze di visualizzazione** puoi cambiare la vista predefinita da **Settimana** a **Sintesi**. Sintesi raggruppa giorni consecutivi con le stesse fasce. Il browser conserva la scelta per questo indirizzo. I pulsanti sui calendari cambiano solo la vista del programma fino al ricaricamento. Tocca una barra o sposta il cursore per consultare un orario. Le fasce originali restano consultabili. Una lettura assente è distinta da un giorno senza fasce. Il calendario non conferma il funzionamento effettivo.

## Esplora il display Vitotronic

**Ritrova sul computer o sullo smartphone i menu della tua pompa di calore.**

Consulta temperature, programmi orari, curva di riscaldamento, diagnostica e avvisi in un’interfaccia ispirata alla regolazione Vitotronic.

![Display Vitotronic con temperatura esterna, temperatura impostata e mandata](images/vitotronic-it.png)

*Display Vitotronic WO1C con dati simulati.*

Dopo aver avviato la demo, apri [Configurazione → Display Vitotronic](http://127.0.0.1:8787/configuration#display) sullo stesso computer. Non serve collegare la pompa di calore.

> **Funzionalità sperimentale · Sola lettura**
>
> Puoi esplorare i menu senza modificare le impostazioni della pompa di calore. Alcune funzioni sono ancora in sviluppo.

[Vista su smartphone](images/vitotronic-mobile-it.png) · [Come attivare il display sull’impianto reale](docs/display.md#attivazione-sul-raspberry-pi)

## Collega il tuo impianto

**Controlla prima il modello della regolazione.** La configurazione di riferimento usa una Vitocal 200-S con Vitotronic WO1C 204D. Con un modello diverso, verifica la compatibilità prima di collegare il lettore.

1. **Prepara il Raspberry Pi.** Segui la [guida di installazione](docs/quickstart.md) per collegare il cavo Optolink e avviare le letture.
2. **Controlla i primi dati.** Apri il pannello e confronta le temperature con quelle sul display della pompa di calore.
3. **Aggiungi Home Assistant, se vuoi.** Tramite MQTT puoi usare 23 entità di base oppure 47 in totale con il [profilo WO1C](wo1c/README.md). [Scopri i tre nuovi segnali](docs/quickstart.md#segnali-dellimpianto).

<details>
<summary><strong>Requisiti tecnici e limiti</strong></summary>

- Il sistema di riferimento usa un Raspberry Pi 3 con DietPi ARM64 e un solo adattatore USB CH340. Il lettore acquisisce 51 canali.
- Il profilo esteso richiede la revisione `204d041a0000044e`. Verificala prima di attivarlo.
- Ogni server MQTT gestisce un solo impianto con questa versione. OptoBerry pubblica dati e non accetta comandi tramite MQTT.
- La scrittura locale è sperimentale, disabilitata per impostazione predefinita e provata solo in simulazione.
- Le prove automatiche comprendono installazione su Debian 12, MQTT isolato e recupero di archivi cifrati con dati simulati. Verifica sempre modello e revisione della tua regolazione.

</details>

## Guide e contributi

- [Gestione e ripristino](docs/operations.md) · Aggiorna OptoBerry o torna alla versione precedente.
- [Principi del progetto](docs/principi.md) · Scopri come interpretiamo e presentiamo i dati.
- [Come contribuire](.github/CONTRIBUTING.md) · Condividi verifiche ed esempi con dati simulati.
- [Sicurezza](.github/SECURITY.md) · Segnala un problema in modo riservato.

Tieni privati credenziali, esportazioni, inventari e foto del tuo impianto.

## Fonti e progetti di riferimento

Nel [dizionario dei registri](wo1c/KNOWLEDGE.md) trovi indirizzi, formule e tabelle orarie. Le [note sulle fonti](NOTICE.md) spiegano da dove provengono i dati. Prima di riutilizzare una conversione, confrontala con il display della tua regolazione.

**Documentazione Viessmann** · Cerca su [ViBooks](https://www.viessmann.it/it/servizi-per-te/istruzioni-d-uso.html) il manuale della tua regolazione. Per distinguere le varianti abbiamo consultato il [prospetto Viessmann 200-S e 222-S](https://www.viessmann.it/content/dam/public-brands/it/prodotti/pompe-di-calore/vitocal-222-s/Vitocal%20200_222-S-R410-web.pdf/_jcr_content/renditions/original./Vitocal%20200_222-S-R410-web.pdf) e la [scheda tecnica Vitocal 200-S, 5833079 IT](https://www.viessmann.ch/content/dam/public-brands/ch/assets_ch_it/fogli-dati-tecnici/pompe-di-calore/aria-acqua/Vitocal_200-S_IT.pdf/_jcr_content/renditions/original.media_file.download_attachment.file/Vitocal_200-S_IT.pdf).

**Progetti della comunità**

- Collegamento ottico e interpretazione dei dati · [Optolink Splitter](https://github.com/philippoo66/optolink-splitter/wiki), [OpenV](https://github.com/openv/openv/issues/480) e [vitocal200-s](https://github.com/ebonyandivory84/vitocal200-s).
- Profili delle regolazioni · [vcontrold](https://github.com/openv/vcontrold).
- Studio dei comandi MQTT · [Optolink Splitter](https://github.com/philippoo66/optolink-splitter).

OptoBerry è un progetto indipendente. I marchi appartengono ai rispettivi titolari. [Licenza MIT](LICENSE)

© 2026 GioBert · [GitHub](https://github.com/GioBert) · Built with AI

### Copertura dei programmi WO1C

In **Configurazione → Impianto → Programmi impianto** scegli il circuito 2 o 3, l’accumulo caldo o freddo, la ventilazione e l’integrazione elettrica. Riscaldamento e Acqua calda conservano le proprie viste. Il lettore in sola lettura richiede il rilievo giornaliero abilitato e il profilo esteso WO1C (oppure il catalogo locale verificato) sulla revisione 204d041a0000044e. Il ricircolo ha un ciclo separato. Le acquisizioni precedenti possono non contenere tutti i servizi. Per il rumore ridotto sono disponibili solo eventuali riscontri datati del display.

I consensi si riferiscono alla lettura selezionata. Un programma memorizzato può appartenere a un circuito escluso. Le deroghe temporanee e il funzionamento fisico richiedono riscontri separati. Riferimenti tecnici Viessmann 6150133, pp. 204, 229, 234, 246, 256, 260, 289 e 5817955 IT, pp. 26, 30–45.
