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

Il file locale facoltativo /etc/optoberry/display-reference.json contiene solo riscontri datati. In sua assenza il grafico non viene stimato. Non distribuire dati personali. La demo usa esempi sintetici.

In Impianto seleziona In diretta o Dati parziali per vedere la disponibilità e le misure scadute. Gli avvisi della macchina restano separati.

## Display Vitotronic

[Guida al display](display.md) · Demo, attivazione, menu e origine dei dati.

Per tornare alla rc.4 ripristina il pannello completo e le unità della stessa versione, compresi gli eventuali override originali. Segui la [procedura di ripristino](upgrade.md#ripristino).

## Icone e accesso con Safari

Se il proxy richiede una password HTTP Basic, anche una richiesta automatica di icone può ricevere una richiesta di accesso. Con Nginx puoi usare [questo esempio](../examples/nginx-icons.conf) nel blocco server. Copia soltanto `mark.svg`, `favicon.ico` e `apple-touch-icon.png` da `panel/` in `/var/www/optoberry-icons/`. Mantieni le restrizioni di rete sul server e l’autenticazione nella posizione protetta del pannello. Verifica la configurazione prima di ricaricare Nginx. Senza credenziali controlla che solo le icone rispondano con 200 e che la pagina e le API richiedano ancora l’accesso. Per il ripristino rimuovi l’inclusione e ricarica Nginx. Questo esempio non cambia il salvataggio delle password nel browser.

## Accesso al pannello HTTPS

[Accesso, uscita e recupero password](../gateway/README.md) per un pannello privato con sessioni. Il gateway è facoltativo.

## Schede componenti private

Il pannello ordinario funziona senza inventario. Per mostrare le schede, prepara fuori da Git un file come [l’esempio sintetico](../examples/equipment.json) e aggiungi agli argomenti esistenti del pannello `--equipment-file /etc/optoberry/equipment.json`. Usa un file regolare UTF-8 leggibile soltanto dall’amministratore e dal servizio del pannello. Un file indicato ma non valido impedisce l’avvio. Verificalo prima in isolamento.

Lo schema 1 accetta fino a 32 schede in 32 KiB. Ogni scheda associa da 1 a 16 chiavi distinte a etichetta, modello e fino a 8 note. La prima chiave apre il dettaglio. Usa indirizzi del piano di lettura o identificatori locali minuscoli. Testi semplici di massimo 180 caratteri, facoltativamente italiano e inglese separati da `|`. Evita matricole, indirizzi e informazioni personali. Tutti gli utenti del pannello possono leggere questi campi da `/equipment.json`. La demo li ignora. Il file originale, le immagini e le credenziali restano esterni.

Per migrare, associa le vecchie schede alle stesse chiavi e controlla i modelli incerti. Per tornare alla versione precedente conserva il profilo separato e rimuovi l’argomento prima di avviare il vecchio pannello. Nessuna conversione dello storico o pubblicazione MQTT.
