# Contribuire · Contributing

Esegui i comandi dalla radice del progetto. I moduli sono in `src/`, il pannello in `panel/`, le prove in `tests/` e `wo1c/`, le unità in `systemd/`.

Run commands from the project root. Find modules in `src/`, web assets in `panel/`, tests in `tests/` and `wo1c/`, and units in `systemd/`.

Descrivi modello, revisione, comportamento atteso e osservato. Usa dati sintetici. Evita numeri di serie, credenziali, indirizzi di rete, esportazioni e foto dell’impianto. Per una modifica concettuale aggiorna prima [le decisioni](../docs/principi.md) e la versione inglese. Aggiungi un test di regressione e aggiorna le guide. Mantieni la sola lettura come impostazione iniziale.

Describe the model, revision, expected and actual behaviour. Supply synthetic examples only. Keep serial numbers, credentials, network details, exports and installation photos private. Record conceptual changes in both [decision logs](../docs/principles.en.md) first. Add regression tests and update both language versions. Preserve read-only defaults.

## Test locali · Local tests

Python 3.11+, aiohttp 3.x, Node.js 20+.

```sh
python3 -B tests/run.py
python3 -B wo1c/test_reference.py
node tests/test_configuration.cjs
node ci/test_schedule.cjs
for script in panel/*.js; do node --check "$script"; done
```

## Debian 12 · Docker

Solo nel contenitore temporaneo. Le unità sono verificate con systemd-analyze, le chiamate a systemctl sono simulate. Il test usa un broker TLS locale con dati inventati e controlla i modelli Jinja. Richiede accesso ai pacchetti Debian e PyPI. Eseguire solo codice già esaminato.

Use a disposable container only. systemd-analyze checks units and systemctl calls are simulated. The test uses a loopback TLS broker, synthetic data and Jinja templates. Debian packages and PyPI must be reachable. Run reviewed code only.

```sh
docker build -t optoberry-test - < ci/Dockerfile
docker run --rm -v "$PWD:/src:ro" -w /src optoberry-test bash ci/debian.sh
```

Verificare anche la demo su desktop e telefono, lingue, tastiera, dati assenti, periodi e orari. Non inviare modifiche alla centralina per una prova.

Also check the demo on desktop and phone, language switching, keyboard access, missing readings, time ranges and schedules. Never send controller changes as a test.
