# Energia · Acqua calda sanitaria e riscaldamento

**0.5.1** · Leggi i totali insieme alla copertura. Sposta il cursore sul grafico per vedere la temperatura del bollitore e le ricariche. I vuoti indicano campioni mancanti. Apri i dettagli per esaminare le stime e i calcoli.

[English](energy.en.md) · [Diagnostica](diagnostics.md)

Apri **Energia** dalla diagnostica. Scegli 6 o 24 ore e controlla la copertura prima di confrontare i totali. **Aggiorna** richiede il riepilogo al Pi. Ogni periodo ha una cache di cinque minuti. Lasciare aperta la pagina non genera traffico periodico.

## Bilancio del compressore

Per ripartire i consumi usa la tabella del bilancio. Il grafico e le ricariche descrivono invece il comando e la valvola e possono comprendere transizioni e sbrinamenti. Non sommare le due viste.

Il metodo 1 integra per trapezi 16A4 in watt a ogni lettura della valvola 0494. Accetta estremi distanti da 1 a 15 secondi, con potenze elettriche valide. Le potenze e il comando 0480 scadono dopo 8 secondi, le temperature e 04C6 dopo 15. Scarta i vuoti e interrompe la sequenza ai salti di orologio rilevati. Ogni intervallo valido va in una sola riga.

- Con comando spento conserva il residuo elettrico. Con comando attivo e 04C6 attivo segnala un possibile sbrinamento. Il segnale da solo non prova l’inversione del ciclo.
- Per ACS (0494 a 1) o riscaldamento (0) richiede comando attivo, 04C6 a zero, mandata superiore al ritorno, assorbimento positivo e 16A0 tra oltre zero e 15 kW inclusi. La soglia è prudenziale e specifica del profilo, senza valore di limite fisico. 16A1 rimane escluso.
- Se la classe cambia tra gli estremi o gli indizi sono insufficienti, lascia il consumo non assegnato. La copertura indica quanto tempo dispone di misure elettriche valide, indipendentemente dal servizio riconosciuto.

Il rapporto usa il calore indicato e l’assorbimento del compressore negli stessi intervalli, dopo almeno 5 minuti e 0,05 kWh elettrici per servizio. Esclude il calore eventualmente sottratto durante lo sbrinamento e non misura tutti gli ausiliari. Per il COP netto servono misure indipendenti.

### MQTT opzionale

Dopo aver installato il pannello e il pubblicatore aggiornati, controllare il fuso orario del Pi. Dalla cartella del progetto, come amministratore, eseguire i comandi seguenti. Il calcolo giornaliero usa SQLite in sola lettura e un file in RAM ricostruibile. I campi facoltativi `balance` e `balance_previous` su `optoberry/v1/state` riportano oggi e ieri. Si aggiornano circa ogni minuto. I 23 campi originali restano utilizzabili anche senza timer.

```sh
install -m 644 optoberry-balance.service optoberry-balance.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now optoberry-balance.timer
python3 -B -m unittest test_energy test_balance
```

## Leggere il grafico

La linea continua mostra la temperatura massima della sonda del bollitore in ogni intervallo. La linea tratteggiata indica il valore ordinario 6000, che può differire dall’obiettivo usato durante una fascia speciale. Le bande segnalano attività di ricarica. Seleziona un punto o usa il cursore per leggere ora, minimo, massimo e obiettivo. Sono previsti 288 intervalli di 75 secondi o 5 minuti, con orari locali del browser.

Il calo di temperatura è la differenza tra la prima e l’ultima lettura in finestre consecutive di almeno 30 minuti senza ricarica osservata. Ogni interruzione azzera la finestra. Un valore negativo indica un aumento. Considera anche i prelievi, il ricircolo e la stratificazione. La sonda da sola non misura le dispersioni e non certifica l’igiene dell’acqua.

## Ricariche

Espandi una riga per vedere gli estremi osservati, il minimo, il picco di potenza e la durata con misure elettriche valide. Il filtro mostra tutte le ricariche oppure solo quelle complete tra i 60 tratti più recenti. I totali includono i tratti parziali dell’intero periodo.

- Una ricarica richiede sia la valvola 0494 in ACS sia il comando compressore 0480 attivo. Gli altri intervalli con compressore attivo sono attribuiti al circuito ambienti. La commutazione può precedere l’avvio del compressore.
- Il calcolo segue il campionamento della valvola. Usa le ultime letture disponibili entro 8 secondi per compressore e potenza, 15 per acqua e stadi, 45 per l’esterna e 90 per l’obiettivo. Una ricarica completa ha almeno due campioni attivi e un cambio di stato osservato a entrambe le estremità. Può finire senza raggiungere l’obiettivo.
- La copertura somma i tempi tra campioni validi di stato distanti al massimo 15 secondi. I salti nella sequenza temporale interrompono l’analisi del tratto. L’energia integra per trapezi la potenza 16A4 solo tra estremi validi nella stessa modalità. La durata può quindi superare il tempo con potenza misurata.
- Le medie di mandata ed esterna sono ponderate per il tempo in riscaldamento. Gli stadi 0488 e 0489 sono conteggiati insieme, senza duplicare gli intervalli simultanei. I kWh stimati del compressore escludono gli ausiliari. Per confrontare consumi complessivi o ricavare il COP occorrono ulteriori misure.

## Installazione e verifica

Usare [install-panel.sh](install-panel.sh) per installare insieme pagina, servizio e lettore dello storico. La pagina usa solo `GET /energy.json?hours=24` oppure `hours=6` tramite gli stessi ingressi protetti della diagnostica. Il processo dello storico apre SQLite in sola lettura. Nessuna richiesta aggiuntiva alla seriale e nessuna nuova dipendenza. Per provare dati sintetici avviare `python3 diagnostics.py --demo` e aprire `/energy`. Eseguire `python3 -m unittest test_energy` dalla cartella del repository.
