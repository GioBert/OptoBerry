"""Print a generic mapping or Home Assistant Discovery documents. Never connect."""
import argparse
import json

from wo1c_discovery import discovery as targets, plant_discovery
from wo1c_plus import discovery as extra


def channels():
    return {
        '6000': ['obiettivo', 'Obiettivo ACS', '°C', ''],
        '0480': ['compressore', 'Compressore', '', '', 'Spento|Attivo'],
        '1A54': ['frequenza', 'Frequenza compressore', 'Hz', ''],
        '16A4': ['potenza', 'Potenza elettrica compressore', 'W', ''],
        '16A0': ['caldo', 'Potenza termica riscaldamento', 'W', ''],
        '16A1': ['sanitario', 'Potenza termica ACS', 'W', ''],
        '0101': ['esterna', 'Temperatura esterna', '°C', ''],
        '0105': ['mandata', 'Mandata', '°C', ''],
        '0106': ['ritorno', 'Ritorno', '°C', ''],
        '010D': ['acs', 'Acqua calda', '°C', ''],
        '010B': ['accumulo', 'Accumulo', '°C', ''],
        'B410': ['aspirazione', 'Pressione di aspirazione', 'bar', ''],
        'B411': ['alta', 'Alta pressione', 'bar', ''],
        '0494': ['valvola', 'Valvola deviatrice', '', '', 'Ambienti|ACS'],
        '0490': ['ricircolo', 'Comando ricircolo', '', '', 'Inattiva|Attiva'],
        '0484': ['pompa', 'Comando pompa secondaria', '', '', 'Inattiva|Attiva'],
        '0488': ['resistenza_1', 'Resistenza 1', '', '', 'Inattiva|Attiva'],
        '0489': ['resistenza_2', 'Resistenza 2', '', '', 'Inattiva|Attiva'],
        '0500': ['avvii', 'Avvii compressore', '', ''],
        '0580': ['ore', 'Ore compressore', 'h', ''],
        '0710': ['storico', 'Ultimo codice storico', '', ''],
        'check': ['messaggi', 'Blocchi messaggi', '', ''],
        'time': ['lettura', 'Ultima lettura', '', ''],
    }


def discovery(extended=False):
    docs = {}
    classes = {'°C': 'temperature', 'W': 'power', 'bar': 'pressure',
               'Hz': 'frequency', 'h': 'duration'}
    for address, (slug, label, unit, *_) in channels().items():
        cfg = dict(name=label, unique_id='optoberry_204d_' + slug,
                   default_entity_id='sensor.vitocal_' + slug,
                   state_topic='optoberry/v1/state', expire_after=45,
                   availability_topic='optoberry/v1/availability',
                   value_template="{{ value_json['" + slug + "'] }}",
                   device=dict(identifiers=['optoberry_204d'], name='Vitocal'))
        if unit:
            cfg.update(unit_of_measurement=unit, device_class=classes[unit])
        if address == 'time':
            cfg.update(device_class='timestamp')
        docs['homeassistant/sensor/optoberry/' + slug + '/config'] = cfg
    if extended:
        docs.update(targets())
        from alerts import discovery as alerts
        docs.update(extra())
        docs.update(alerts())
        docs.update(plant_discovery())
    return docs


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', choices=['channels', 'base', 'all'])
    mode = parser.parse_args().output
    print(json.dumps(channels() if mode == 'channels' else discovery(mode == 'all'), indent=2))
