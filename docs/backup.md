# Backup e ripristino di OptoBerry

[English](backup.en.md) · [Installazione](quickstart.md)

| Situazione | Procedura |
|---|---|
| L’installazione funziona e vuoi salvare o reintegrare dati | [Browser HTTPS](#dal-browser-con-il-gateway-https-privato) oppure [console](#prepara-le-copie-da-console) per creare le copie |
| Hai perso la memoria del Pi | [Ripristino esplicito](#ripristino-esplicito) su sistema pulito, prima configurazione e poi storico |
| Devi solo aggiornare il programma | [Aggiornamento](upgrade.md), mantenendo identità e database |

L’installazione standard chiede il nome della casa e quello dell’impianto prima di avviare il lettore. Scegli nomi brevi senza indirizzi o dati personali. Ogni installazione ha un UUID v4 privato distinto anche a parità di nomi. Per cambiare entrambi i nomi usa **Rinomina** nella console e rinnova la copia di sistema. L’UUID resta invariato. Un’istanza per installazione, senza registro centrale o geolocalizzazione.

## Dal browser con il gateway HTTPS privato

In **Configurazione** controlla i nomi di casa e impianto e usa **Modifica nomi**. L’UUID resta lo stesso. Aggiorna il backup della configurazione dopo ogni modifica. Il pannello chiede di nuovo la password condivisa per le operazioni protette. La regolazione rimane in sola lettura.

In **Backup e ripristino**, scegli **Configurazione** oppure **Storico**.

1. Premi **Crea backup** e scarica la chiave privata .agekey. Controlla che il download sia riuscito. Ogni copia ha una chiave diversa.
2. Inserisci la password del pannello e scarica il file .age con lo stesso nome di base. Sposta la chiave in una cassaforte separata dal file. Senza chiave non puoi recuperare i dati.
3. Per verificare, premi **Ripristina**, seleziona entrambi i file e inserisci la password. La chiave viene trasmessa al Pi via HTTPS per la verifica. Chiudi il riepilogo per uscire senza modificare i dati.
4. Per applicare, controlla il riepilogo, reinserisci la password e conferma. La configurazione ripristina i file del profilo sulla stessa installazione e riavvia il pannello. I parametri MQTT recuperati rimangono in attesa, il collegamento attivo è conservato. Le opzioni del lettore valgono al successivo avvio. Lo storico aggiunge i campioni mancanti e conserva i successivi. Una sequenza in conflitto, una diversa identità o più di 30 rilievi distinti nell’archivio recuperato fermano il ripristino. I rilievi recuperati restano separati dalla rotazione del lettore.

Usa solo copie fidate. L’identità identifica l’installazione, senza certificare la provenienza del file. Una sessione alla volta, massimo 1 GiB per archivio, 5 milioni di record complessivi. Prevedi almeno 3600 MiB liberi sul Pi per lo storico e spazio sul dispositivo per il download. I dati temporanei del servizio sono privati e scadono dopo 20 minuti di inattività. Una copia locale dei file di configurazione precedenti resta accessibile al solo amministratore in /var/lib/optoberry-recovery. Il ripristino di più file può rimanere incompleto in caso di interruzione elettrica. Per una memoria vuota usa la procedura amministrativa seguente.

Occorrono age, identità inizializzata, pannello standard con --installed-profile e gateway nello stesso sistema. Usa un proxy privato che inoltri Origin, cookie e intestazioni personalizzate e ammetta POST da 768 KiB. Non esporre il socket Unix o il pannello locale. Per disattivare la gestione web ferma e disabilita optoberry-recovery.service.

### Attivare il servizio web

Dalla stessa revisione usata per il lettore, dopo aver verificato il [gateway](../gateway/README.md), esegui sul Pi

```sh
sudo install -m 644 systemd/optoberry-recovery.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now optoberry-recovery.service
sudo systemctl is-active optoberry-access optoberry-panel optoberry-recovery
```

Accedi di nuovo e verifica che **Configurazione → Backup** mostri i nomi corretti. Se il profilo cambia dopo l’anteprima, riapri e verifica l’archivio. Per lo storico lascia spazio anche alla copia temporanea e al WAL. Il servizio ricontrolla lo spazio durante la preparazione. Se fallisce, conserva gli originali e verifica spazio, dimensione e chiave prima di riprovare.

## Prepara le copie da console

Senza il servizio di gestione web, in **Configurazione → Backup** scegli operazione e archivio. Esegui il comando mostrato nella console amministrativa del Pi. Puoi anche aprire il menu con il comando seguente.

```sh
sudo python3 -B /opt/optoberry/current/optoberry.py backup
```

1. Prepara una coppia di chiavi [age](https://github.com/FiloSottile/age) dedicata per installazione su un computer fidato. Con age installato, in una cartella privata su supporto separato usa `age-keygen -o recovery.agekey` e `age-keygen -y recovery.agekey > recipient.txt`. Tieni due copie protette della chiave privata, separate dagli archivi. Senza chiave privata non puoi decifrare le copie. Sul Pi serve solo il file pubblico recipient.txt per esportare. Proteggilo dalla sostituzione.
2. **Esporta** prima system, poi history. Indica per ciascuno un nuovo percorso assoluto con estensione .age e il percorso del file pubblico. Usa un supporto privato locale con permessi Unix e hard link, spazio sufficiente e nomi generici datati. Non tenere l’unica copia sulla memoria da proteggere. Registra separatamente la revisione del codice, la provenienza e l’impronta SHA-256 dei file cifrati.
3. **Verifica** entrambe le copie sull’istanza corrispondente o su un banco di recupero fidato. Indica archivio e percorso della chiave privata locale, file regolare con modalità 600. Verifica decifratura, formato, identità se presente e coerenza SQLite in area temporanea riservata. Per history occorre già l’identità di sistema. Verifica la provenienza con il registro separato, chiunque abbia la chiave pubblica può creare un altro archivio. Rimuovi il supporto della chiave dal Pi dopo l’uso. Ripeti periodicamente la prova di recupero.

## Ripristino esplicito

Su Debian pulito usa i sorgenti della revisione compatibile contenente questa procedura. Lascia scollegato Optolink. Non eseguire prima l’installazione ordinaria.

```sh
sudo bash scripts/install.sh --recover
sudo python3 -B /opt/optoberry/current/optoberry.py backup restore system
sudo python3 -B /opt/optoberry/current/optoberry.py backup restore history
```

L’installatore prepara i file senza avviare il lettore. Inserisci i percorsi come per la verifica. Controlla data, tipo e, per il sistema, i nomi prima di digitare RESTORE. Una destinazione nuova acquisisce l’identità dall’archivio di sistema. Puoi omettere lo storico. Se lo importi, fallo prima di avviare il lettore, con la stessa identità e la directory dati vuota. Nessuna fusione, sovrascrittura, autorizzazione di scrittura o invio di comandi. Se manca spazio, la chiave è errata o la procedura si interrompe, conserva gli originali e riparti su una nuova memoria pulita. Un’interruzione di alimentazione durante la pubblicazione di più file può lasciare un insieme incompleto.

Controlla i profili, le autorizzazioni e il dispositivo prima di collegarlo. Solo dopo la verifica dell’amministratore, avvia separatamente il lettore con `sudo systemctl enable --now optoberry.service` e segui la [guida dal punto 2](quickstart.md). Non attivare contemporaneamente due lettori sullo stesso dispositivo.

## Perimetro e conservazione

- **system** contiene installation.json (solo amministratore), eventuali equipment.json, initial.json, display-reference.json, display-observations.json e la presenza di wo1c.enabled, survey.enabled e display-preferences.enabled in /etc/optoberry. La configurazione di scrittura viene sempre ricreata dai valori standard disabilitati. Software e unità si reinstallano dai sorgenti.
- **history** contiene la tabella samples di data.sqlite in ordine di sequenza e, se presenti, `surveys.json` e `restored-surveys.json` in `/var/lib/optoberry`. La lettura SQLite vede i dati confermati. Le acquisizioni di configurazione sono lette separatamente. La pulizia ordinaria conserva sette giorni di nuovi campioni e fino a 30 rilevazioni correnti. La sequenza importata e una copia separata dei rilievi recuperati restano disponibili dopo la rotazione. Conserva gli originali cifrati per gli intervalli precedenti e limita la durata delle copie allo scopo.
- **Esclusi** comandi e loro esiti, cache, tentativi e campagne diagnostiche temporanee, cataloghi personalizzati, sistema operativo, rete, override, foto, utenti, chiavi, sessioni, credenziali MQTT e dati di Home Assistant. Riconfigura a parte gli accessi e le integrazioni. I JSON e CSV del pannello restano estratti di consultazione. Nessuna replica automatica.

## Personalizzazioni recuperate

I soli due campi di config.toml sono permessi. L’archivio li normalizza a writes_enabled=false e allow=[] e il recupero verifica che l’installatore abbia già impostato questi valori. Campi sconosciuti interrompono l’esportazione.

L’unità standard legge panel-profile.json all’avvio. L’esportazione riconosce ExecStart su una riga e gli override documentati in /etc/systemd/system, compresi --live-display e --equipment-file con un file JSON regolare direttamente in /etc/optoberry. L’inventario diventa equipment.json. Comandi e percorsi originari restano esclusi. Prima di installare il pannello controlla i due valori live ed equipment. Imposta a false la vista da disabilitare. Con equipment attivo, i lettori del pannello vedranno le schede.

Per MQTT vengono preparati solo il nome DNS del broker e la mappa convalidata dei 23 canali nei file mqtt.env.pending e channels.json.pending, riservati all’amministratore. Verifica broker e identificativi. Per riattivare esplicitamente l’integrazione, segui la [procedura MQTT](quickstart.md) usando i due file controllati come sorgenti di mqtt.env e channels.json al posto della generazione della mappa. Fornisci a parte certificato e credenziali. Nessuna connessione o pubblicazione Discovery automatica.

## Consultare lo storico recuperato

Il pannello mantiene la finestra mobile. Dalla console privata puoi elencare date UTC e conteggi, consultare un registro di una data elencata o rileggere i rilievi originali. Sostituisci data e indirizzo di esempio. L’output è privato. Ogni riga riporta secondi UTC, ora locale, indirizzo, valore, unità, qualità e byte esadecimali.

```sh
sudo python3 -B /opt/optoberry/current/optoberry.py backup browse
sudo python3 -B /opt/optoberry/current/optoberry.py backup browse 2025-01-06 0105
sudo python3 -B /opt/optoberry/current/optoberry.py backup browse surveys
```

I campioni importati occupano spazio e rientrano nelle esportazioni successive. Verifica la capacità prima del recupero. Il vecchio lettore ignora il limite della sequenza importata. Conserva l’originale cifrato prima di tornare a versioni precedenti.

## Formato

age con destinatario X25519, JSON Lines UTF-8. Intestazione optoberry v3 per il sistema e v4 per lo storico con tipo, UUID, data Unix, nomi (segnaposto nello storico) e file consentiti. Per ogni campione seguono sequenza, UTC, ora locale ISO con fuso, indirizzo, byte esadecimali, valore, unità, qualità e trama esadecimale. Nello storico seguono gli intervalli diagnostici e le acquisizioni già presenti nel database, comprese le trame A801 registrate e le trascrizioni del display. Le fotografie sono escluse. La chiusura v4 conta separatamente campioni (rows), intervalli (run) e acquisizioni (batch). Il ripristino web ignora i duplicati, può estendere intervalli compatibili e rifiuta sovrapposizioni discordanti. Lo storico v3 resta leggibile senza queste informazioni. Per leggere la v4 serve un programma aggiornato. Massimo 4 MiB per intestazione, 5 milioni di record complessivi, 2 KiB per campione e 8 KiB per riga diagnostica. La v1 di prova usa home e plant, convertiti in names in memoria. La versione 2 rimane leggibile senza le nuove opzioni. Versioni sconosciute respinte. La compatibilità riguarda questi schemi, senza importare immagini di disco o database arbitrari.
