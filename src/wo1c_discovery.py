"""Generate three MQTT discovery documents locally. Never connect to a broker."""
import json

DAYS = ['lun','mar','mer','gio','ven','sab','dom']


def discovery():
    configs = {}
    for field, key, label in [
            ('flow','mandata_richiesta','Mandata richiesta CR1'),
            ('room','ambiente_richiesto','Temperatura ambiente richiesta CR1'),
            ('week_at','programma_ricircolo','Ultima lettura programma ricircolo ACS')]:
        topic = 'optoberry/v1/state'
        test = 'value_json.wo1c is defined and value_json.wo1c.'+field+' is defined'
        cfg = dict(name=label, unique_id='optoberry_204d_'+key,
                   default_entity_id='sensor.vitocal_'+key,
                   state_topic=topic, expire_after=45,
                   availability_mode='all',
                   availability=[dict(topic='optoberry/v1/availability'),
                                 dict(topic=topic,value_template="{{ 'online' if "+test+" else 'offline' }}")],
                   device=dict(identifiers=['optoberry_204d'],name='Vitocal'))
        expr='value_json.wo1c.'+field
        if field=='week_at':
            attrs="{% if "+test+" %}{{ {"+", ".join(
                "'"+day+"': value_json.wo1c.week["+str(i)+"]" for i,day in enumerate(DAYS)
                )+"} | to_json }}{% else %}{}{% endif %}"
            cfg.update(device_class='timestamp',json_attributes_topic=topic,json_attributes_template=attrs)
        else:
            cfg.update(device_class='temperature',unit_of_measurement='°C')
        cfg['value_template']='{% if '+test+' %}{{ '+expr+' }}{% else %}None{% endif %}'
        configs['homeassistant/sensor/optoberry/'+key+'/config']=cfg
    return configs


if __name__=='__main__':
    print(json.dumps(discovery(),indent=2))
