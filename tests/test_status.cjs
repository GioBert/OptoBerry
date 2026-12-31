const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(__dirname+'/../panel/'+f+'.js','utf8');
const panel=read('panel'),elements={};
const state={rows:{},stamp:1,lastModeTime:0,previous:'',mode:'',en:false,
 $:id=>elements[id]??={dataset:{},previousElementSibling:{}},put:(el,s)=>el.text=s,
 document:{body:{dataset:{},style:{setProperty(){}},classList:{toggle(){}}}},
 connected:()=>true,val:k=>state.rows[k]?.[1]??null,tr:s=>s.split('|')[+state.en],show:()=>'',num:String};
vm.runInNewContext(read('schedule')+'\n'+panel.slice(panel.indexOf('function refreshMode(){'),panel.indexOf("\n}",panel.indexOf('function refreshMode(){'))+2),state);
for(const [k,no,yes] of [['0480','Spento','Acceso'],['0484','Spenta','Accesa'],['048D','Spenta','Accesa'],['0488','Spenta','Accesa'],['0489','Spenta','Accesa'],['0490','Inattivo','Attivo'],['04C6','Inattivo','Attivo'],['0494','Riscaldamento','ACS']]){
 assert.equal(state.componentState(k,0,false),no);
 assert.equal(state.componentState(k,1,false),yes);
 assert.equal(state.componentState(k,1,true),k==='0494'?'DHW':'On');
 for(const bad of [2,-1,null,undefined,NaN,'0'])assert.equal(state.componentState(k,bad,false),'—');
}
assert.equal(state.componentState('04C1',1,false),'—');
function check(at,c,v,f,expected){
 state.rows={'0480':[at,c],'0494':[at,v],'04C6':[at,f],'048D':[at,1],'0490':[at,0]};
 state.refreshMode();
 assert.equal(elements.situation.text,expected);
 assert.equal(elements.zone.text,'Comando attivo');
 assert.equal(elements.loop5.text,'Comando inattivo');
}
check(10,1,0,0,'Verifica dello stato');
check(20,1,0,0,'Modalità riscaldamento');
check(30,1,1,0,'Verifica dello stato');
check(40,1,1,0,'Produzione acqua calda');
check(50,1,1,1,'Possibile sbrinamento');
check(60,0,1,0,'Compressore spento');
check(70,null,1,0,'Verifica dello stato');
state.rows={};
state.refreshMode();
assert.equal(elements.zone.text,'Dato assente');
state.en=true;
state.refreshMode();
assert.equal(elements.loop5.text,'No reading');
state.en=false;
state.connected=()=>false;
check(80,null,null,null,'Impianto non raggiungibile');
console.log('Controller states and mode transitions OK');

vm.runInNewContext(panel.slice(panel.indexOf('function plotCaption(){'),panel.indexOf('async function draw(){')),state);
state.$('first').value='0105';
state.$('second').value='1280';
state.plotCaption();
assert.match(elements.plotHelp.text,/circuito 1/);
state.$('second').value='0106';
state.plotCaption();
assert.match(elements.plotHelp.text,/ritorno/);
state.$('second').value='';
state.plotCaption();
assert.doesNotMatch(elements.plotHelp.text,/circuito 1|ritorno/);
