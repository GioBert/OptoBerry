# Diagnostica locale

**0.5.2** · Impianto mostra subito cosa sta facendo la pompa. Lo scarto fra mandata e obiettivo compare solo durante il probabile riscaldamento, con letture distanti al massimo 15 secondi. Seleziona un componente per approfondire. Espandi i dettagli tecnici per lo schema e i valori originali.

[Energia](energy.md) · Ricariche ACS, andamento del bollitore e stime dei consumi del compressore.

[OptoBerry](../README.md) · [English](diagnostics.en.md)

La pagina è facoltativa e in sola lettura. Usa il lettore esistente e funziona anche senza MQTT, Internet e Home Assistant. Con il profilo WO1C 204D mostra 51 registri. La pagina non richiede interrogazioni supplementari alla pompa.

## Accesso

Su Debian con systemd, dopo aver installato il lettore, installare il pacchetto della distribuzione `python3-aiohttp`. Dalla cartella del repository eseguire `sudo sh scripts/install-panel.sh`. Verificare che il protocollo corrisponda alla versione del lettore. L’installazione abilita optoberry-panel.service e optoberry-history.socket. La pagina ascolta solo su 127.0.0.1, porta 8787.

Sul proprio computer aprire `ssh -N -L 127.0.0.1:8788:127.0.0.1:8787 user@host` sostituendo utente e host con quelli già autorizzati. Verificare la chiave dell’host prima di accettarla. Aprire [la pagina locale](http://127.0.0.1:8788/) e terminare il tunnel con Ctrl+C. Usare il tunnel anche tramite VPN. Chi può raggiungere la porta locale può vedere le misure. Non inoltrarla a reti pubbliche.

Per la dimostrazione su un computer con Python 3.11 o successivo e aiohttp 3.x, eseguire `python src/diagnostics.py --demo` nella cartella sorgente e aprire http://127.0.0.1:8787/. Il contrassegno DEMO identifica i dati sintetici.

Per un collegamento da un altro sito usare `/open` dietro un proxy HTTPS autenticato. Solo una richiesta GET senza parametri con navigazione esplicita del documento può ottenere la pagina statica. La provenienza del clic non è verificata. I metadati non sostituiscono il login. Per i preferiti usare la radice. Il blocco delle richieste tra siti rimane sulle API.

## Consultazione

* **Impianto** mostra le temperature e le potenze. Le linee descrivono funzioni, non la disposizione delle tubazioni. La modalità è un’ipotesi dopo due osservazioni coerenti del compressore e delle potenze. Un compressore fermo non implica che tutti i componenti siano fermi.
* **Andamento** confronta fino a due serie. I dati sono aggregati in un massimo di 480 intervalli per serie. La linea mostra la media e i segmenti verticali gli estremi. La tabella e il CSV riportano i dati aggregati, con tempi UTC nel CSV. Gli stati numerici medi non sono codici istantanei. Le finestre fino a sette giorni dipendono dai campioni disponibili. Gli intervalli con sequenze temporali intrecciate vengono filtrati quando rilevati. Non ricostruire durate attraverso interruzioni.
* **Messaggi** distingue registrazione storica e blocchi di stato. Per 2C sono riportate le alternative del manuale WO1C 09/2020. Serve la conferma sul display. Non è un dizionario completo di guasti.
* **Sistema** consente la ricerca per nome o indirizzo. I dettagli tecnici mostrano anche i byte. A indica un riscontro specifico, B un’interpretazione da catalogo, C un’ipotesi. La scelta dei dettagli non assegna privilegi.

## Funzionamento

Il browser riceve un’immagine completa e poi le differenze via SSE ogni cinque secondi. Una scheda nascosta chiude il flusso. Il sito segnala un’interruzione dopo 15 secondi e scarta le misure più vecchie di due periodi più dieci secondi. Le serie storiche si aggiornano a intervalli compresi tra 30 secondi e cinque minuti. L’estrattore avviato da systemd su richiesta apre SQLite in lettura. La pagina non dispone del socket di comando né della seriale.

Per verificare i servizi usare `systemctl status optoberry-panel optoberry-history.socket`. Per disattivare la pagina eseguire `sudo systemctl disable --now optoberry-panel.service optoberry-history.socket`. Raccolta e MQTT rimangono indipendenti.

## Regolazione Vitotronic

Apri [la demo locale](http://127.0.0.1:8787/configuration#vitotronic) e scegli Riscaldamento, Acqua calda, Impianto o Informazioni. Il display sperimentale è incluso nella demo e si può abilitare sul pannello reale. La demo simula anche gli orari. Il profilo pubblico di base ha 12 parametri. Senza acquisizioni aggiuntive alcuni campi restano vuoti. Il ricircolo usa una lettura separata.

[Modello sintetico](../examples/display-reference.example.json) per trascrivere il proprio display. Imposta la data ISO, le cinque mandate a +20, +10, 0, −10 e −20 °C esterni, inclinazione, scostamento e temperatura ambiente impostata. Le fasce facoltative del lunedì sono terne di inizio e fine in minuti da mezzanotte e codice di fase. Ometti le fasce sconosciute. Conserva il file compilato fuori da Git e leggibile dal servizio. I valori sono visibili a chi accede al pannello.

In Configurazione, Regolazione Vitotronic mostra le impostazioni giornaliere e le misure correnti. Cambiando acquisizione cambiano soltanto i valori di archivio. Per i byte originali, il confronto e i download aprire Confronto e registri (/configuration#registers). Le fasce sovrapposte sono separate. Le etichette del lunedì richiedono corrispondenza con i riscontri disponibili. I comandi della centralina restano esclusi.

Il file locale facoltativo /etc/optoberry/display-reference.json contiene solo riscontri datati. In sua assenza il grafico non viene stimato. Non distribuire dati personali. La demo usa esempi sintetici. Per tornare alla versione precedente ripristinare insieme src/diagnostics.py, panel/configuration.html, panel/configuration.js, panel/configuration.css e panel/alerts.js della stessa versione. Nessuna migrazione del database.

In Impianto seleziona In diretta o Dati parziali per vedere la disponibilità e le misure scadute. Gli avvisi della macchina restano separati.

## Display Vitotronic

Il programma è sperimentale e in sola lettura. Usa il flusso esistente. Su un’installazione con systemd, verifica il comando attuale con `systemctl cat optoberry-panel`. Se usi l’unità standard, crea un override con `sudo systemctl edit optoberry-panel` e inserisci il blocco seguente.

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/python3 -B /opt/optoberry/panel/diagnostics.py --live-display
```

Riavvia solo il pannello con `sudo systemctl restart optoberry-panel`. Per disattivare la funzione rimuovi solo il blocco aggiunto, ricarica systemd e riavvia il pannello. Tieni i rilievi locali fuori da Git.

### Avvio dai sorgenti

Avvia il pannello con `python src/diagnostics.py --live-display` e apri Configurazione → Display Vitotronic (`/configuration#display`). Per disattivarlo riavvia il pannello senza l’opzione e ricarica la pagina. Con `--demo` prevale sempre il profilo sintetico. La vista non invia comandi. Usa solo il flusso e il rilievo già caricati da Configurazione. Non richiede HA.

Il numero nella casa è il nominale normale. Le richieste CR1 sono separate e scadono dopo 120 s. Se il flusso manca per 16 s le misure scompaiono. Curva e fasce indicative si riferiscono all’ultimo rilievo caricato, valido per 25 ore. Ricarica la pagina per acquisire un rilievo più recente. Il confronto storico non cambia la sorgente del display. Apri la guida per fonte e ora. Verifica il programma attivo sul dispositivo.

### Fase 5 · Programmi e stati

Da Riscaldamento, Acqua calda e Impianto scegli un giorno. Da Informazioni apri direttamente il grafico del giorno della centralina, oppure lunedì se l’ora manca. Le frecce orizzontali cambiano giorno, quelle verticali selezionano una fascia. La linea gialla indica l’ora letta da 08E0. Le righe sovrapposte non stabiliscono priorità. Non si presume un regime negli intervalli vuoti.

CR1 e ACS usano il rilievo giornaliero. Il ricircolo usa l’ultima settimana WO1C valida per 25 ore. Accumulo, elettrico e rumore mostrano solo il lunedì del riferimento datato facoltativo. Anche i punti della curva sono datati. I consensi 6015 e 7902 sono separati dalle uscite comuni 0488 e 0489. B000 e le richieste 1180 e 1185 sono codici. Le richieste e il nominale ACS attivo scadono dopo 180 s. Per gli stati non confermati consulta la centralina.

### Fase 6 · Diagnostica e avvisi

Apri Diagnostica dal display oppure tieni premuto ? nella schermata base. Con ◀ e ▶ scorri sei pagine. ▼ passa al circuito frigorifero e da lì agli utilizzatori. Le letture possono riferirsi a istanti diversi. Un trattino indica un dato assente, scaduto o non valido. Le percentuali degli attuatori prive di riscontro sono escluse.

Avvisi usa lo stesso stato di Messaggi. I blocchi 0700, 0704 e 0708 devono essere disponibili e recenti. Il primo byte di 0710 è mostrato separatamente come ultimo codice in memoria, anche dopo il rientro. In Dettaglio scorri fino a 20 codici con ▲ e ▼. Il collegamento a Messaggi apre la cronologia in una nuova scheda del pannello. Verifica gli avvisi sulla centralina. Nessuna conferma, cancellazione o modifica è disponibile.

### Fase 7 · Protocollo, impostazioni e guida

In Informazioni → Protocollo d’esercizio usa ▲▼ per la settimana, ◀▶ per quattro righe, OK o tocco per il dettaglio. Con ? leggi la guida della pagina. Con ↩ torni alla selezione. CW è il numero di settimana visualizzato. La data in giallo indica quando sono state osservate le righe. Non è confermato l’anno delle settimane né il significato specifico dei canali. Non vengono calcolati totali o ricostruite settimane mancanti.

In Impostazioni solo Ora/data usa il registro 08E0. Lingua, unità, nome e livelli descrittivi del display fisico provengono dal rilievo. La lingua di OptoBerry resta indipendente. Nessun comando di modifica o ripristino.

Con --live-display è possibile fornire il file facoltativo /etc/optoberry/display-observations.json, separato da display-reference.json. Conservarlo fuori dal repository. I dati ammessi, compreso il nome del circuito, saranno visibili a chi accede a Configurazione. Ricaricare la pagina dopo un aggiornamento. Esempio sintetico con una riga nell’ordine CW, T.in °C, T.out °C, HP1 h, HP2 h, AC h, NC h

```json
{"day":"2025-01-06","weeks":[[1,6.5,4.5,24,0,1,0]],"settings":{"language":"EN","unit":"C","contrast":"middle","control":"above","saver":"below","circuit":"HC 1"}}
```

Data ISO obbligatoria. Sono ammessi fino a 53 numeri di settimana distinti, mantenuti nell’ordine fornito. Una riga non valida esclude la tabella completa. Le preferenze si verificano separatamente. I livelli below, middle e above descrivono la posizione rispetto alla metà. Un dato assente resta indisponibile. Rimuovere il riferimento dalla configurazione locale e ricaricare per tornare alla vista senza rilievi.
