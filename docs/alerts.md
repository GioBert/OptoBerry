# Messaggi e avvisi

[English](alerts.en.md) · [Installazione](quickstart.md)

Un avviso compare sotto il menu, anche su Energia e Configurazione. Il numero accanto a Messaggi conta i segnali attivi. Apri **Messaggi** per vedere anche quelli cessati. Il pulsante **Segna come letto qui** salva un segno nel browser per quell'episodio. Rimane visibile ogni avviso attivo. La centralina si gestisce dal suo display.

| Livello | Significato |
|---|---|
| info | Nessun segnale rilevato nei tre blocchi aggiornati |
| attention | Segnale da identificare sul display |
| warning | Avvertimento riconosciuto, ad esempio sbrinamento interrotto |
| lockout | Riservato ai blocchi documentati. Ancora nessuna associazione verificata |

Dati assenti o scaduti producono uno stato indeterminato. Controlla la centralina anche se il pannello non mostra avvisi. I messaggi brevi possono sfuggire al campionamento.

## Interpretazione e limiti

Sul profilo WO1C 204D abbiamo confrontato AA sul display con il bit 2 del byte 21 di 0700, contando da zero. La chiave 0700-AA rappresenta quel segnale. Per gli altri bit il suffisso esadecimale indica soltanto la posizione numerica nel blocco. Non trasferire il significato fra 0700, 0704 e 0708. Il registro 0710 contiene l'ultimo codice memorizzato. Il solo storico non genera un avviso.

La cronologia usa i campioni SQLite, con letture nominali ogni 30 secondi e aggiornamento della vista ogni 30 secondi. Mostra fino a 80 episodi delle ultime 24 ore. Gli orari seguono il browser. Per AA si cerca anche un arresto osservato seguito, dopo la cessazione, da due campioni di marcia entro 15 secondi con assorbimento positivo recente. La ripartenza non certifica l'esito dello sbrinamento successivo. Lo stato istantaneo e la cronologia possono aggiornarsi in momenti diversi.

## Tre viste dello stesso impianto

- **Segnalazioni attive** usa i campi di 32 byte 0700, 0704 (EEV1) e 0708 (VV). La lettura nominale è ogni 30 secondi. Dopo 70 secondi senza dati validi lo stato attuale è incerto.
- **Cronistoria della regolazione** distingue le trascrizioni confermate del display, ordinate per posizione, dalle variazioni di 0710. Questo registro di nove byte può conservare lo stesso codice con un orario diverso. Il tempo BCD è indicativo, al minuto, senza conversione di fuso. Non identifica con certezza la cessazione. Il pannello mostra fino a 30 variazioni recenti. Per le acquisizioni A801 già verificate si interpretano solo i segnali 2C con suffisso 0300 sulla revisione WO1C collaudata. Gli altri interrompono la ricostruzione. A parità di minuto conta la posizione. La durata esatta resta ignota. Il pannello mostra una sola acquisizione alla volta, senza interrogare la porta. La demo rappresenta due episodi simulati.
- **Osservazioni OptoBerry** mostra al massimo 80 intervalli nelle ultime 24 ore, aggiornati ogni 30 secondi. Gli orari sono quelli delle letture nel fuso del browser. Un campione errato, un salto all’indietro o più di 45 secondi fra controlli interrompono la continuità. L’intervallo di durata usa le letture positive e i controlli esterni solo se gli estremi sono noti. Più variazioni di memoria possono segnalare episodi diversi. La scomparsa di un bit non dimostra una riparazione.

SQLite conserva anche i tratti di letture identiche, con dati grezzi, sequenze, qualità, estremi e ultimo riferimento orario disponibile all’inizio del tratto. L’archivio mostra gli ultimi 80 tratti. Le nuove tabelle sopravvivono alla pulizia dei campioni ordinari. Il [backup storico v4](backup.md) conserva anche questi tratti e le cronistorie già registrate. Nessuna importazione automatica delle vecchie registrazioni.

### Lettura automatica della memoria

Con il monitor WO1C abilitato in sola lettura e la revisione verificata, il lettore usa le pause tra le altre acquisizioni per interrogare A801, una posizione alla volta. Dopo la prima scansione controlla le quattro posizioni più recenti dopo 30 secondi e tutte e 30 dopo cinque minuti. Una variazione delle prime righe, dei bit o di 0710 anticipa la scansione completa. Sono tempi di attesa obiettivo. La durata della scansione e l’occupazione della porta si aggiungono a questi tempi.

Prima di accettare una lista il lettore ricontrolla l’ultima posizione e le prime quattro. Conserva le acquisizioni cambiate. Le scansioni instabili o interrotte prima della chiusura ordinata restano separate nel backup come dati parziali, esclusi dagli episodi. In caso di errore seriale la sessione si risincronizza e A801 resta sospeso per un’ora nello stesso processo. Rotazioni ambigue e letture instabili sono segnalate nel registro del servizio. Una memoria sovrascritta prima della lettura, eventi indistinguibili o un’interruzione di alimentazione possono lasciare lacune. Il display resta il riferimento.

### Dizionario v1

Nel gruppo generale 0700 della WO1C 204D, il bit 4 del byte 5 corrisponde alla posizione 2C. Se il display conferma il messaggio sulla sonda reversibile, il manuale indica una possibile interruzione del circuito Pt500A. Il riscaldamento resta operativo e il compressore si arresta in raffreddamento. La verifica della sonda è di competenza del tecnico. Altri sottosistemi richiedono la propria tabella. Riferimenti Viessmann 6150133 GB 09/2020 pp. 83 e 88 e 5841005 DE 09/2020 p. 93.

## Home Assistant

Il profilo all aggiunge quattro entità al topic di stato esistente, sotto alert. Gli ID sono proposti da Discovery. Verifica eventuali rinominazioni.

- `binary_sensor.vitocal_alert_active` indica se è presente almeno un segnale.
- `sensor.vitocal_alert_level` indica la priorità maggiore.
- `sensor.vitocal_alert_it` contiene la descrizione italiana.
- `sensor.vitocal_alert_codes` riporta fino a 20 posizioni oppure none.

Disponibilità legata al pubblicatore, ai tre blocchi e alla ricezione entro 45 secondi. [Automazione facoltativa](../examples/alert-notification.yaml) per una notifica persistente in Home Assistant. Importala come singola automazione dopo aver verificato gli ID. Conserva l'ultima segnalazione con l'ora di notifica. Per lo stato attuale consulta il sensore. Per rimuoverla disattiva l'automazione ed elimina solo le quattro configurazioni Discovery degli avvisi con payload vuoto e retain.

Per estendere il dizionario in [alerts.py](../src/alerts.py) confronta display, variante, blocco e istanti di comparsa e cessazione. Aggiungi un test sintetico per il bit e per lo stesso bit in un altro blocco.
