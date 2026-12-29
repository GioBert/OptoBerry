# Principi di OptoBerry e registro delle decisioni

OptoBerry fa da ponte fra l’impianto idraulico e la casa domotica. Chi abita la casa deve capire cosa succede e chi fa diagnosi deve poter risalire al dato originale. Questa guida si applica al pannello, ai dati, a MQTT, a Home Assistant, agli esempi e alla documentazione.

## Prima la decisione, poi il codice

Prima di cambiare il significato di un dato, la struttura della navigazione, una regola di calcolo o il comportamento di un’integrazione, aggiungere una voce al registro qui sotto. Consultare prima la decisione vigente. Una correzione che ne ripristina il comportamento richiede una prova di regressione, senza una nuova decisione.

Ogni voce indica ID, data, stato, problema e destinatario, scelta e motivazione, alternativa scartata, conseguenze e limiti, fonti, eventuale decisione superata, esempi e verifiche attese. Indicare cosa cambia per utenti, automazioni, storico e traduzioni. Segnalare le questioni aperte e distinguere i requisiti approvati dalle proposte.

Dopo la decisione preparare esempi sintetici e prove, quindi implementare in anteprima. Confrontare i risultati con i criteri registrati, verificare gli impatti e aggiornare le guide in italiano e inglese. Annotare separatamente versione, esito effettivo e possibilità di ripristino. Conservare le decisioni superate e collegarle alle successive. Una preview non autorizza il rilascio.

## OB-001 · 26 dicembre 2026 · Principio adottato

La doppia scelta fra Sinottico e Sintesi obbliga chi entra a conoscere già lo strumento. Impianto avrà un solo punto di ingresso. Prima lo stato e i valori utili, poi una spiegazione di poche parole sul componente selezionato, infine lo schema completo e la provenienza tecnica su richiesta. Si supera la doppia vista come impostazione predefinita della 0.4.2. La sua descrizione resta valida per quella versione.

| Pagina | Prima domanda | Approfondimento |
|---|---|---|
| Impianto | Dove va il calore? | Schema, componenti, sensori e registri |
| Andamento | Come è cambiato? | Serie, intervalli mancanti ed esportazione |
| Messaggi | Cosa devo controllare? | Origine, codice e cronologia |
| Energia | Quanta elettricità usa e per cosa? | Ricariche, copertura e metodo |
| Configurazione | Cosa è impostato e cosa è cambiato? | Confronti, orari e parametri |
| Sistema | I dati sono aggiornati? | Servizi e diagnostica |

Usare parole comuni e unità esplicite. Distinguere obiettivo da misura, potenza in kW da energia in kWh, stima da misura e comando da conferma fisica. Mostrare subito gli avvisi che cambiano l’interpretazione. Un dato assente o scaduto non vale zero. Conservare nei dettagli codici, scala, qualità, ora e fonte quando disponibili. Non dedurre la portata da un relè. Non pubblicare un significato incerto come fatto. Mantenere compatibili gli ID MQTT e HA e documentare prima qualsiasi migrazione. Interfaccia consultiva, simulazione riconoscibile e separata dalla produzione.

Prova attesa su desktop e telefono, in italiano e inglese. Si deve riconoscere una richiesta di riscaldamento e distinguere l’obiettivo dalla temperatura letta senza aprire schede. Si deve raggiungere il registro dal componente, usare la tastiera e riconoscere una perdita di comunicazione. Nessuna informazione essenziale dipende solo dal colore.

Fonte della scelta · riscontro dell’utente sulla preview 0.5.0 e richiesta di documentare i criteri per l’intero progetto.

## OB-002 · 26 dicembre 2026 · Adottata nella 0.5.0

Energia e Configurazione applicano OB-001. Una tabella di registri come primo contenuto richiederebbe competenze tecniche. Mostrare invece i totali con periodo e copertura, poi i dettagli di calcolo. Separare le temperature desiderate dagli orari e dal confronto con una lettura esplicitamente scelta. Mostrare solo dati simulati nella preview. Nessuna variazione al protocollo, agli ID o alle serie storiche.

Criteri di prova · cambiare da 24 a 6 ore aggiorna totali e grafico dello stesso esempio. Una lacuna resta visibile. Il cursore mostra temperatura e ricarica. Cambiare riferimento aggiorna differenze e archivio. I filtri e le esportazioni restano consultivi. Tutte le sei sezioni condividono lingua e firma. Verificare anche la resa a 320 px e il cambio d’anno.

Fonti · richiesta dell’utente, simulatore energetico e catalogo generico di OptoBerry. Resta aperta la valutazione prima della distribuzione.

## OB-003 · 26 dicembre 2026 · Integrazione distribuita nella 0.5.0

Applicare OB-002 ai dati reali mantenendo separati stato corrente, archivio e stime. Le acquisizioni di configurazione contengono i programmi di riscaldamento e acqua calda. Il ricircolo proviene dall’ultima settimana valida del lettore e deve avere data propria. Associarlo alle vecchie acquisizioni falserebbe il confronto. Esporre i codici incerti nei dettagli. Non dedurre allarmi attivi da uno storico. Conservare indirizzi web, esportazioni, cronologia, servizi di acquisizione e identificativi HA.

Confrontare con eventi, settings.json e bilanci su 6 e 24 ore. Verificare assenze, vecchie letture, lingue, tastiera, telefono, desktop, servizi e ritorno alla versione precedente se necessario. Fonte · richiesta di integrazione dopo valutazione della preview e verifica delle fonti del pannello.

## OB-004 · 26 dicembre 2026

Scarto di riscaldamento. Durante una ricarica il confronto della mandata con il riferimento del pavimento è fuorviante. Mostrare lo scarto solo durante riscaldamento probabile, con campioni allineati entro 15 secondi. Mantenere il dato originale nei dettagli e nel flusso MQTT. Verificare che il riepilogo ometta lo scarto durante ricarica, attesa, sbrinamento e perdita dati.

## OB-005 · 0.5.1 · Candidata alla revisione

Un programma indica quando la regolazione consente il ricircolo. Il comando 0490 resta separato. Per WO1C 204D, il confronto fra evento 7543 e prospetti ha mostrato una sola fascia quando gli otto blocchi sono 00C003, due 000002 e cinque 000000. Riconoscere solo questa sequenza completa. Conservare tutti i byte, mantenere il dubbio per ogni altra combinazione non riconosciuta e spiegare la distinzione nelle due lingue. Evita di trattare globalmente 000002 come vuoto. Provare sequenza esatta, mutazioni, dati incompleti, orari ordinari e parità fra pagine e MQTT. Per il caso riconosciuto gli indici 2 e 3 escono da unresolved. Nessun cambio a ID, dati storici o scritture.

La prima distribuzione usa un solo impianto per broker, Discovery generato offline e installazione iniziale in sola lettura. Verificare su sistema pulito, simulare i sensori e mantenere il materiale domestico fuori dal pacchetto. Il rilascio richiede la revisione del proprietario.

## OB-006 · Avvisi · 26 dicembre 2026 · Approvata per sviluppo

Chi abita la casa deve vedere una segnalazione anche fuori da Messaggi. Banner breve, dettaglio espandibile, cronologia 24 ore e sensori MQTT aggiuntivi condividono la stessa interpretazione. Distinguere informazione, attenzione, avvertimento e blocco documentato. Fonte per AA sul profilo 204D: display WO1C e confronto con blocco impianto e storico. Evitare di trasformare uno storico in guasto attivo o uno zero in riparazione. Conferma manuale e ripristino richiedono prove separate. Conservare gli ID esistenti. Provare AA, coesistenza, codici ignoti, interruzioni, scadenza, traduzioni e accessibilità su telefono e desktop.

## OB-007 · Regolazione Vitotronic · 26 dicembre 2026 · Anteprima

Per chi legge il display, affiancare ai registri una vista bilingue con le sezioni della WO1C (5817955 IT, 11/2023, pp. 26–34, 39–43, 87–94). Conservare la vista precedente e la stessa acquisizione. Separare dati giornalieri, ricircolo indipendente e riscontri facoltativi del display. Una curva ricostruita dalla sola pendenza sarebbe fuorviante. Usare punti osservati e datati, mai una simulazione del regolatore. Nessun comando, variazione MQTT o modifica dello storico. Provare cambio lingua e lettura, dati assenti, fasce sovrapposte, archivio tecnico e telefono. L’ordine dei giorni e le fasi non osservate restano da verificare.

## OB-008 · 26 dicembre 2026 · Stato delle misure

Per evitare che la perdita di una misura sposti i comandi sotto il puntatore, mantenere la qualità dei dati nello spazio di In diretta. Al tocco mostrare conteggio, ora e misure assenti o scadute. Distinguere indisponibilità degli avvisi e allarmi attivi, che conservano il banner OB-006. Evitare sia una riga variabile sia una sovrapposizione automatica. Verificare coordinate stabili durante perdita, scadenza e recupero, tastiera, telefono, IT/EN e AA. Nessuna modifica alle soglie, a MQTT, allo storico o al lettore.

## OB-009 · Display Vitotronic · Fase 3, anteprima

Chi consulta la regolazione può esplorare i percorsi familiari della WO1C nella demo di Configurazione. Una finestra con righe tattili e tastiera locale conserva la posizione di ritorno e permette di distinguere nominali, stati e orari. La replica grafica esatta e il comando remoto sono fuori ambito. Dati sintetici espliciti, fonte su richiesta e indicazione delle voci incomplete secondo OB-001. Nessun effetto su lettore, storico, identificativi o MQTT. Verificare tasti, tocco, fasce, isolamento dalla produzione, ritorno e IT/EN su desktop e telefono. L’integrazione live richiede la fase 4. Riferimento funzionale WO1C, guida utente 5817955, menu di base e ampliato.

## OB-010 · Condivisione delle conoscenze tecniche

Pubblicare tutte le conoscenze tecniche redistribuibili, inclusi dizionari, indirizzi, registri, conversioni, tabelle, risultati riproducibili e limiti. Separare le osservazioni dalle ipotesi e spiegare le ambiguità. Per ogni esclusione tecnica documentare il motivo e, quando possibile, offrire uno strumento per ricostruire localmente i dati.

Citare i progetti di riferimento e indicare per i manuali produttore, titolo, codice, edizione e pagine disponibili, privilegiando il sito del costruttore. Verificare provenienza e diritti prima di distribuire testi, dati o codice altrui. La citazione da sola non è un permesso.

Tenere fuori da Git e dai pacchetti pubblici dati personali, informazioni domestiche, registrazioni grezze, esportazioni, credenziali, fotografie o immagini dell’impianto e dei dispositivi dell’utente, copie e scansioni della documentazione dei costruttori. Usare soltanto illustrazioni proprie e schermate con dati sintetici. Verificare ogni file, i metadati e l’archivio finale prima della revisione con il proprietario.

## OB-012 · rc.4 · Collegamento al progetto

Chi consulta il pannello può raggiungere guide e aggiornamenti selezionando simbolo o nome OptoBerry. Il collegamento testuale nel piè di pagina resta disponibile dove presente. Il logo apre la repository in una scheda separata senza trasmettere il referrer. Nessuna risorsa remota è necessaria al caricamento. Verificare destinazione, tastiera, etichetta IT/EN e layout mobile su tutte le pagine. Nessun effetto su letture, storico o automazioni.

## OB-011 · 26 dicembre 2026 · Continuità MQTT

Per chi usa Home Assistant, alternare le letture WO1C con la scansione giornaliera nei tempi liberi del lettore, senza cambiare indirizzi o comandi. Riprovare presto le coppie discordanti. Conservare per ciascun obiettivo MQTT l’ultima conferma con istante originale per massimo 120 s. Indicare età e riuso. Non prolungare la scadenza per coprire un’interruzione. Nessuna riscrittura dello storico. Esportare tre stati binari in sola lettura dal piano P300 e dalla logica del pannello. 048D indica il comando CR1, la portata resta ignota. 04C6 riguarda l’accumulo. Con 0480 attivo indica solo possibile sbrinamento. Nomi italiani per HA, interfaccia invariata. Provare dati scaduti, parziali, scansione concorrente, Discovery, ripristino e continuità reale.

## OB-013 · 27 dicembre 2026 · Una sola base di codice · Approvata

Produzione e GitHub devono derivare dalla stessa base versionata. Due copie mantenute a mano rischiano di perdere correzioni e rendono difficile riprodurre i risultati. La versione installata può precedere o seguire quella pubblicata se è identificabile dal commit e dalle modifiche ancora da integrare. Una correzione urgente va riportata nella base comune con un test.

Le differenze fra impianti si gestiscono con configurazioni e profili, per esempio abilitando un profilo MQTT. Si condividono funzionalità, esempi sintetici, test e guide IT/EN. Restano separati configurazioni reali, segreti, dati personali, acquisizioni, foto, documenti dei costruttori e ricerca riservata. Per le conoscenze pubblicabili vale OB-010.

Durante il riallineamento completare e documentare gli interventi in corso prima di integrarli per funzione. Conservare le modifiche concorrenti e verificare installazione, letture, storico, pannello e automazioni interessate. Registrare versione, esiti e ripristino. La decisione riguarda lo sviluppo e non modifica da sola il funzionamento dell’impianto. Riferimenti · revisione della rc.4 e decisione del manutentore. La versione successiva resta da scegliere.

## OB-009 · Display Vitotronic · Fase 4

Abilitare su richiesta una vista di sola lettura in Configurazione. Usare il flusso esistente per misure, nominali e richieste confermate e l’ultima acquisizione giornaliera per curva e fasce. Evitare carico seriale, confusione fra demo e realtà e indicazioni di stato prive di riscontro. Verificare scadenze per campo, perdita e ripresa del flusso, isolamento della demo, navigazione senza comandi e disattivazione senza cambiare il lettore.

### OB-009 · Fase 5 · Programmi e stati

Due percorsi in sola lettura per gli orari, selettore del giorno e consultazione diretta da Informazioni. Distinguere le fasce sovrapposte, il giorno dell’orologio della macchina e i riferimenti datati. Non estendere il lunedì agli altri giorni. Separare consensi, uscite e richieste senza interpretare codici incerti come regimi. Provare sette giorni, dati parziali, scadenze, sovrapposizioni e navigazione senza richieste aggiuntive.

### OB-009 · Fase 6 · Diagnostica e avvisi

Consultare generatori, utilizzatori e circuito frigorifero dalle misure già disponibili. Mostrare le segnalazioni di OB-006 anche nel display e distinguere il primo byte della memoria 0710 dai bit correnti. Evitare attribuzioni non provate, nuove interrogazioni, conferme e ripristini. Provare AA attivo e rientrato, dati scaduti, altri codici, compressore acceso e spento, fonti e ritorno.

### OB-009 · Fase 7 · Protocollo, impostazioni e guida

Rendere consultabile un rilievo facoltativo datato del protocollo e delle preferenze della centralina. Non ricostruire settimane dai contatori né attribuire un anno o un regime ai valori osservati. Leggere solo ora e data dal flusso. Usare guide contestuali, senza editor, ripristini o interventi sul dispositivo. Verificare navigazione, dati mancanti, isolamento dai dati locali, orologio scaduto, lingue e assenza di comandi.

## OB-014 · WO1C

Campagna WO1C facoltativa per confrontare fase del compressore e uscita di sbrinamento. Un solo lettore, revisione verificata, scritture disabilitate, priorità alle letture ordinarie. La coincidenza dei segnali non dimostra l'esito del ciclo. Verificare scadenza, limiti e interruzioni con dati sintetici. Nessuna entità o automazione aggiuntiva.

## OB-015 · 28 dicembre 2026 · Perimetro attuale e qualità dei dati

**Approvata per la fase corrente.** OptoBerry comunica con i sistemi Viessmann. La priorità è rendere letture e scritture affidabili, efficienti e verificabili. Per utenti e integratori conta potersi fidare di ogni dato e dell’esito di ogni comando. Il numero di registri, entità e funzioni non è un criterio di successo.

- **Lettura.** Documentare sorgente, modello e revisione verificati, unità, scala, istante e validità. Distinguere misure, valori impostati, comandi, stati confermati e stime. Se un dato manca, è scaduto o non è convalidato, segnalarlo. Una richiesta alla pompa non prova la portata. Mantenere le ipotesi di decodifica nelle prove tecniche.
- **Scrittura.** Conservare la sola lettura predefinita. Per i comandi esplicitamente abilitati verificare compatibilità, limiti, valore iniziale e rilettura. Distinguere richiesta, conferma ed esito incerto. In caso di dubbio mantenere il blocco e non ripetere automaticamente. Questa decisione non abilita alcuna scrittura.
- **Energia.** Ammettere il bilancio dell’impianto Viessmann quando sono chiari origine, intervallo, copertura, metodo e limiti. Separare elettricità e calore. L’energia stimata del compressore non rappresenta l’intero impianto. Lasciare visibili i vuoti e le quote non attribuibili. Omettere i risultati che i dati non sostengono.
- **Confine.** OptoBerry espone dati e comandi ammessi. Analisi dei consumi di casa, fotovoltaico, batterie, tariffe, abitudini, previsioni, suggerimenti di orario e strategie automatiche spettano a sistemi esterni. Incorporarli legherebbe il ponte a scelte domestiche e ipotesi locali. I confronti indipendenti possono servire a validare una lettura senza diventare funzioni del prodotto.

**Verifiche attese.** Confrontare i dati con riferimenti indipendenti. Provare unità e scale, dati assenti o scaduti, disconnessione, rifiuto e conferma mancante con risposte simulate. Misurare tempi, traffico seriale, errori e copertura prima e dopo ogni modifica. Verificare che pannello, storico e MQTT conservino le stesse distinzioni.

Fonte · indirizzo del responsabile del progetto del 28 dicembre 2026. Integra OB-001, OB-008 e OB-011. Nessuna modifica automatica a interfaccia, traduzioni, storico o automazioni. Una futura estensione del perimetro richiede una nuova decisione documentata.

## OB-016 · 2026-12-28 · HTTPS

Accesso al pannello HTTPS per le famiglie. Per consentire compilazione automatica e uscita effettiva usiamo sessioni revocabili lato server al posto del dialogo Basic. Recupero con codice temporaneo monouso da console amministrativa, senza posta o domande personali. La reimpostazione riguarda tutti e revoca tutte le sessioni. Verificare anche scadenza, riuso, flussi aperti e ritorno indietro. Solo lettura, demo invariata.

## OB-017 · 29 dicembre 2026 · Recupero locale, candidato

Su richiesta del proprietario, dopo una perdita del disco si reinstalla il software da GitHub. La console amministrativa separa il profilo e lo storico cifrati con age, legati a un UUID privato indipendente dai nomi modificabili. Il pannello guida senza acquisire privilegi. Evitiamo immagini del disco e import web per escludere segreti, comandi e ripristini impliciti. Nessun dato ad HA, replica, localizzazione o avvio automatico in recupero. Verificare su installazione pulita nomi, separazione, migrazione, manomissione, identità estranea, ripristino esplicito senza sovrascrittura e guida IT/EN. Conservazione ordinaria invariata. Nessun rilascio.

## OB-018 · 29 dicembre 2026 · Recupero delle personalizzazioni e consultazione

Integrazione di OB-017 su richiesta del proprietario. La pulizia ordinaria perderebbe i campioni recuperati. Registrare il limite di sequenza importato e conservare separatamente i rilievi importati, consultabili dalla console privata. La finestra dei nuovi dati resta invariata. Il costo è lo spazio della copia importata da gestire alla dismissione. Per ricostruire il profilo senza riattivare integrazioni, trasferire solo opzioni dichiarative del pannello, permessi normalizzati in sola lettura e parametri MQTT inattivi. Escludere comandi systemd e segreti. Provare recupero da profilo personalizzato, riapertura, pulizia oltre sette giorni e mancata attivazione dei servizi esterni.

## Manutenzione del codice comune

GitHub è la fonte del codice comune. Identifica ogni installazione con lo SHA del codice distribuito. Annota a parte gli aggiornamenti di sola documentazione. Riporta subito nel repository le correzioni urgenti dopo test e controllo della riservatezza. Usa esempi sintetici e tieni profili e dati fuori da Git.

Descrivi gli stati con aggettivi concordati e distingui il comando dalla conferma fisica. Un dato scaduto o incerto non significa spento. Misura il costo di letture e scritture prima di ottimizzare. Verifica continuità, recupero e conservazione dello storico con prove ripetibili.
