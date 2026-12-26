"""Additional WO1C telemetry. Values are read-only and independently expiring."""
from datetime import datetime, timezone

CLASSES = ('1620','1622','1624','1626','1628')
PROBES = ('160D','01C3','B404','B434','B40B')
READS = {'1185':(10,45),'03C1':(1,45),
         **{k:(3,90 if k=='160D' else 45) for k in PROBES},
         **{k:(2,21600) for k in CLASSES}}
FIELDS = {
    '160D':('esterna_media','Temperatura esterna media','°C'),
    '1180':('fabbisogno_cr1','Fabbisogno CR1 (codice)',''),
    '1185':('fabbisogno_acs','Fabbisogno ACS (codice)',''),
    'acs':('acs_nominale_attiva','Temperatura nominale ACS attiva','°C'),
    '01C3':('mandata_primaria','Mandata fonte primaria','°C'),
    'B404':('refrigerante_liquido','Refrigerante liquido','°C'),
    'B434':('surriscaldamento_effettivo','Surriscaldamento effettivo','K'),
    'B40B':('surriscaldamento_nominale','Surriscaldamento nominale','K'),
    '03C1':('flussostato','Flussostato (codice)',''),
    **{k:(f'classe_carico_{i}',f'Ore compressore classe {i}','h')
       for i,k in enumerate(CLASSES,1)}}
HISTORY = {'1280':'°C','B404':'°C','B434':'K','B40B':'K'}


def decode(key, data):
    size = 10 if key=='1180' else READS[key][0]
    if len(data)!=size:
        raise ValueError('bad response length')
    def tenth(buf):
        return int.from_bytes(buf,'little',signed=True)/10
    if key in PROBES:
        return {key:tenth(data[:2]) if data[2]==0 else None}
    if key in CLASSES:
        return {key:int.from_bytes(data,'little',signed=True)}
    if key=='03C1':
        return {key:data[0]}
    result = {key:data[2]}
    if key=='1185':
        result['acs'] = tenth(data[4:6])
    return result


def valid(key, x):
    if type(x) not in (int,float):
        return False
    if key in CLASSES:
        return type(x) is int and 0<=x<32767
    if key in PROBES:
        return -100<x<200
    if key=='acs':
        return 0<x<100
    return type(x) is int and 0<=x<=(1 if key=='03C1' else 254)


def fresh(fields, now):
    if not isinstance(fields,dict):
        return {}
    out = {}
    for key in FIELDS:
        item=fields.get(key)
        limit=25200 if key in CLASSES else 300 if key=='160D' else 180
        if (isinstance(item,list) and len(item)==2 and type(item[0]) is int
                and 0<=now-item[0]<=limit and valid(key,item[1])):
            out[key]=item
    return out


class Extension:
    def __init__(self,db):
        self.db=db
        self.due=dict.fromkeys(READS,0)
        self.fields={}
        self.last_extra=False

    def record(self,key,raw,stamp,frame):
        for k,x in decode(key,raw).items():
            self.fields[k]=[stamp,x]
            if k in HISTORY and valid(k,x):
                self.history(k,stamp,raw,x,frame)

    def history(self,k,stamp,raw,x,frame):
        if self.db is not None:
            local=datetime.fromtimestamp(stamp,timezone.utc).astimezone().isoformat()
            self.db.execute('INSERT INTO samples VALUES(NULL,?,?,?,?,?,?,?,?)',
                            (stamp,local,k,raw,x,HISTORY[k],'ok',frame))

    def take(self,controller,now,week_pending,clock):
        key=min(self.due,key=self.due.get)
        if self.due[key]>now or (self.last_extra and week_pending):
            self.last_extra=False
            return False
        size,period=READS[key]
        raw=controller._exchange(1,key,size,b'')
        self.record(key,raw,int(clock()),controller.frame)
        self.due[key]=now+period
        self.last_extra=True
        return True


def discovery():
    configs={}
    topic='optoberry/v1/state'
    for k,(slug,label,unit) in FIELDS.items():
        field="value_json.wo1c.extra['"+k+"']"
        test="value_json.wo1c is defined and value_json.wo1c.extra is defined and "+field+" is defined"
        cfg=dict(name=label,unique_id='optoberry_204d_'+slug,
                 default_entity_id='sensor.vitocal_'+slug,state_topic=topic,
                 value_template='{% if '+test+' %}{{ '+field+'[1] }}{% else %}None{% endif %}',
                 availability_mode='all',expire_after=45,
                 availability=[dict(topic='optoberry/v1/availability'),
                    dict(topic=topic,value_template="{{ 'online' if "+test+" else 'offline' }}")],
                 device=dict(identifiers=['optoberry_204d'],name='Vitocal'))
        if unit:
            cfg['unit_of_measurement']=unit
        if unit=='°C':
            cfg['device_class']='temperature'
        if unit=='h':
            cfg['device_class']='duration'
        configs['homeassistant/sensor/optoberry/'+slug+'/config']=cfg
    return configs


if __name__=='__main__':
    import json
    print(json.dumps(discovery(),indent=2))
