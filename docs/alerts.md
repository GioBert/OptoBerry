# Messaggi e avvisi

[English](alerts.en.md) · [Installazione](quickstart.md)

Un avviso compare sotto il menu, anche su Energia e Configurazione. Il numero accanto a Messaggi conta i segnali attivi. Apri **Messaggi** per vedere anche quelli cessati. Il pulsante **Segna come letto** salva un segno nel browser per quell'episodio. Rimane visibile ogni avviso attivo. La centralina si gestisce dal suo display.

| Livello | Significato |
|---|---|
| info | Nessun segnale rilevato nei tre blocchi aggiornati |
| attention | Segnale da identificare sul display |
| warning | Avvertimento riconosciuto, ad esempio sbrinamento interrotto |
| lockout | Riservato ai blocchi documentati. Ancora nessuna associazione verificata |

Dati assenti o scaduti producono uno stato indeterminato. Controlla la centralina anche se il pannello non mostra avvisi. I messaggi brevi possono sfuggire al campionamento.

## Interpretazione e limiti

Sul profilo WO1C 204D abbiamo confrontato AA sul display con il bit 2 del byte 21 di 0700, contando da zero. La chiave 0700-AA rappresenta quel segnale. Per gli altri bit il suffisso esadecimale indica soltanto la posizione numerica nel blocco. Non trasferire il significato fra 0700, 0704 e 0708. Il registro 0710 contiene l'ultimo codice memorizzato. Il solo storico non genera un avviso.

La cronologia usa i campioni SQLite, con letture nominali ogni 30 secondi e aggiornamento della vista ogni 30 secondi. Mostra fino a 80 episodi delle ultime 24 ore. Gli orari seguono il browser. Un intervallo oltre 70 secondi interrompe la ricostruzione. ≥ indica una durata minima. Per AA si cerca anche un arresto osservato seguito, dopo la cessazione, da due campioni di marcia entro 15 secondi con assorbimento positivo recente. La ripartenza non certifica l'esito dello sbrinamento successivo. Lo stato istantaneo e la cronologia possono aggiornarsi in momenti diversi.

## Home Assistant

Il profilo all aggiunge quattro entità al topic di stato esistente, sotto alert. Gli ID sono proposti da Discovery. Verifica eventuali rinominazioni.

- `binary_sensor.vitocal_alert_active` indica se è presente almeno un segnale.
- `sensor.vitocal_alert_level` indica la priorità maggiore.
- `sensor.vitocal_alert_it` contiene la descrizione italiana.
- `sensor.vitocal_alert_codes` riporta fino a 20 posizioni oppure none.

Disponibilità legata al pubblicatore, ai tre blocchi e alla ricezione entro 45 secondi. [Automazione facoltativa](../examples/alert-notification.yaml) per una notifica persistente in Home Assistant. Importala come singola automazione dopo aver verificato gli ID. Conserva l'ultima segnalazione con l'ora di notifica. Per lo stato attuale consulta il sensore. Per rimuoverla disattiva l'automazione ed elimina solo le quattro configurazioni Discovery degli avvisi con payload vuoto e retain.

Per estendere il dizionario in [alerts.py](../src/alerts.py) confronta display, variante, blocco e istanti di comparsa e cessazione. Aggiungi un test sintetico per il bit e per lo stesso bit in un altro blocco.
