# Configurazione · WO1C 204D

Per i nomi di casa e impianto e le copie cifrate apri **Configurazione → Backup**. La [guida al recupero](backup.md) distingue gli archivi di configurazione e storico dai file JSON e CSV di consultazione descritti qui.

**0.5.2** · Gli obiettivi e gli orari di riscaldamento e acqua calda si riferiscono all’acquisizione scelta. Il ricircolo mostra l’ultima settimana valida con data propria. Un asterisco segnala fasce incerte. Apri **Tutte le impostazioni e i dettagli tecnici** per valori originali, JSON, CSV e stampa.

[English](configuration.en.md) · [Diagnostica](diagnostics.md)

Apri **Configurazione** nel pannello. A destra scegli l’acquisizione da esportare. A sinistra seleziona un’altra data o **Fabbrica · M1**. Le frecce scambiano le date. Apri una riga per vedere fonte, ora, byte e livello di attendibilità. La ricerca per nome o codice attraversa tutte le sezioni. I contatori in alto riguardano il catalogo intero.

## Che cosa contiene il backup

Il [catalogo di base](../src/catalog.json) raccoglie dodici voci bilingui. Comprende gli obiettivi ambiente e ACS, la curva climatica, il limite di mandata, le isteresi ACS, due consensi e il programma del primo circuito. I consensi sono codici, non misure di consumo. La lettura di un indirizzo non dimostra che un accessorio sia installato. Il confronto con i valori iniziali riguarda undici voci. Verifica sempre i dati indicativi del manuale sul display prima di trarre conclusioni.

* **JSON** salva tutti i campioni della data a destra, catalogo, unità, versione, ora Unix e byte esadecimali. L’impronta SHA-256 copre il testo UTF-8 generato da `JSON.stringify(data)` prima dell’inserimento nella busta. Serve a rilevare alterazioni accidentali, non autentica il mittente.
* **CSV** include tutte le righe del confronto, separate da punto e virgola. Importa i codici come testo. Filtri e ricerca limitano solo la vista e la stampa.
* **Stampa** usa il browser, anche per salvare in PDF.

Il backup è logico e sequenziale. Il profilo di base esclude i programmi settimanali. Firmware, memoria completa e registri fuori catalogo restano esclusi da ogni profilo. Questi file non si importano nella centralina. Per recuperare OptoBerry usa gli [archivi cifrati](backup.md). Conserva le copie in un archivio privato. Chi può leggere il pannello può scaricarle.

## Fasce orarie sperimentali

Il pannello 0.4 mostra i programmi di riscaldamento e acqua calda sanitaria solo con un profilo esteso compatibile. Le due serie di sette blocchi giornalieri hanno una sezione separata. Il confronto usa i byte originali. Se un giorno manca nella vecchia acquisizione, il confronto resta indeterminato. Il JSON conserva i dati e il CSV include anche i blocchi giornalieri. Le spiegazioni dei parametri si aprono dalla singola riga.

Verifica gli intervalli sul display. Il significato dei numeri di fase, il primo giorno e la precedenza delle sovrapposizioni sono ancora da confermare. Il lettore verifica l’intero identificativo della regolazione prima del ciclo esteso. Il pannello non invia comandi.

[Vitosoft XML](https://github.com/sarnau/InsideViessmannVitosoft/blob/main/VitosoftXML.md) · [Vitohome](https://github.com/SoulSolistice/esphome_vitohome/blob/main/scripts/README.md) · [CU401B_S](https://github.com/SoulSolistice/esphome_vitohome/blob/56efb072ca6ee7402a68418be5c0fea93ee1bf58/example/catalogs/en/cu401b_s.yaml)

Queste fonti indipendenti aiutano a interpretare eventi e conversioni. Il catalogo CU401B_S deriva dagli XML. Una lunghezza discordante o più eventi sullo stesso indirizzo richiedono ulteriori riscontri.

## Installazione e conservazione

Installa lettore e [pannello](diagnostics.md) della stessa versione. Per la prova locale usa `python3 src/diagnostics.py --demo` e apri `http://127.0.0.1:8787/configuration`. La demo genera due esempi sintetici. Per un impianto reale, verifica prima modello, dimensioni e compatibilità di ogni voce. Il profilo pubblico è specifico per WO1C 204D e la raccolta aggiuntiva è facoltativa.

Con `writes_enabled = false` e `allow = []`, crea come amministratore il file vuoto `/etc/optoberry/survey.enabled` e riavvia il servizio `optoberry`. Il lettore identificato riusa otto campioni ordinari e legge gli altri nelle pause. Nessuna richiesta del browser raggiunge la seriale. Il campionamento tenta un ciclo ogni 24 ore dall’avvio del precedente, senza recuperare i periodi persi. In caso di interruzione resta disponibile l’ultima acquisizione completa. Controlla la data. Il file di abilitazione può essere rinominato a servizio fermo per sospendere i cicli successivi.

Il lettore conserva fino a 30 acquisizioni in `/var/lib/optoberry/surveys.json`. Il pannello legge la copia in RAM e serve `GET /settings.json` solo attraverso gli stessi ingressi della diagnostica. Esporre esclusivamente dietro autenticazione e TLS o tramite tunnel locale. Non mescolare acquisizioni di macchine o profili diversi. Prima di cambiare regolazione conserva separatamente l’archivio. Il profilo esteso e i dati reali restano privati.

## Fonti e limiti

- [M1 · Viessmann 6137072 DE, pp. 100–111](https://heizungstechnik-online.de/wp-content/uploads/downloads/Montage-und-Serviceanleitung-200-S-AWB-M-E-AC-201-D.pdf#page=100) riporta i valori iniziali per famiglia. [WO1C, pp. 205–207](https://community.viessmann.de/viessmann/attachments/viessmann/customers-heatpump-hybrid/33274/1/Vitotronic%20200%20WO1C_2020.PDF#page=205) descrive il modulo di codifica e i limiti specifici della macchina.
- [OpenV P300](https://github.com/openv/openv/wiki/Protokoll-300) e [vcontrold](https://github.com/openv/vcontrold) sono riferimenti comunitari. Nel demone in C (GPL-3.0), [vcontrold.xml](https://github.com/openv/vcontrold/blob/master/xml/300/vcontrold.xml) definisce unità e protocolli, mentre [vito.xml](https://github.com/openv/vcontrold/blob/master/xml/300/vito.xml) associa comandi, apparecchi, indirizzi e lunghezze. L’esempio usa 6300 per la temperatura nominale ACS, sulla WO1C esaminata leggiamo 6000. Non importare questi indirizzi automaticamente e non avviare un secondo demone sulla stessa porta.
- [InsideViessmannVitosoft](https://github.com/sarnau/InsideViessmannVitosoft/blob/main/VitosoftSoftware.md) distingue gli XML dell’installer da quelli aggiornati. Per una verifica futura annotare versione e provenienza di ecnDataPointType.xml, ecnEventType.xml ed ecnVersion.xml. Nessun XML proprietario è richiesto o distribuito.
