# WO1C · Come interpretare le letture

[English](README.en.md) · [OptoBerry](../README.md) · [Energia](../docs/energy.md)

Questi riferimenti riguardano il profilo CU401B_S, identificativo 204D, indice software 26 e Vitosoft 300 SID1 8.0.6.4. Servono per analizzare esportazioni già disponibili. Un altro firmware può cambiare indirizzi, tipi e funzioni. L’indice non abilita nuove letture.

[Dizionario e fonti](KNOWLEDGE.md)

## 0.4.2 · Letture e grafici

Il lettore usa gli intervalli liberi fra le 51 letture ordinarie. L’estensione richiede il profilo verificato, scritture disabilitate, elenco dei comandi vuoto e il file `/etc/optoberry/wo1c.enabled`. Al riavvio attendere il primo giro e le 56 fasce. Le prove temporanee devono restare disattivate. Il pannello e il pubblicatore leggono la stessa istantanea.

| Registro | Campo | Intervallo minimo indicativo |
|---|---|---|
| 160D | Temperatura esterna media | 90 s |
| 1180, 1185 | Fabbisogni CR1 e ACS al byte 2, nominale ACS attiva ai byte 4–5 di 1185 | 45 s |
| 03C1 | Codice del flussostato | 45 s |
| 01C3, B404 | Mandata primaria e refrigerante liquido | 45 s |
| B434, B40B | Surriscaldamento effettivo e nominale in K | 45 s |
| 1620, 1622, 1624, 1626, 1628 | Ore per classe di carico da 1 a 5 | 6 ore |

I byte sono numerati da zero. Le sonde usano due byte con segno in decimi, meno significativo per primo. Uno stato diverso da zero al terzo byte esclude la misura. Le richieste restano codici. Il flussostato non misura la portata e la polarità è da verificare. Le percentuali usano la somma delle cinque classi, che può differire da 0580. Nessuna correzione automatica del bilancio energetico.

In **Andamento** confrontare 0105 con 1280 e B434 con B40B, preferibilmente a compressore stabile. Anche B404 è selezionabile. Le quattro nuove serie iniziano con l’aggiornamento. I punti sono aggregati e si possono esportare in CSV. Le statistiche sulle ultime 24 ore usano 0480. Un passaggio 0→1 conta come avviamento. La media richiede anche il ritorno a zero. Dati invalidi o intervalli superiori a 20 s interrompono il ciclo. Il tempo attivo somma gli intervalli osservati con stato iniziale 1. La copertura è la quota di giornata osservata.

`python3 -B src/wo1c_plus.py` elenca le 14 configurazioni Discovery. Verificare identificativi, topic e permessi prima di pubblicarle sul broker. Il totale è 47 con le 23 entità di base, 3 sensori WO1C, 14 letture aggiuntive, 4 segnalazioni e 3 stati binari. Nel messaggio `optoberry/v1/state` ogni voce di `wo1c.extra` contiene [Unix in secondi, valore]. Scadenza di 180 s, 300 s per la media esterna e 7 ore per le classi. I grafici e le statistiche sono nel pannello. Per tornare alla versione precedente conservare la copia del lettore e del pannello, rimuovere soltanto le configurazioni create e riavviare lettore, pubblicatore e pannello. Lo schema SQLite resta invariato.

## Consultare il catalogo

Cerca l’indirizzo in [addresses.csv](addresses.csv) oppure l’identificativo evento di Vitosoft in [events.csv](events.csv). Importa le colonne come testo con separatore punto e virgola. Il simbolo | separa più riferimenti. Una risposta può contenere più campi. Un evento può dipendere da più indirizzi.

Per ottenere i nomi tecnici e le unità della propria versione, eseguire dalla radice del progetto su un XMLV locale fidato di tipo 356, indicando un file di destinazione nuovo fuori dal repository.

```sh
python wo1c/join_export.py ../export.xmlv ../catalogo-locale.csv
python wo1c/test_reference.py
```

Il programma legge solo metadati degli eventi. Conservare XMLV, log, rapporti e risultati locali in privato. Verificare che il nome locale corrisponda alla funzione attesa. Gli ID sono riferimenti del software e non vanno convertiti in esadecimale per ricavare gli indirizzi.

L’indice comprende nove programmi e 504 posizioni. Le settimane di CR1, ACS e ricircolo hanno una sola corrispondenza nel campione. Per le altre sei, candidate_addresses è una proposta e matching_bases elenca le alternative tra le nove basi. Il collegamento locale restituisce tutte le alternative. Non usare l’indice come piano di interrogazione.

## Verifica sulla regolazione

Nella prima prova in sola lettura tutte le 56 fasce del ricircolo coincidono con l’evento 7543. A compressore fermo coincidono anche le 14 coppie di 1800 e 1280 distanti al massimo 15 s. Terzo byte 00 in tutti i 66 campioni di B404, B407, B408, B434 e B40B. Verificare anche il funzionamento attivo e gli stati di sonda non validi prima di aggiungere sensori.

Gli eventi energetici esportati specificano NoConversion. Definizioni alternative di 1650 e 1670 indicano scala 0,1. Verificare periodo e unità sul display prima di usare i totali assoluti.

| Base del collegamento | Come interpretarla |
|---|---|
| candidate | Dati identici su più basi. Ipotesi CR2 9238, CR3 9270, ventilazione 93C0, accumulo freddo 93F8. Anche accumulo 92A8 e integrazione elettrica 9350 coincidono tra loro. |
| array | Tutti i 168 byte settimanali corrispondono all’XMLV. L’indice evento punta alla base. |

## Candidati da verificare su altri impianti

Per le temperature su tre byte, interpretare i primi due come intero little-endian diviso per dieci e conservare separatamente il terzo. Per validare il segno occorrono temperature negative. Non ignorare stati sonda o codici di indisponibilità. I numeri di coppie indicano campioni del log e dell’XMLV nello stesso secondo con valore coerente, non due strumenti di misura indipendenti.

| Indirizzo | Evento | Grandezza | Coppie / valori distinti |
|---|---:|---|---:|
| 1800 | 8078 | Mandata richiesta CR1, due byte in decimi di °C | 2 / 2 |
| 1280 | 11520 | Mandata richiesta CR1, byte 4 e 5 contando da zero su otto | 2 / 2 |
| 01C1 / 01C3 | 7692 / 7694 | Esterna / mandata primaria | 8 / 6 ciascuna |
| 01C5 / 01C6 | 7698 / 7700 | Mandata / ritorno del secondario | 8 / 7 e 7 / 7 |
| 01C8 / 01CB | 7706 / 7712 | Gas caldo / accumulo inerziale | 7 / 6 e 8 / 4 |
| 01CD / 01DE | 7714 / 7744 | ACS alta / aspirazione EEV1 | 8 / 8 e 7 / 6 |
| B404 | 11302 | Temperatura del refrigerante liquido | 8 / 8 |
| B407 / B408 | 11312 / 11315 | Evaporazione / condensazione | 7 / 7 e 8 / 8 |
| B409 / B40A | 11321 / 11322 | Aspirazione / gas caldo | 8 / 6 e 8 / 7 |
| B434 / B40B | 11307 / 11323 | Surriscaldamento effettivo / richiesto, differenze di temperatura | 8 / 8 e 8 / 2 |
| 06B0 / 06B2 | 7756 / 7752 | Aspirazione / condensatore EEV1, decimi di bar | 7 / 6 e 7 / 7 |
| B410 / B411 | 11351 / 11352 | Pressione di aspirazione / gas caldo, decimi di bar | 8 / 8 ciascuna |

Confrontare 1800 con 1280 in regimi diversi prima di scegliere il punto più semplice. Per stati o valori costanti, la coincidenza a zero non basta. Per A800 e A801 servono dati indicizzati e una gestione distinta dai normali sensori. Escludere questi indirizzi dal piano ciclico.

## Bilancio energetico

Per il primo compressore distinguere energia termica ambienti (1640, evento 8964), termica ACS (1650, 7350), elettrica ambienti (1660, 8966) ed elettrica ACS (1670, 7356). Nel profilo osservato il fattore 163F vale 1. La stima è intero little-endian a quattro byte × fattore / 10 in kWh. L’evento 8946 mostra 1640 anche come kW. Conservare l’intero originale e indicare la scala adottata. Confrontare con somme settimanali del display sullo stesso periodo. Gli indici JAZ non distinguono due scale con fattore comune.

Per esempio, con 12.000 e 4.000 conteggi e fattore 1 si ottengono 1.200 e 400 kWh. Il rapporto vale 3 anche usando i conteggi grezzi. Non calcolare consumi giornalieri per differenza finché la finestra del bilancio non è nota. Il bilancio giornaliero di OptoBerry integra invece 16A4 in watt.

16A0 / 16A1 sono candidati per la potenza termica degli stadi 1 / 2. 16A4 / 16A5 sono i rispettivi candidati elettrici. Non assegnare 16A1 all’ACS. Distinguere i servizi con il comando valvola e identificare le transizioni. Verificare il secondo stadio su una macchina che lo possiede.

## Programmi e provenienza

Le basi 9200, 92E0 e 9318 corrispondono rispettivamente a CR1, acqua calda e ricircolo. Ogni programma ha sette giorni di otto fasce ciascuno, numerati da 1. La corrispondenza è univoca nel campione esaminato. Verificare su ogni regolazione.

I CSV sono stati rigenerati confrontando i byte delle letture con gli eventi esportati. Per lo studio iniziale sono stati consultati anche la lista DP_CU401B_S di ViessData e il [profilo CU401B_S di Vitohome](https://github.com/SoulSolistice/esphome_vitohome/blob/56efb072ca6ee7402a68418be5c0fea93ee1bf58/example/catalogs/en/cu401b_s.yaml). Per la scala si veda la [discussione OpenV 480](https://github.com/openv/openv/issues/480). La verifica dei metadati non sostituisce la convalida su ciascuna variante.

## Seconda prova in sola lettura

Su una regolazione compatibile hanno risposto 16 indirizzi aggiuntivi. Le risposte coprono 21 campi sperimentali. Gli offset partono da zero. La prova non aggiunge entità MQTT.

| Indirizzi | Byte richiesti per indirizzo | Interpretazione da verificare |
|---|---:|---|
| 160D, 01C3 | 3 | Media esterna e mandata primaria, decimi di grado e stato separato |
| 1180, 1185 | 10 | CR1 e ACS, richiesta al byte 2, obiettivo ai byte 4 e 5 in decimi di grado. Modo ai byte 1 e 0 rispettivamente. Resa nominale ACS ai byte 6 e 7 |
| B446, 03C1, 03C3 | 1 | Uscita sbrinamento, flussostato, blocco esterno. Verificare polarità e transizioni |
| 0671 | 2 | Posizione EEV1 nel primo byte |
| 1620, 1622, 1624, 1626, 1628 | 2 | Ore delle classi di carico C1. Confrontare gli incrementi con 0580. La somma iniziale differisce dal contatore totale |
| 0582, 0502 | 4 | Tempo in secondi e conteggio della fonte primaria. Zeri da confermare |
| 0A06 | 3 | Umidità con stato 06 osservato. Escludere dalla pubblicazione |

Il primo campione a compressore fermo non dimostra la validità nei regimi attivi. Per ripetere i test sintetici eseguire python -B tests/run.py dalla radice del repository.

## Diagnostica da acquisizioni salvate

Dalla radice del repository eseguire `python -B src/wo1c_snapshot.py percorso/live.jsonl percorso/live2.jsonl`. Il risultato JSON contiene lo storico dei due obiettivi CR1 e i dati grezzi del ricircolo ACS. Nessuna comunicazione con la porta seriale. Usare file privati della stessa campagna e della stessa regolazione.

Per ogni lettura 1280 confrontare i byte 4–5 con 1800 e i byte 2–3 con i byte 4–5 di 1180. La diagnostica accetta coppie distanti al massimo 15 secondi senza riutilizzare i riferimenti. Restituisce un valore solo se i decimi coincidono e il risultato è compreso fra 0 e 100 °C esclusi, filtro prudenziale della sola anteprima. I valori sono obiettivi, non temperature misurate. Controllare orari e qualità. Le 56 fasce sono raggruppate in sette giorni solo se complete. La corrispondenza con XMLV si verifica separatamente.

## Pannello e Home Assistant · opzione sperimentale

Il lettore controlla la revisione e usa solo letture in momenti liberi. Richiede scritture disabilitate, lista vuota, /etc/optoberry/wo1c.enabled presente e validation.until assente all’avvio. Il file /run/optoberry/wo1c.json è separato dai 51 canali. Gli obiettivi sono verificati ogni 45 secondi circa e scadono dopo 120 secondi. Il pannello mostra lo scarto fra mandata misurata e richiesta per campioni entro 15 secondi. Il programma viene acquisito al primo ciclo e poi giornalmente. Si accettano solo settimane complete con età massima di 25 ore.

Il comando `python src/wo1c_discovery.py` genera sei configurazioni MQTT locali e non le pubblica. Il messaggio di stato esistente contiene il campo opzionale wo1c. Le entità richieste sono sensor.vitocal_mandata_richiesta, sensor.vitocal_ambiente_richiesto e sensor.vitocal_programma_ricircolo. Quest’ultima indica l’ora di acquisizione. Gli attributi da lun a dom contengono i byte originali (raw), le fasce indicative con codice di modalità (provisional) e gli indici dei blocchi dubbi (unresolved). Non dedurre lo stato della pompa dal programma.

In riscaldamento i due obiettivi hanno superato 17 confronti ciascuno. Un disallineamento di un decimo di grado a compressore fermo durante un cambio di obiettivo suggerisce di scartare le coppie discordi. Le fasce sono state verificate a livello di byte. Mancano ancora prove durante produzione ACS e sbrinamento.

## Ricircolo ACS · confronto con il prospetto

L’evento 7543 copre 56 registri da 0x9318 a 0x934F. Ogni giorno ha otto blocchi di tre byte. Per i primi due byte, ora = byte >> 3 e minuti = (byte & 7) × 10. C0 come fine indica 24:00. Il terzo byte identifica la modalità del programma.

Nel profilo verificato una fascia 00 C0 03 seguita da due blocchi 00 00 02 e cinque blocchi nulli corrisponde a una sola fascia abilitata per tutto il giorno nel prospetto Vitosoft. I due blocchi a durata nulla restano disponibili per verifica. Non applicare questa osservazione ad altre combinazioni senza riscontri. Leggere separatamente il comando 0490. Una fascia abilitata non dimostra che la pompa giri né che vi sia portata.

## OB-011 · MQTT

Il generatore produce sei configurazioni, tre per WO1C e tre stati binari in sola lettura. Su optoberry/v1/state, plant.pompa_cr1 rappresenta il comando 048D, plant.accumulo_sbrinamento il segnale 04C6 e plant.possibile_sbrinamento la contemporanea attivazione di 04C6 e 0480. Un dato scaduto o incerto vale null. Il comando non dimostra portata. L’indizio di sbrinamento non costituisce una diagnosi. Fonte interna, protocol.PLAN e panel.js, refreshMode.

Durante la scansione giornaliera il lettore continua i controlli incrociati. In caso di discordanza riprova dopo almeno 10 s. Su MQTT wo1c.flow_info e wo1c.room_info riportano confirmed_at (Unix), age_s e reused per ogni obiettivo. Un valore riutilizzato conserva la scadenza originale di 120 s e non genera un nuovo campione nello storico.
