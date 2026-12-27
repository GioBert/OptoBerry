"""Read snapshots only. No command handler or serial privileges."""
import json
import logging
import os
import signal
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from protocol import PLAN

TOPIC = 'optoberry/v1/'
STOP = threading.Event()


def render(rows, mapping, now):
    def fresh(addr):
        row = rows[addr]
        age = now - row['utc']
        if not 0 <= age <= 2 * PLAN[addr][0] + 10:
            raise ValueError('stale ' + addr)
        return row

    output = {}
    for addr, (name, label, unit, icon, *states) in mapping.items():
        if addr == 'check':
            blocks = [fresh(k) for k in ('0700','0704','0708')]
            value = 'Bit presenti' if any(int(r['raw'],16) for r in blocks) else 'Blocchi a zero'
        elif addr == 'time':
            last = max(fresh(k)['utc'] for k in rows)
            value = datetime.fromtimestamp(last, timezone.utc).isoformat()
        else:
            row = fresh(addr)
            if row['unit'] != unit:
                raise ValueError('unit mismatch ' + addr)
            value = row['value']
            if addr == '0710':
                value = '0x' + row['raw'][:2].upper()
            elif states:
                choices = states[0].split('|')
                value = choices[value] if value in range(len(choices)) else f'Codice {value}'
            if value is None:
                raise ValueError('missing ' + addr)
        output[name] = value
    if len(output) != 23:
        raise ValueError('incomplete mapping')
    return output


def attach_balance(payload, now, path=Path('/run/optoberry-balance/state.json')):
    # The optional worker must never take down the original sensors.
    try:
        state = json.loads(path.read_bytes())
        d = state['report']
        if (d['method']==1 and 0 <= now-d['until'] <= 150 and d['last']
                and 0 <= d['until']-d['last'] <= 30):
            json.dumps([d,state.get('previous')],allow_nan=False)
            payload['balance'] = d
            payload['balance_previous'] = state.get('previous')
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return


def attach_wo1c(payload, now, path=Path('/run/optoberry/wo1c.json')):
    from wo1c_live import read, day_attributes
    fields = read(now,path,mqtt=True)
    if fields:
        if 'week_at' in fields:
            fields['week'] = [day_attributes(day) for day in fields['week']]
            fields['week_at'] = datetime.fromtimestamp(fields['week_at'],timezone.utc).isoformat()
        payload['wo1c'] = fields


def plant_signals(rows, now):
    def bit(key):
        row = rows.get(key, {})
        value, stamp = row.get('value'), row.get('utc')
        if (row.get('quality') == 'ok' and type(value) is int and value in (0, 1)
                and type(stamp) is int and 0 <= now-stamp <= 2*PLAN[key][0]+10):
            return bool(value)
        return None

    pump, buffer, compressor = map(bit, ('048D', '04C6', '0480'))
    possible = None if None in (buffer, compressor) else buffer and compressor
    return dict(pompa_cr1=pump, accumulo_sbrinamento=buffer, possibile_sbrinamento=possible)


def main():
    import paho.mqtt.client as mqtt
    logging.basicConfig(level=logging.INFO,format='%(message)s')
    cred = Path(os.environ['CREDENTIALS_DIRECTORY'])
    mapping = json.loads(Path('/etc/optoberry/channels.json').read_text())
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_: STOP.set())
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='optoberry-p300',protocol=mqtt.MQTTv5)
    c.tls_set(str(cred/'ca'))
    c.username_pw_set('optoberry',(cred/'password').read_text())
    c.will_set(TOPIC+'availability','offline',qos=1,retain=True)
    c.reconnect_delay_set(2,60)
    online = threading.Event()

    def disconnected(*_):
        online.clear()

    def receipt(client,userdata,mid,reason,properties):
        if reason.is_failure:
            logging.error('Broker rejected message %s',reason)
            STOP.set()

    c.on_disconnect = disconnected
    c.on_publish = receipt
    c.connect_async(os.environ['MQTT_HOST'],8883,30)
    c.loop_start()

    def send(topic, payload, retained=False):
        msg = c.publish(TOPIC+topic,payload,qos=1,retain=retained)
        msg.wait_for_publish(timeout=6)
        if not msg.is_published():
            raise TimeoutError('PUBACK')

    try:
        while not STOP.wait(5):
            if not c.is_connected():
                continue
            try:
                rows = json.loads(Path('/run/optoberry/latest.json').read_text())
                payload = render(rows,mapping,time.time())
            except (OSError,ValueError,KeyError,TypeError):
                if online.is_set():
                    send('availability','offline',True)
                    logging.warning('Snapshot incomplete or stale')
                online.clear()
                continue
            from alerts import current
            payload['plant'] = plant_signals(rows, time.time())
            payload['alert'] = current(rows,time.time())
            attach_balance(payload,time.time())
            attach_wo1c(payload,time.time())
            send('state',json.dumps(payload,ensure_ascii=False,allow_nan=False))
            if not online.is_set():
                send('availability','online',True)
                logging.info('Publishing %d fresh channels',len(mapping))
                online.set()
    finally:
        if c.is_connected():
            send('availability','offline',True)
        c.disconnect()
        c.loop_stop()


if __name__ == '__main__':
    main()
