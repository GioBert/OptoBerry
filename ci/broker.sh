#!/bin/bash
# Throwaway loopback broker and ephemeral certificate. Container only.
set -euo pipefail
test -e /.dockerenv
test "$PWD" = /src
apt-get install -y --no-install-recommends mosquitto mosquitto-clients openssl python3-venv python3-jinja2 python3-yaml
python3 -m venv --system-site-packages /tmp/mqtt
/tmp/mqtt/bin/pip install --disable-pip-version-check paho-mqtt==2.1.0
d=$(mktemp -d)
chown mosquitto "$d"
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1 -keyout "$d/key" -out "$d/ca" 2>/dev/null
chown mosquitto "$d/key"
cat > "$d/test.conf" <<EOF
listener 8883 127.0.0.1
allow_anonymous true
certfile $d/ca
keyfile $d/key
EOF
mosquitto -c "$d/test.conf" &
broker=$!
python3 -B src/mqtt_examples.py channels > /etc/optoberry/channels.json
mkdir -p /run/optoberry
python3 -B - <<'PY'
import sys
sys.path.insert(0,"src")
from panel_demo import samples
from wo1c_live import demo
import json,time
t=int(time.time())
rows={k:dict(utc=t,value=v,unit=u,raw=r,quality=q) for k,(_,v,u,q,r) in samples(t).items()}
for name,data in [('latest',rows),('wo1c',demo(t))]:
    with open('/run/optoberry/'+name+'.json','w') as f:json.dump(data,f)
PY
printf 'local-fixture' > "$d/password"
MQTT_HOST=127.0.0.1 CREDENTIALS_DIRECTORY="$d" /tmp/mqtt/bin/python -B /opt/optoberry/current/publisher.py &
pub=$!
mosquitto_sub -h 127.0.0.1 -p 8883 --cafile "$d/ca" -t optoberry/v1/state -C 1 -W 20 > /tmp/sample.json
python3 -B - <<'PY'
import sys
sys.path.insert(0,"src")
from mqtt_examples import discovery
import jinja2,json,yaml
automation=yaml.safe_load(open('examples/alert-notification.yaml'))
assert automation['actions'][-1]['action']=='persistent_notification.create'
assert automation['triggers'][0]['entity_id'] in [c['default_entity_id'] for c in discovery(True).values()]
for expr in [automation['conditions'][0]['value_template'],automation['actions'][-1]['data']['message']]:
    jinja2.Environment().parse(expr)
data=json.load(open('/tmp/sample.json'))
env=jinja2.Environment(undefined=jinja2.StrictUndefined)
env.filters['to_json']=json.dumps
def render(t):return env.from_string(t).render(value_json=data)
docs=discovery(True)
assert len(docs)==47
for doc in docs.values():
    assert render(doc['value_template']) not in ('','None')
    for a in doc.get('availability',[]):
        if 'value_template' in a:assert render(a['value_template'])=='online'
    if 'json_attributes_template' in doc:
        attrs=json.loads(render(doc['json_attributes_template']))
        if doc['device_class']=='timestamp':
            assert len(attrs)==7 and attrs['lun']['unresolved']==[]
        else:
            assert 0 <= attrs['age_s'] <= 120 and attrs['reused'] is False
from wo1c_discovery import plant_discovery
binary=plant_discovery()
assert len(binary)==3
for topic,doc in binary.items():
    assert docs[topic]==doc
    assert render(doc['value_template']) in ('ON','OFF')
for missing in ({}, {'plant':dict.fromkeys(data['plant'])}):
    for doc in binary.values():
        assert env.from_string(doc['availability'][1]['value_template']).render(value_json=missing)=='offline'
from alerts import current, discovery as alert_docs, BLOCKS
rows={k:dict(utc=10, raw='00'*32) for k in BLOCKS}
rows['0700']['raw']=(1<<170).to_bytes(32,'little').hex()
data['alert']=current(rows,10)
assert [render(c['value_template']) for c in alert_docs().values()]==[
    'ON','warning','Sbrinamento interrotto','0700-AA']
data['alert']=current(rows,100)
for c in alert_docs().values():
    assert render(c['availability'][1]['value_template'])=='offline'
print('TLS telemetry and 47 templates OK')
PY
kill -TERM "$pub"
wait "$pub"
test "$(mosquitto_sub -h 127.0.0.1 -p 8883 --cafile "$d/ca" -t optoberry/v1/availability -C 1 -W 5)" = offline
kill -TERM "$broker"
