# Accesso HTTPS · [English](#english)

Per un pannello privato dietro HTTPS, il gateway opzionale sostituisce la richiesta Basic del browser. Il pannello locale resta in sola lettura. La demo e l’installazione ordinaria restano invariate.

- Accedi con l’account condiviso. La sessione dura al massimo 12 ore. Su un dispositivo personale puoi scegliere **Ricordami per 7 giorni**. Ogni nome host ha una sessione separata. Il riavvio del servizio le chiude tutte.
- **Esci** revoca la sessione corrente. Le altre schede dello stesso sito tornano all’accesso.
- **Password dimenticata?** Chiedi all’amministratore di eseguire sul Raspberry, in un terminale privato, il comando indicato sotto. Inserisci il codice e conferma due volte una password unica di almeno 15 caratteri. Il codice scade dopo 10 minuti, al primo uso o quando ne viene generato un altro. Non inviarlo in chat e non salvarlo nei log.
- Dopo il cambio tutti devono rientrare. Aggiorna i gestori password e le verifiche automatiche. Dopo otto tentativi falliti in un minuto attendi un minuto. Il limite è condiviso.

## Installazione per amministratori

Debian con systemd, Python 3.11+, aiohttp, libcrypt e pannello locale sulla porta 8787. Usa un proxy HTTPS privato con accesso di rete limitato. Conserva una copia della configurazione e verifica prima l’accesso amministrativo indipendente.

1. Copia i quattro file di esecuzione (`server.py`, `login.html`, `style.css`, `access.js`) di questa cartella in `/opt/optoberry-access/` con proprietario root. Installa l’unità in `/etc/systemd/system/`. In `/etc/optoberry-access.conf` indica i nomi DNS ammessi come nell’esempio. Usa HTTPS sulla porta standard.
2. L’unità legge un solo account iniziale da `/etc/nginx/optoberry/reader` in formato utente e hash SHA512-crypt ($6$) separati da due punti. Proteggi il file. Verifica che il servizio parta prima di sostituire Basic.
3. Mantieni TLS, restrizioni di rete, icone pubbliche e limiti di frequenza. Inoltra al gateway come sotto, senza Basic aggiuntivo. Consenti POST ai moduli di accesso e, per il [recupero](../docs/backup.md), a `/recovery/` con JSON e blocchi binari da 768 KiB. Disattiva la registrazione di cookie e corpi. Verifica con `nginx -t` e ricarica. Controlla accesso, storico, flusso ed uscita. Senza sessione le pagine rimandano al login e le API rispondono 401.
4. Dopo la prima reimpostazione prevale il verificatore scrypt in `/var/lib/optoberry-access/password`. Proteggilo e includilo nei backup privati. Rimuoverlo o ripristinare Basic può riattivare la vecchia password. Prima del rientro prepara credenziali valide aggiornate. Se necessario chiudi l’accesso esterno.

## English

Optional private HTTPS access for the read-only panel. The default installation and demo stay unchanged. Sessions last up to 12 hours or 7 days with **Remember me** on a trusted device. Each hostname has a separate session. **Sign out** revokes this session. Restarting the gateway ends all sessions.

**Forgot password?** Ask the administrator to run the last command below in a private Raspberry terminal. Never log or share the code in chat. It expires after 10 minutes, one use or a new issue. Enter it with a unique password of at least 15 characters twice. This signs everyone out. Update password managers and monitoring credentials. Eight failures within a minute trigger a shared rate limit.

Use Debian with systemd, Python 3.11+, aiohttp, libcrypt and the loopback panel on port 8787. Back up the private HTTPS proxy and keep independent administrator access. Copy the four runtime files (`server.py`, `login.html`, `style.css`, `access.js`) to the root-owned directory below and install the unit under `/etc/systemd/system/`. Set allowed DNS names in `/etc/optoberry-access.conf` for standard HTTPS. Protect the single initial SHA512-crypt ($6$) username:hash record in `/etc/nginx/optoberry/reader`. Start the service before replacing Basic. Retain TLS, network restrictions, public icons and rate limits. Never log cookies or bodies. Allow sign-in form POSTs and, for [recovery](../docs/backup.en.md), JSON and 768 KiB binary POSTs under `/recovery/`. Test with `nginx -t`, reload and verify login, history, stream and logout. Anonymous pages redirect and data returns 401.

Keep the scrypt verifier at `/var/lib/optoberry-access/password` in private backups. It takes precedence after reset. Removing it or restoring Basic may reactivate an old password. Prepare updated credentials before rollback or close external access.

### /etc/optoberry-access.conf

```ini
PANEL_HOSTS="panel.example.org"
```

### systemd

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now optoberry-access
```

### Nginx · location /

```nginx
client_max_body_size 1m;
proxy_request_buffering off;
proxy_http_version 1.1;
proxy_set_header Host $host;
proxy_set_header Origin $http_origin;
proxy_set_header Authorization "";
proxy_set_header Connection "";
proxy_buffering off;
proxy_read_timeout 35s;
proxy_pass http://127.0.0.1:18878;
```

### Codice monouso · One-time code

```sh
sudo python3 -B /opt/optoberry-access/server.py issue-code
```
