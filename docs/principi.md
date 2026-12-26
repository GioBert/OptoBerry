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
