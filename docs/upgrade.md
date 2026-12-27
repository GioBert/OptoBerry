# Aggiornare dalla 0.5.1-rc.4 alla 0.5.2-rc.1

[English](upgrade.en.md) · [Gestione](operations.md)

Questa procedura riguarda l’installazione standard con lettore e pannello attivi e MQTT facoltativo. Per un [nuovo Raspberry](quickstart.md) usa l’installatore. Su sistemi personalizzati confronta prima percorsi, utenti e unità con quelli del pacchetto. Non rieseguire `scripts/install.sh` sulla rc.4.

## Prima di fermare i servizi

Prevedi una breve pausa nelle letture. Chiudi il pannello e verifica che non ci siano comandi in sospeso. Mantieni disabilitate le scritture. Annota i servizi attivi, salva i messaggi Discovery correnti e verifica lo spazio per la copia dei dati. Se usi il timer del bilancio, sospendilo e attendi la fine del calcolo. Esegui i blocchi dalla radice della candidata nella stessa sessione Bash di amministrazione. Interrompi la procedura al primo errore. Non riutilizzare una cartella di backup esistente.


```bash
set -e
base=/opt/optoberry
backup=/root/optoberry-before-052rc1
test "$(readlink "$base/current")" = 0.5.1
test ! -e "$base/0.5.2"
python3 -B tests/run.py
python3 -B wo1c/test_reference.py
mkdir -m 700 "$backup"
install -d -m 755 "$base/0.5.2"
install -m 644 src/*.py src/catalog.json systemd/optoberry*.service "$base/0.5.2/"
```

## Copia e aggiornamento

Ferma prima MQTT se attivo con `systemctl stop optoberry-mqtt`. Attendi la chiusura delle connessioni allo storico. La copia contiene dati privati e credenziali. Conservala solo sul sistema protetto. L’installatore del pannello aggiorna anche le unità dello storico e avvia il pannello.


```bash
systemctl stop optoberry-panel.service optoberry-history.socket
systemctl stop optoberry.service
cp -a /etc/optoberry "$backup/config"
cp -a /var/lib/optoberry "$backup/data"
cp -a "$base/panel" "$backup/panel"
mkdir "$backup/units"
cp -a /etc/systemd/system/optoberry* "$backup/units/"
ln -sfn 0.5.2 "$base/current"
systemctl start optoberry.service
sh scripts/install-panel.sh
systemctl is-active optoberry.service optoberry-panel.service optoberry-history.socket
```

## Verifica e Home Assistant

[Controlla](operations.md) i 51 canali e i loro orari. Attendi almeno cinque minuti per quelli lenti. Prova il pannello dal tunnel. Il [display](display.md) richiede un’attivazione separata. Il pannello indica 0.5.2 anche nella candidata. Conserva tag e checksum per identificare la build.

Riavvia MQTT solo se era attivo con `systemctl start optoberry-mqtt`. Verifica la ricezione prima di [aggiornare Discovery](quickstart.md#segnali-dellimpianto). Il profilo base resta a 23. Nel completo mantieni gli ID, aggiorna gli attributi di mandata richiesta e ambiente richiesto e aggiungi i tre sensori binari se assenti. Verifica le 47 entità e riattiva il timer se lo avevi sospeso.

## Ripristino

Per disattivare solo il display segui la [guida](display.md). Per tornare alla rc.4 ferma di nuovo i servizi facoltativi attivi come sopra. Usa il backup completo verificato. Se la sessione si è chiusa, reimposta solo le variabili `base` e `backup` del primo blocco. Rimuovi solo eventuali override aggiunti dopo la copia. Mantieni il database corrente se compatibile. Se devi recuperarlo, conserva prima i dati più recenti separatamente e ripristina la copia a servizi fermi. I campioni successivi al backup non saranno presenti nella copia.


```bash
set -e
test -f "$backup/panel/diagnostics.py"
test -f "$base/0.5.1/optoberry.py"
test ! -e "$base/panel-withdrawn-052rc1"
systemctl stop optoberry-panel.service optoberry-history.socket
systemctl stop optoberry.service
mv "$base/panel" "$base/panel-withdrawn-052rc1"
cp -a "$backup/panel" "$base/panel"
cp -a "$backup/units/." /etc/systemd/system/
ln -sfn 0.5.1 "$base/current"
systemctl daemon-reload
systemctl start optoberry.service optoberry-history.socket optoberry-panel.service
systemctl is-active optoberry.service optoberry-panel.service optoberry-history.socket
```

Il ripristino include display.js e display.css della rc.4. Ripristina la configurazione precedente se modificata, prima di riavviare i servizi interessati. Riattiva solo i servizi opzionali precedenti. Ripristina i messaggi Discovery salvati e ritira solo i topic aggiunti. Ricontrolla canali ed entità.
