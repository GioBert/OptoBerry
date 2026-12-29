# Installazione su un Raspberry Pi nuovo

**Impianto già attivo?** [Aggiornamento e rientro](upgrade.md)

[English](quickstart.en.md) · [Inizio](../README.md)

**Devi ripristinare un’installazione?** Segui la [procedura di recupero](backup.md) prima di eseguire l’installatore. L’avvio ordinario chiede i nomi di casa e impianto e genera una nuova identità privata.

## Ottieni il codice

Da un computer con Git, scarica il ramo principale e verifica sulla pagina del progetto che il commit scelto abbia superato i controlli. Esegui i comandi di installazione sul Pi dalla stessa revisione. Conserva lo SHA completo nel registro privato.

```sh
git clone --branch main --single-branch https://github.com/GioBert/OptoBerry.git
cd OptoBerry
git rev-parse HEAD
```

## 1. Verifica l’hardware

Usa Debian 12 o Linux compatibile con systemd, Python 3.11+, un solo adattatore USB CH340 (1a86:7523) e WO1C 204D. Controlla che l’adattatore corrisponda al percorso sotto. Il profilo esteso richiede la revisione 204d041a0000044e. Altri cavi o regolazioni richiedono prove separate. Ferma eventuali lettori concorrenti. Mantieni le scritture disabilitate. Per un sistema già installato consulta la [guida operativa](operations.md).

Su un Pi nuovo, dalla cartella estratta, esegui i comandi seguenti. L’installatore usa apt, crea un utente di servizio, esegue i test e avvia l’acquisizione. Attendi almeno cinque minuti per i canali più lenti.

```sh
ls -l /dev/serial/by-id/usb-1a86_USB_Serial-if00-port0
sudo bash scripts/install.sh
sudo systemctl status optoberry
sudo python3 -B /opt/optoberry/current/optoberry.py status
```

## 2. Apri il pannello

Controlla i 51 canali. In caso di errore consulta localmente `sudo journalctl -u optoberry -n 25`. Verifica cavo, identificativo e spazio libero. Esegui la prima riga sul Pi. La seconda va eseguita sul computer sostituendo utente e host SSH.

```sh
sudo sh scripts/install-panel.sh
ssh -N -L 127.0.0.1:8788:127.0.0.1:8787 user@host
```

Apri [Impianto](http://127.0.0.1:8788/#plant) mentre il tunnel è attivo. Il pannello locale non ha autenticazione. Ctrl+C chiude il tunnel.

Per modificare i nomi e gestire le copie dal browser, configura il [gateway HTTPS privato](../gateway/README.md) e il [servizio di recupero](backup.md). Il solo tunnel consente di consultare il pannello.

## 3. Letture aggiuntive facoltative

Dopo la verifica della revisione e della sola lettura, il primo comando abilita orari e canali aggiuntivi. Il secondo abilita le acquisizioni di configurazione. Ometti la funzione che non ti serve. Il riavvio interrompe brevemente i campioni. La configurazione sarà completa al termine dell’acquisizione.

```sh
sudo touch /etc/optoberry/wo1c.enabled
sudo touch /etc/optoberry/survey.enabled
sudo systemctl restart optoberry
```

Per tornare indietro su questa nuova installazione rinomina solo i file di abilitazione appena creati e riavvia il lettore. Vedi [WO1C](../wo1c/README.md) ed [Energia](energy.md) per il timer del bilancio facoltativo.

## 4. MQTT e Home Assistant facoltativi

Un impianto per broker. Usa TLS sulla porta 8883, utente optoberry, autorizzato a pubblicare solo stato e disponibilità. Prepara tre file privati fuori dai sorgenti. Copia [l’esempio](../examples/mqtt.env.example) in ~/mqtt.env indicando il nome DNS del broker, salva il certificato della CA in ~/mqtt.crt e la sola password in ~/mqtt.pass senza ritorno a capo finale. Proteggi i file con permessi 600. Procedi solo su una nuova configurazione.

```sh
sudo apt-get install python3-venv
sudo python3 -m venv /opt/optoberry/mqtt-venv
sudo /opt/optoberry/mqtt-venv/bin/pip install paho-mqtt==2.1.0
sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin optoberry-mqtt
sudo install -m 600 ~/mqtt.env ~/mqtt.crt ~/mqtt.pass /etc/optoberry/
python3 -B src/mqtt_examples.py channels > ~/channels.json
sudo install -m 644 ~/channels.json /etc/optoberry/
sudo install -m 644 systemd/optoberry-mqtt.service /etc/systemd/system/
sudo mkdir -p /etc/systemd/system/optoberry-mqtt.service.d
printf '%s\n' '[Service]' 'ExecStart=' 'ExecStart=/opt/optoberry/mqtt-venv/bin/python -B /opt/optoberry/current/publisher.py' | sudo tee /etc/systemd/system/optoberry-mqtt.service.d/python.conf
sudo systemctl daemon-reload
sudo systemctl enable --now optoberry-mqtt
sudo systemctl status optoberry-mqtt
python3 -B src/mqtt_examples.py base > ~/discovery-base.json
python3 -B src/mqtt_examples.py all > ~/discovery-all.json
```

Scegli **un solo** JSON. Base offre 23 sensori. All ne offre 47 con l’estensione WO1C. Il generatore funziona offline. Verifica che in Home Assistant MQTT Discovery sia attivo con prefisso homeassistant. Controlla gli ID prima di pubblicare. Da un client MQTT separato e autorizzato pubblica ogni valore come JSON sul topic indicato dalla relativa chiave, con retain e QoS 1. Non inviare il file intero a un unico topic. Lo stato su optoberry/v1/state è transitorio. La disponibilità su optoberry/v1/availability è persistente. Verifica letture e orari. Per il rientro ferma e disabilita optoberry-mqtt e invia un messaggio vuoto con retain solo ai topic Discovery creati da te.

## Segnali dell’impianto

Il profilo completo aggiunge tre sensori binari in sola lettura rispetto alla rc.4. Il profilo di base resta invariato.

| Nome | Cosa indica |
|---|---|
| Comando pompa CR1 | La regolazione richiede la pompa del circuito di riscaldamento. La portata non è misurata. |
| Accumulo sbrinamento | La regolazione segnala l’uso dell’accumulo per lo sbrinamento. |
| Possibile sbrinamento | Il segnale dell’accumulo e il compressore risultano attivi insieme. Verifica sul display prima di trarre conclusioni. |

Se un dato necessario manca o è scaduto, lo stato è indisponibile. Un obiettivo di temperatura può mantenere l’ultima conferma per un massimo di 120 secondi. Controlla l’età e il riuso negli attributi.

<details>
<summary>Aggiornamento da 44 a 47 entità</summary>

Conserva i messaggi Discovery precedenti. Genera il profilo completo con il comando precedente e confronta i topic e gli identificativi. Aggiorna i due obiettivi e aggiungi i tre nuovi topic binari solo dopo aver aggiornato il pubblicatore. Se sono già presenti, verifica gli identificativi prima di sostituirli. Per tornare indietro ripristina i messaggi modificati e ritira solo i topic appena aggiunti. Consulta i [dettagli MQTT](../wo1c/README.md#ob-011--mqtt).

</details>
