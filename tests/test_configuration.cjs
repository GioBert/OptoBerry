const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const js=fs.readFileSync(__dirname+'/../panel/configuration.js','utf8');
const sandbox={};
vm.runInNewContext(js.slice(js.indexOf('function value('),js.indexOf('function fmt('))+
 js.slice(js.indexOf('function decodePeriods('),js.indexOf('function timetable(')),sandbox);
assert.equal(sandbox.value({size:2,scale:10},[0,'0cfe']),-50);
assert.equal(sandbox.value({size:2,scale:100},[0,'0401']),2.6);
assert.equal(sandbox.value({size:1,scale:1},[0,'00']),0);
assert.equal(sandbox.value({size:2,scale:10},null),null);
assert.equal(sandbox.value({size:2},[0,'0209']),'0x0209');
const decode=sandbox.decodePeriods;
assert.equal(decode('38a002'.padEnd(48,'0'))[0],'07:00–20:00 [2]');
assert.equal(decode('00c001'.padEnd(48,'0'))[0],'00:00–24:00 [1]');
for(const s of ['000000','010601','c00100','ff0001','a04001','a0a001'])assert.equal(decode(s.padEnd(48,'0')),null);
assert.equal(decode('abc'),null);

const guide=js.slice(js.indexOf('function modeName('),js.indexOf('function targetGuide('));
for(const language of [0,1]){
 const scope={t:s=>s.split('|')[language],date:String,vtNum:String};
 vm.runInNewContext(guide,scope);
 const {modeName,liveTarget}=scope;
 assert.equal(modeName('hc',1),language?'Reduced':'Ridotto');
 assert.equal(modeName('dhw',1),language?'Top':'Sopra');
 assert.equal(modeName('dhw',2),language?'Normal':'Normale');
 assert.equal(modeName('loop',3),language?'Allowed':'Consentito');
 assert.match(modeName('dhw',3),/code 3|codice 3/);
 const sample=[10,20,'°C','ok'];
 assert.equal(liveTarget(100,sample),'20 °C · 10');
 assert.equal(liveTarget(101,sample),'—');
 assert.equal(liveTarget(9,sample),'—');
 assert.equal(liveTarget(undefined,sample),'—');
 for(const bad of [null,[10,null,'°C','ok'],[10,20,'W','ok'],[10,20,'°C','check_sensor']])
  assert.equal(liveTarget(11,bad),'—');
}
console.log('Schedule and value checks passed');

const statusScope={};
vm.runInNewContext(js.slice(js.indexOf('function programStatus('),js.indexOf('const additionalPrograms')),statusScope);
const status=(service,fields)=>statusScope.programStatus(service,
 Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,[1,v]]))).split('|')[0];
for(let layout=0;layout<=10;layout++){
 const data={7000:layout.toString(16).padStart(2,'0')+'ff',7044:'00'};
 for(const [key,schemes] of Object.entries({hc:[1,2,5,6,9,10],hc2:[3,4,5,6,7,8,9,10],hc3:[7,8,9,10],dhw:[0,2,4,6,8,10]}))
  assert.equal(status(key,data).startsWith(key==='dhw'?'Bollitore previsto':'Previsto'),schemes.includes(layout));
}
assert.match(status('hc',{7000:'0b'}),/cascata/);
assert.match(status('hc',{7000:'ff'}),/verificare/);
assert.match(status('vent',{'7D00':'0001'}),/disabilitata/);
assert.match(status('vent',{'7D00':'03'}),/abilitata/);
assert.match(status('cool',{7100:'00'}),/disabilitato/);
assert.match(status('buffer',{7200:'01',7044:'01'}),/kit/);
assert.match(status('buffer',{7200:'02',7044:'00'}),/reversibile/);
assert.match(status('electric',{7902:'00',6015:'01'}),/negato.*concesso/);
assert.match(status('loop',{}),/verificare/);
assert.match(status('quiet',{8801:'00'}),/verificare/);
assert.match(status('hc',{7000:'02',B000:'02'}),/abilitato/);
assert.match(status('hc',{7000:'02',B000:'82'}),/verificare/);
assert.match(status('hc2',{7000:'06',B001:'00'}),/standby/);
assert.match(status('hc2',{7000:'02',B001:'02'}),/Escluso/);
assert.match(status('hc3',{7000:'0a',7044:'00',B002:'05'}),/continua/);
assert.match(status('vent',{'7D00':'00',B005:'02'}),/disabilitata/);
assert.match(status('vent',{'7D00':'02',B005:'02'}),/automatico/);

for(const [raw,expected] of [['00','Non consentito'],['01','Consentito'],['0100','Da verificare'],['02','Da verificare'],[undefined,'Da verificare']]){
 assert.equal(statusScope.permissionText(raw).split('|')[0],expected);
}
