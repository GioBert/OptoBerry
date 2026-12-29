# Gestione di OptoBerry 0.5.2

**Hai già la rc.4?** [Aggiornamento e ripristino](upgrade.md)

[Prima installazione e Discovery](quickstart.md)

[English](operations.en.md) · [Progetto](../README.md)

Il servizio legge 51 canali della Vitotronic WO1C con identificativo 204D. Richiede Linux con systemd, Python 3.11 o successivo e pySerial. Il profilo presuppone un solo adattatore CH340 (1a86:7523). Verifica il percorso in `src/optoberry.py` e ferma eventuali altri lettori prima di avviare il servizio.

## Installazione su un sistema nuovo

Dal terminale di amministrazione, nella cartella dei sorgenti, esegui i [comandi di installazione](../scripts/install.sh) con `sudo bash scripts/install.sh`. L’installazione si interrompe se esistono già configurazione, utente o servizio. Non serve un broker. Il servizio non apre porte di rete.

```sh
sudo systemctl status optoberry
sudo python3 -B /opt/optoberry/current/optoberry.py status
sudo journalctl -u optoberry -n 25
```

Attendi il primo ciclo completo. Le colonne riportano indirizzo, valore o dati grezzi, unità se presente, qualità ed età in secondi. Il servizio aggiorna la vista locale ogni cinque secondi. Gli intervalli dei canali vanno da 5 a 300 secondi. Le pressioni e le temperature con un terzo byte mantengono il codice di stato. Le energie sono stime. Confronta le misure con il display prima di usarle nelle automazioni.

Il file `/var/lib/optoberry/data.sqlite` contiene dati privati. Conserva sette giorni di campioni con sequenza, ora UTC, ora locale, telegramma e qualità. Il registro dei comandi resta separato nella tabella commands. Sotto 1 GB libero il servizio interrompe la raccolta. Dopo ripetuti errori controlla il cavo e il registro prima di usare `systemctl reset-failed optoberry` e `systemctl start optoberry`.

## Scrittura locale facoltativa

**Lascia la configurazione iniziale in sola lettura.** Il percorso di scrittura è stato verificato con il simulatore. La compatibilità in scrittura sulla macchina reale resta da confermare. Nessuna modifica via rete o MQTT. L’unico comando riguarda la temperatura ambiente normale del primo circuito (2000). Prima di abilitarlo verifica modello, indirizzo, circuito, unità e valore sul display. Evita la prova se il riferimento non coincide.

Solo dopo queste verifiche e con autorizzazione esplicita, in `/etc/optoberry/config.toml` imposta `writes_enabled = true` e `allow = ["room_normal"]`, poi riavvia il servizio. Il comando amministrativo è `sudo python3 -B /opt/optoberry/current/optoberry.py room_normal ATTUALE NUOVA`. Sostituisci i segnaposto con gradi interi. Sono ammessi un solo grado di differenza, destinazione da 18 a 22 °C, richiesta recente entro 15 secondi e intervallo superiore a cinque minuti. Sono limiti del programma.

Il servizio rilegge il valore prima e dopo l’invio. Una risposta incerta lascia un comando in sospeso e blocca le altre modifiche anche dopo il riavvio. Non ripetere l’ordine. Verifica prima il display e il registro. Ripristina la configurazione di sola lettura con `writes_enabled = false` e `allow = []`, poi riavvia il servizio. Questo non annulla un valore già accettato dalla regolazione.

## Manutenzione e ripristino

Per fermare anche l’avvio automatico usa `sudo systemctl disable --now optoberry`. Verifica nel registro la conferma EOT e la chiusura della seriale. Prima di un aggiornamento salva configurazione e database a servizio fermo, prepara i nuovi file in una cartella di versione separata e lancia `python3 -B tests/run.py`. Mantieni la sola lettura. Aggiorna il collegamento `/opt/optoberry/current` e verifica la compatibilità dello schema. Per tornare indietro ripristina collegamento, unità e dati compatibili a servizio fermo. Esegui `sudo systemctl daemon-reload` e `sudo systemctl enable --now optoberry`. Controlla identificativo, numero e freschezza dei canali.

## MQTT facoltativo

L’installazione di base avvia soltanto la raccolta. Per pubblicare servono Paho MQTT 2, un broker TLS e un profilo locale con 23 definizioni di canale. Il servizio separato optoberry-mqtt.service usa credenziali systemd e un utente senza accesso seriale. Il broker deve consentire al client optoberry soltanto la pubblicazione su optoberry/v1/state e optoberry/v1/availability. Non conservare gli stati. Configurare MQTT Discovery separatamente con un account amministrativo. Per mantenere lo storico verificare gli identificativi esistenti, impostare default_entity_id e assegnare unique_id stabili. Tenere configurazioni domestiche, certificati e segreti fuori dal repository.

## Campagna diagnostica facoltativa

Disattivata per impostazione iniziale. Il monitor WO1C in sola lettura verifica la revisione prima di raccogliere. Solo per una prova esplicitamente autorizzata, il file esterno `/etc/optoberry/frost24.until` deve contenere all'avvio un termine Unix in secondi, futuro ed entro 86 700 secondi. Tenere separati i file delle diverse prove. Il lettore accoda campioni a `/var/lib/optoberry/frost24.jsonl`. Il limite di 24 MB è controllato prima di ogni campione. Togliere il file di scadenza interrompe la raccolta al controllo successivo. Un marcatore di errore impedisce la ripresa. Per il riepilogo a raccolta conclusa, mantenere il termine disponibile ed eseguire `frost24_report.py` come utente di servizio. Trattare acquisizione e resoconto come privati. Il riepilogo esclude coppie 130B/B446 oltre 5 secondi e separa gli episodi oltre 30 secondi. Fonti e limiti in OB-014 e nel codice di acquisizione. Nessun invio MQTT.

## Verifiche prima di un aggiornamento

Conserva lo SHA del codice in uso e la configurazione privata separatamente. Prima del cambio verifica che non ci siano operazioni di backup in corso. Controlla lo spazio disponibile, lo stato dei servizi, la freschezza dei campioni e la disponibilità delle entità MQTT anche dopo il cambio. Se occorre tornare alla versione precedente, ripristina il codice identificato dallo SHA e conserva il database corrente.

La cache del pannello riusa per 25 secondi le risposte dello storico e per 5 minuti quelle dell’energia. Se l’orologio arretra, il grafico omette gli intervalli con sequenze sovrapposte. I campioni originali restano nello storico secondo le normali regole di conservazione.

Per il ripristino dal browser, ripeti l’anteprima se il profilo cambia. Durante le operazioni più grandi il servizio ricontrolla periodicamente lo spazio libero e interrompe la preparazione sotto i 128 MiB. Questo margine si aggiunge ai controlli iniziali descritti nella [guida al backup](backup.md).
