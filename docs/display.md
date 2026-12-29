# Display Vitotronic

[English](display.en.md) · [Diagnostica](diagnostics.md) · [Progetto](../README.md)

**Consulta i menu della pompa di calore senza cambiare le impostazioni.** La vista è sperimentale e in sola lettura. Per confermare un avviso o verificare una modalità attiva consulta la centralina.

## Prova la demo

[Avvia la demo](../README.md#prova-la-demo) e apri [Configurazione → Display Vitotronic](http://127.0.0.1:8787/configuration#display) sullo stesso computer. I dati sono simulati.

[Schermata iniziale](../images/vitotronic-it.png) · [Su smartphone](../images/vitotronic-mobile-it.png)

## Come usare i pulsanti

Apri il menu con ☰. Usa ▲ e ▼ per scegliere una voce, OK per aprirla, ↩ per tornare indietro e ? per leggere la guida. Puoi anche toccare le voci.

![Menu della demo con Riscaldamento selezionato](../images/menu-it.png)

- **Riscaldamento** · Consulta le temperature desiderate, la curva e gli orari.
- **Acqua calda** · Controlla la temperatura impostata e gli orari di produzione e ricircolo. Una fascia indica un programma. Lo stato della pompa va verificato separatamente.
- **Impianto** · Consulta le fasce disponibili per accumulo, riscaldamento elettrico e riduzione del rumore.

## Attivazione sul Raspberry Pi

Usa il [tunnel del pannello](diagnostics.md#accesso) per aprire [il display](http://127.0.0.1:8788/configuration#display) dopo il riavvio. Se hai già la rc.4, [aggiorna prima il pannello e il lettore](upgrade.md).

Il display usa il flusso esistente. Su un’installazione con systemd, verifica il comando attuale con `systemctl cat optoberry-panel`. Se usi l’unità standard, crea un override con `sudo systemctl edit optoberry-panel` e inserisci il blocco seguente.

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/python3 -B /opt/optoberry/panel/diagnostics.py --live-display
```

Riavvia solo il pannello con `sudo systemctl restart optoberry-panel`. Per disattivare la funzione rimuovi solo il blocco aggiunto, ricarica systemd e riavvia il pannello. Tieni i rilievi locali fuori da Git.

### Avvio dai sorgenti

Avvia il pannello con `python src/diagnostics.py --live-display` e apri Configurazione → Display Vitotronic (`/configuration#display`). Per disattivarlo riavvia il pannello senza l’opzione e ricarica la pagina. Con `--demo` prevale sempre il profilo sintetico. La vista non invia comandi. Usa solo il flusso e il rilievo già caricati da Configurazione. Non richiede HA.

## Origine e validità dei dati

Il numero nella casa indica la temperatura desiderata in modalità normale. Le richieste CR1 sono separate e scadono dopo 120 s. Se il flusso manca per 16 s le misure scompaiono. Curva e fasce indicative si riferiscono all’ultimo rilievo caricato, valido per 25 ore. Ricarica la pagina per acquisire un rilievo più recente. Il confronto storico non cambia la sorgente del display. Apri la guida per fonte e ora. Verifica il programma attivo sul dispositivo.

## Programmi e stati

Da Riscaldamento, Acqua calda e Impianto scegli un giorno. Da Informazioni apri direttamente il grafico del giorno della centralina, oppure lunedì se l’ora manca. Le frecce orizzontali cambiano giorno, quelle verticali selezionano una fascia. La linea gialla indica l’ora letta da 08E0. Le righe sovrapposte non stabiliscono priorità. Non si presume un regime negli intervalli vuoti.

CR1 e ACS usano il rilievo giornaliero. Il ricircolo usa l’ultima settimana WO1C valida per 25 ore. Accumulo, elettrico e rumore mostrano solo il lunedì del riferimento datato facoltativo. Anche i punti della curva sono datati. I consensi 6015 e 7902 sono separati dalle uscite comuni 0488 e 0489. B000 e le richieste 1180 e 1185 sono codici. Le richieste e il nominale ACS attivo scadono dopo 180 s. Per gli stati non confermati consulta la centralina.

## Diagnostica e avvisi

Apri Diagnostica dal display oppure tieni premuto ? nella schermata base. Con ◀ e ▶ scorri sei pagine. ▼ passa al circuito frigorifero e da lì agli utilizzatori. Le letture possono riferirsi a istanti diversi. Un trattino indica un dato assente, scaduto o non valido. Le percentuali degli attuatori prive di riscontro sono escluse.

Avvisi usa lo stesso stato di Messaggi. I blocchi 0700, 0704 e 0708 devono essere disponibili e recenti. Il primo byte di 0710 è mostrato separatamente come ultimo codice in memoria, anche dopo il rientro. In Dettaglio scorri fino a 20 codici con ▲ e ▼. Il collegamento a Messaggi apre la cronologia in una nuova scheda del pannello. Verifica gli avvisi sulla centralina. Nessuna conferma, cancellazione o modifica è disponibile.

## Protocollo, impostazioni e guida

In Informazioni → Protocollo d’esercizio usa ▲▼ per la settimana, ◀▶ per quattro righe, OK o tocco per il dettaglio. Con ? leggi la guida della pagina. Con ↩ torni alla selezione. CW è il numero di settimana visualizzato. La data in giallo indica quando sono state osservate le righe. Non è confermato l’anno delle settimane né il significato specifico dei canali. Non vengono calcolati totali o ricostruite settimane mancanti.

In Impostazioni l'orologio usa 08E0. Con monitor WO1C in sola lettura, file facoltativo `/etc/optoberry/display-preferences.enabled` presente all'avvio del lettore e display in diretta abilitato, tre preferenze possono provenire da Optolink. Lingua (7001, un byte), unità (B200, byte 3 su 6) e nome CR1 (B280, byte 2–41 UTF-16LE) hanno scadenze indipendenti. Il lettore riprova ogni 15 minuti per campo. Dopo 30 minuti o se il valore manca, si vede il rilievo datato, se disponibile. Le barre restano descrittive. Il nome circuito può essere privato. Non è pubblicato su MQTT. La lingua del pannello resta indipendente. Nessun comando di modifica.

Con --live-display è possibile fornire il file facoltativo /etc/optoberry/display-observations.json, separato da display-reference.json. Conservarlo fuori dal repository. I dati ammessi, compreso il nome del circuito, saranno visibili a chi accede a Configurazione. Ricaricare la pagina dopo un aggiornamento. Esempio sintetico con una riga nell’ordine CW, T.in °C, T.out °C, HP1 h, HP2 h, AC h, NC h

```json
{"day":"2025-01-06","weeks":[[1,6.5,4.5,24,0,1,0]],"settings":{"language":"EN","unit":"C","contrast":"middle","control":"above","saver":"below","circuit":"HC 1"}}
```

Data ISO obbligatoria. Sono ammessi fino a 53 numeri di settimana distinti, mantenuti nell’ordine fornito. Una riga non valida esclude la tabella completa. Le preferenze si verificano separatamente. I livelli below, middle e above descrivono la posizione rispetto alla metà. Un dato assente resta indisponibile. Rimuovere il riferimento dalla configurazione locale e ricaricare per tornare alla vista senza rilievi.
