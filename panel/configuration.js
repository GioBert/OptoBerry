'use strict';
document.getElementById('year5').textContent=new Date().getFullYear();
const $=id=>document.getElementById(id);
const en=(()=>{try{return localStorage.lang==='en'}catch{return false}})();
const t=s=>s.split('|')[+en]??s;
const locale=en?'en-GB':'it-IT';
function node(parent,tag,text,cls=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=text;parent.append(e);return e;
}
document.documentElement.lang=en?'en':'it';
scheduleView.setup();
 const brandLink=document.querySelector('a.brand');
 if(brandLink){
  brandLink.title=en?'OptoBerry on GitHub (new tab)':'OptoBerry su GitHub (nuova scheda)';
  brandLink.setAttribute('aria-label',brandLink.title);
 }

document.querySelectorAll('[data-t]').forEach(e=>e.textContent=t(e.dataset.t));
function backupGuide(){
 const action=$('backupAction').value, kind=$('backupKind').value;
 const hints={
  export:'Indica un nuovo file .age e la chiave pubblica. Conserva la chiave privata separatamente.|Choose a new .age file and the public key. Keep the private key separately.',
  verify:'Indica l’archivio e la chiave privata. La verifica lascia invariata l’installazione.|Specify the archive and the private key. Verification leaves the installation unchanged.',
  restore:'Usa un’installazione vuota preparata con --recover. Ripristina sistema e poi storico con la chiave privata. Conferma con RESTORE prima di avviare il lettore.|Use an empty installation prepared with --recover. Restore system first, then history with the private key. Confirm with RESTORE before starting the reader.'
 };
 $('backupScope').textContent=t(kind==='system'?
  'Nomi, identità e impostazioni locali. Credenziali e autorizzazioni di scrittura sono escluse.|Names, identity and local settings. Credentials and write permissions are excluded.':
  'Letture salvate e fino a 30 rilevazioni della configurazione. Lo storico di Home Assistant resta separato.|Saved readings and up to 30 settings snapshots. Home Assistant history stays separate.');
 $('backupCommand').textContent='sudo python3 -B /opt/optoberry/current/optoberry.py backup '+action+' '+kind;
 $('backupHint').textContent=t(hints[action]);
}
$('backupAction').onchange=$('backupKind').onchange=backupGuide;
backupGuide();
$('lang').textContent=en?'IT':'EN';
$('lang').onclick=()=>{localStorage.lang=en?'it':'en';location.reload()};
$('swap').ariaLabel=t('Scambia acquisizioni|Swap snapshots');
$('search').ariaLabel=$('search').placeholder=t('Cerca nome o codice|Find name or code');
$('group').ariaLabel=t('Sezione|Group');$('show').ariaLabel=t('Filtro|Filter');
const date=v=>new Date(v*1000).toLocaleString(locale,{dateStyle:'short',timeStyle:'medium'});
const labels={same:'Invariato|Unchanged',changed:'Variato|Changed',missing:'N/D|N/A',added:'Solo a destra|Right only',lost:'Solo a sinistra|Left only'};
const groups=['Principali|Key settings','Tutti i parametri|All settings','Circuiti|Circuits','Acqua sanitaria|Hot water','Impianto|System','Ventilazione|Ventilation','Energia|Energy','Raffrescamento|Cooling','Accumulo|Buffer','Orologio e rete|Clock and network'];
const region=k=>/^[234B]/.test(k)?2:k.startsWith('60')?3:k.startsWith('7E')?6:k.startsWith('71')?7:k.startsWith('72')?8:/^(7C|77)/.test(k)?9:/^(7D|C)/.test(k)?5:4;
function value(m,r){
 if(!r)return null;
 if(!m.scale || r[1].length!==m.size*2)return '0x'+r[1].toUpperCase();
 const x=parseInt(r[1].match(/../g).reverse().join(''),16);
 return (m.size===2 && x>=32768?x-65536:x)/m.scale;
}
function fmt(m,v){
 return v==null?'—':typeof v==='string'?v:v.toLocaleString(locale)+(m.unit?' '+m.unit:'');
}
// HydroPhaseCT field meanings remain provisional. Only raw bytes are authoritative.
function decodePeriods(hex){
 if(!/^[a-f0-9]{48}$/i.test(hex))return null;
 const bytes=hex.match(/../g).map(s=>parseInt(s,16));
 const minutes=x=>(x>>3)*60+(x&7)*10;
 const valid=x=>x<=192 && (x&7)<6;
 const hhmm=x=>[Math.floor(x/60),x%60].map(n=>String(n).padStart(2,'0')).join(':');
 const result=[];
 for(let i=0;i<24;i+=3){
  const [a,b,mode]=bytes.slice(i,i+3);
  if(!a&&!b&&!mode)continue;
  if(!valid(a)||!valid(b)||b<=a)return null;
  result.push(hhmm(minutes(a))+'–'+hhmm(minutes(b))+' ['+mode+']');
 }
 return result.length?result:null;
}

function timetable(d,left,right){
 const container=$('weekly');
 const items=Object.entries(d.catalog).filter(([,m])=>m.program);
 container.hidden=!items.length;
 if(!items.length)return;
 const table=$('days');
 table.replaceChildren();
 const days=t('Lun Mar Mer Gio Ven Sab Dom|Mon Tue Wed Thu Fri Sat Sun').split(' ');
 const entries=items.filter(([,m])=>m.program===$('program').value).sort((a,b)=>a[1].day-b[1].day);
 for(const [k,m] of entries){
  const a=left?.[k], b=right[k];
  const box=node(table,'details','');
  const line=node(box,'summary','','weekrow');
  node(line,'strong',days[m.day]);
  for(const sample of [a,b]){
   const column=node(line,'span','');
   if(!sample){column.textContent='—';continue}
   const periods=decodePeriods(sample[1]);
   if(!periods){column.textContent=t('Solo byte|Raw only');continue}
   for(const p of periods)node(column,'span',p);
  }
  const changed=a&&b&&a[1]!==b[1];
  node(line,'span',a&&b?t(changed?labels.changed:labels.same):'—',changed?'changed':'');
  node(box,'p',[k+' · '+m.source,...[a,b].map(x=>x?date(x[0])+' · '+x[1]:'—')].join('\n'));
 }
}

function overview(d,right,rows){
 const box=$('set5');box.replaceChildren();
 const friendly={'2000':'Casa · normale|Room · normal','2001':'Casa · ridotta|Room · reduced','6000':'Acqua calda impostata|Hot water target','2007':'Pendenza curva di riscaldamento|Heating curve slope'};
 for(const k of ['2000','2001','6000']){
  const r=rows.find(o=>o.k===k),cell=node(box,'div','');
  node(cell,'small',t(friendly[k]));node(cell,'b',r&&Number.isFinite(r.b)?fmt(r.m,r.b):'—');
 }
 const diff=$('diff5');diff.replaceChildren();
 const changes=rows.filter(r=>r.state==='changed');
 for(const {k,m,a,b} of changes.filter(r=>friendly[r.k]&&Number.isFinite(r.a)&&Number.isFinite(r.b))){
  const line=node(diff,'div','','entry5');
  node(line,'span',t(friendly[k]));node(line,'b',fmt(m,a)+' → '+fmt(m,b));
 }
 const other=changes.length-diff.children.length;
 if(!changes.length)node(diff,'p',t('Nessuna variazione tra i dati confrontabili.|No changes among comparable settings.'));
 if(other)node(diff,'p',t('Altre differenze nei dettagli · |Other changes in details · ')+other);
 const unavailable=rows.filter(r=>!['changed','same'].includes(r.state)).length;
 if(unavailable)node(diff,'p',t('Voci non confrontabili · |Entries without comparison · ')+unavailable);
 const service=$('service5').value,loop=service==='loop',week=d.circulation;
 const current=week?.week?.length===7&&week.week_at<=d.now&&d.now-week.week_at<=90000;
 $('date5').textContent=loop?t('Orari consentiti · Lettura separata · |Allowed times · Independent reading · ')+(current?date(week.week_at):'—'):t('Dalla lettura selezionata|From the selected snapshot');
 const days=$('days5');days.replaceChildren();
 const read=k=>{
  const r=rows.find(o=>o.k===k);
  return Number.isFinite(r?.b)?fmt(r.m,r.b):'—';
 };
 calendar(days,d,right,service,current,read);
}

// Evidence from a single snapshot, never a statement about pump activity.
function programStatus(service,right){
 const byte=k=>{
  const hex=right[k]?.[1];
  // Older catalogs read a two-byte block for these single-byte fields.
  const width=['7000','7200','7100','7D00'].includes(k)?[2,4]:[2];
  return typeof hex==='string'&&width.includes(hex.length)&&/^[a-f0-9]+$/i.test(hex)?parseInt(hex.slice(0,2),16):null;
 };
 const layout=byte('7000'),kit=byte('7044'),buffer=byte('7200'),cool=byte('7100');
 const unknown='Abilitazione da verificare|Enablement unconfirmed';
 const circuits={hc:[1,2,5,6,9,10],hc2:[3,4,5,6,7,8,9,10],hc3:[7,8,9,10],dhw:[0,2,4,6,8,10]};
 if(circuits[service]){
  if(layout===null||layout>11)return unknown;
  if(layout===11)return 'Unità in cascata · verificare la regolazione principale|Cascade unit · check lead controller';
  if(!circuits[service].includes(layout))return 'Escluso dallo schema|Excluded by system layout';
  if(service==='hc3'&&kit!==0)return 'Terzo circuito previsto · verificare il kit miscelatore|Third circuit listed · check mixer kit';
  if(service==='dhw')return 'Bollitore previsto · verificare il programma di esercizio|Cylinder configured · check operating program';
  // Whole bytes only. Do not mask unconfirmed party or economy bits.
  const program=byte({hc:'B000',hc2:'B001',hc3:'B002'}[service]);
  const modes={
   0:'Circuito in standby|Circuit on standby',
   1:'Solo acqua calda · riscaldamento escluso|Hot water only · space heating excluded',
   2:'Circuito abilitato dal programma · eventuali deroghe da verificare|Circuit enabled by program · check overrides',
   4:'Temperatura ridotta continua · orari esclusi|Continuous reduced temperature · schedule bypassed',
   5:'Temperatura normale continua · orari esclusi|Continuous normal temperature · schedule bypassed',
   7:'Solo raffrescamento · riscaldamento escluso|Cooling only · space heating excluded'
  };
  return modes[program]||'Previsto dallo schema · programma di esercizio da verificare|Included in layout · check operating program';
 }
 if(service==='loop')return 'Solo orari consentiti · abilitazione da verificare|Allowed times only · permission unconfirmed';
 if(service==='electric'){
  const heat=byte('7902'),water=byte('6015');
  const flag=(v,it)=>v===0?(it?'negato':'off'):v===1?(it?'concesso':'on'):'?';
  return 'Riscaldamento · consenso '+flag(heat,true)+' · Acqua calda · consenso '+flag(water,true)+
   '|Heating permission '+flag(heat,false)+' · hot water '+flag(water,false);
 }
 if(service==='vent'){
  const v=byte('7D00');
  if(v===0)return 'Ventilazione disabilitata|Ventilation disabled';
  if(![1,2,3].includes(v))return unknown;
  const program=byte('B005');
  if(program===0)return 'Ventilazione configurata · programma spento|Ventilation configured · program off';
  if(program===2)return 'Ventilazione abilitata · programma automatico|Ventilation enabled · automatic program';
  return 'Ventilazione abilitata · programma da verificare|Ventilation enabled · check operating program';
 }
 if(service==='cool'&&cool===0)return 'Raffrescamento disabilitato|Cooling disabled';
 if(service==='buffer'||service==='cool'){
  if(kit!==0)return 'Verificare il kit miscelatore e la gestione dell’accumulo|Check mixer kit and buffer control';
  if(buffer===0)return 'Accumulo non configurato|Buffer not configured';
  if(service==='buffer')return buffer===1?'Accumulo o separatore configurato|Buffer or low loss header configured':
   buffer===2?'Accumulo reversibile · modalità da verificare|Reversible buffer · check mode':unknown;
  if(buffer===1)return 'Accumulo configurato per il solo riscaldamento|Heating-only buffer configured';
  if(buffer===2&&[1,2,3].includes(cool))return 'Raffrescamento configurato · modalità da verificare|Cooling configured · check mode';
 }
 return unknown;
}
function permissionText(raw){
 if(raw==='00')return 'Non consentito|Not permitted';
 if(raw==='01')return 'Consentito|Permitted';
 return 'Da verificare|Unconfirmed';
}
const additionalPrograms={
 hc2:'Riscaldamento · CR2|Heating · HC2',hc3:'Riscaldamento · CR3|Heating · HC3',
 buffer:'Accumulo riscaldamento|Heating buffer',electric:'Aiuto elettrico per il bollitore|Electric backup for hot water',
 vent:'Ventilazione|Ventilation',cool:'Accumulo raffrescamento|Cooling buffer'
};
let systemProgram='buffer';
function systemSchedules(card,d,right,read){
 const select=node(card,'select','');
 select.ariaLabel=t('Programma da consultare|Choose a schedule');
 const panel=node(card,'div','');
 const choices={...additionalPrograms,quiet:'Riduzione del rumore|Quiet hours'};
 for(const [key,name] of Object.entries(choices))select.add(new Option(t(name),key));
 select.value=systemProgram;
 function show(){
  systemProgram=select.value;
  panel.replaceChildren();
  const key=systemProgram;
  const found=Object.entries(d.catalog).some(([k,m])=>m.program===key&&right[k]);
  if(found){
   node(panel,'p',t('Acquisizione selezionata · |Selected snapshot · ')+$('right').selectedOptions[0].text);
   calendar(panel,d,right,key,false,read);
  }else{
   const observation=d.display?.[key];
   node(panel,'p',t(key==='quiet'?'Calendario non identificato su Optolink. Il permesso di modifica non conferma l’attivazione.|No verified Optolink schedule. Editing permission does not establish enablement.':
    'Calendario assente nella lettura selezionata.|No schedule in this snapshot.'));
   if(key!=='quiet')node(panel,'p',t(programStatus(key,right)));
   if(observation?.length){
    node(panel,'p',t('Riscontro separato sul display · solo lunedì · |Separate display observation · Monday only · ')+d.display.day);
    scheduleView.render(panel,key,[observation],en);
   }
  }
  const help={
   electric:'La fascia limita la potenza consentita. I consensi richiedono anche un dispositivo abilitato. La protezione antigelo può fare eccezione.|The period limits permitted power. The heater must also be enabled. Frost protection can override this.',
   buffer:'Parte alta indica la zona del serbatoio da scaldare.|Upper section identifies the part of the tank to heat.',
   quiet:'Il primo livello limita leggermente i giri massimi del ventilatore e, se necessario, del compressore.|The first level slightly limits maximum fan speed and, if needed, compressor speed.',
   vent:'La velocità associata ai codici dipende dalla configurazione. Verificala sul display.|Check the mode codes on the controller for this ventilation system.',
   cool:'Verifica sul display il regime di raffrescamento associato al codice.|Check the cooling mode for this code on the controller.'
  };
  if(help[key])node(panel,'p',t(help[key]));
  node(panel,'p',t('Un orario memorizzato non conferma il funzionamento. Viessmann 6150133, pp. 204, 229, 234, 246, 256, 260 e 289.|A stored schedule does not confirm operation. Viessmann 6150133, pp. 204, 229, 234, 246, 256, 260 and 289.'));
 }
 select.onchange=show;show();
}

function calendar(box,d,right,service,current,read){
 const days=Array.from({length:7},(_,i)=>{
  if(service==='loop')return current?d.circulation.week[i]:null;
  const key=Object.keys(d.catalog).find(k=>d.catalog[k].program===service&&d.catalog[k].day===i);
  return right[key]?.[1];
 });
 const prefix={hc:'2',hc2:'3',hc3:'4'}[service];
 const targets=prefix?{1:read(prefix+'001'),2:read(prefix+'000')}:
  service==='dhw'?{1:read('6000'),2:read('6000')}:{};
 node(box,'p',t(programStatus(service,right)),'ob-permission');
 scheduleView.render(box,service,days,en,targets);
}

function setup(d){
 for(const [service,name] of Object.entries(additionalPrograms)){
  if(Object.values(d.catalog).some(m=>m.program===service)){
   for(const id of ['service5','program'])$(id).add(new Option(t(name),service));
  }
 }
 const sets=[...d.archive];
 const times=s=>Object.keys(s).filter(k=>d.catalog[k]).map(k=>s[k][0]);
 const titles=sets.map(s=>date(Math.max(...times(s))));
 if(Object.keys(d.baseline).length){sets.push(d.baseline);titles.push(t('Riferimento · |Reference · ')+date(Math.max(...times(d.baseline))))}

 if(d.demo)$('lock').textContent='DEMO · '+$('lock').textContent;
 if(d.demo===true||(d.demo===false&&d.liveDisplay===true)){
  const mount=()=>window.mountDisplay(d);
  if(window.mountDisplay)mount();
  else{
   const css=document.createElement('link');
   css.rel='stylesheet';css.href='/display.css';document.head.append(css);
   const script=document.createElement('script');
   script.src='/display.js';script.onload=mount;document.head.append(script);
  }
 }
 if(!sets.length){$('status').textContent=t('Nessuna acquisizione. Riprova dopo il primo ciclo.|No snapshots. Retry after the first cycle.');return}
 for(const side of ['left','right']){
  titles.forEach((v,i)=>$(side).add(new Option(v,i)));
 }
 $('left').add(new Option(t('Fabbrica · M1|Factory · M1'),-1));
 $('left').value=sets.length>1?'1':'-1';
 groups.forEach((v,i)=>$('group').add(new Option(t(v),i)));
 for(const [k,v] of Object.entries({all:'Tutti gli esiti|All results',...labels}))$('show').add(new Option(t(v),k));
 if(sets.length>1 && Object.keys(d.baseline).length)$('group').value='1';
 $('workspace').hidden=false;
 $('method').textContent=t('M1 · Viessmann 6137072 DE, pp. 100–111. Valori di fabbrica indicativi, da verificare sul display. B = interpretazione da catalogo, C = da confermare, E = lettura respinta, — = senza prova. Per le voci tecniche senza scala verificata il confronto usa solo i byte. Un dato assente non vale zero. I contatori escludono gli orari. Il backup logico contiene la colonna destra completa, anche con filtri attivi. Non consente il ripristino.|M1 · Viessmann 6137072 DE, pp. 100–111. Check defaults on the controller. B = catalog evidence, C = provisional, E = rejected, — = untested. Technical entries without verified scaling compare raw bytes only. Missing does not mean zero. Counts exclude schedules. Logical backups include the whole right column regardless of filters. No restore.');
 let rows;
 function render(){
  const right=sets[$('right').value],left=sets[$('left').value],factory=!left;
  $('swap').disabled=factory;
  const ts=times(right);
  $('status').textContent=(+$('right').value>=d.archive.length?t('Riferimento · |Reference · '):t('Acquisizione giornaliera · |Daily snapshot · '))+date(Math.min(...ts))+(Math.max(...ts)>Math.min(...ts)?' – '+date(Math.max(...ts)):'')+
   (d.now-Math.max(...ts)>90000?t(' · Dati storici| · Historical data'):'');
  timetable(d,left,right);
  rows=Object.entries(d.catalog).filter(([,m])=>!m.program).map(([k,m])=>{
   const a=factory?m.factory:value(m,left[k]),b=value(m,right[k]);
   const state=factory && (a==null||b==null)?'missing':a==null?(b==null?'missing':'added'):b==null?'lost':a===b?'same':'changed';
   return {k,m,a,b,state};
  }).sort((a,b)=>Number(!!b.m.scale)-Number(!!a.m.scale)||a.k.localeCompare(b.k));
  overview(d,right,rows);
  displaySettings(d,right,rows);
  $('stats').replaceChildren();
  for(const [label,n] of [['In catalogo|Catalog',rows.length],['Acquisiti|Captured',ts.length],['Variazioni|Changes',rows.filter(r=>r.state==='changed').length],['Non confrontabili|Not comparable',rows.filter(r=>!['changed','same'].includes(r.state)).length]]){
   const el=node($('stats'),'div','');node(el,'b',n);el.append(t(label));
  }
  const q=$('search').value.toLowerCase().trim().replace(/^0x/,'');
  const g=+$('group').value;
  $('list').replaceChildren();
  for(const {k,m,a,b,state} of rows){
   if((!q && g!==1 && (g===0?!m.primary:region(k)!==g)) || !(k+' '+m.name).toLowerCase().includes(q) || !['all',state].includes($('show').value))continue;
   const box=node($('list'),'details',''),line=node(box,'summary','','line '+state);
   const name=node(line,'span','');node(name,'code',k);name.append(t(m.name));
   node(line,'span',fmt(m,a));node(line,'span',fmt(m,b));node(line,'span',t(labels[state]));
   const raw=r=>r?date(r[0])+' · 0x'+r[1].toUpperCase():'—';
   node(box,'p',[t(m.help||''),
     m.source+' · '+t('Classe |Grade ')+m.grade+' · '+t(groups[region(k)]),
     t('Fabbrica indicativa |Indicative default ')+(m.factory!=null?fmt(m,m.factory):'—'),
     ...(factory?[]:[t('Riferimento |Reference ')+raw(left[k])]),
     t('Acquisizione |Snapshot ')+raw(right[k]),
     m.scale?t('Divisore |Divisor ')+m.scale+' · '+m.size+' B':t('Confronto sui byte. Verificare che il componente sia installato.|Raw comparison. Check whether the component is installed.'),
     ...(m.event?[m.event+' · CU401B_S · '+m.xmlSize+' B']:[]),
     ...(m.size && m.xmlSize && m.size!==m.xmlSize?[t('Lunghezza diversa dal catalogo. Il blocco può contenere dati adiacenti.|Width differs from catalog. Block may include adjacent data.')]:[]),
     ...(m.variants?[t('Più definizioni candidate. Interpretazione sospesa.|Multiple candidates. Interpretation withheld.')]:[])
    ].join('\n'));
  }
  $('group').disabled=!!q;
  const n=$('list').childElementCount;
  $('count').textContent=n+' / '+rows.length;
  if(!n)node($('list'),'p',t('Nessun risultato con questi filtri.|No matching entries.'));
 }
 for(const id of ['left','right','group','show','search','program','service5'])$(id).oninput=render;
 $('swap').onclick=()=>{const v=$('left').value;$('left').value=$('right').value;$('right').value=v;render()};
 $('print').onclick=()=>window.print();
 function download(data,ext){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([data],{type:ext==='csv'?'text/csv;charset=utf-8':'application/json'}));
  link.download=(d.demo?'demo-':'')+'optoberry-'+Math.max(...times(sets[$('right').value]))+'.'+ext;
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
 }
 $('json').onclick=async()=>{
  const data={schema:1,model:d.model,version:d.version,demo:d.demo,source:+$('right').value>=d.archive.length?'Reference':'OptoBerry',catalog:d.catalog,readings:sets[$('right').value]};
  const payload=JSON.stringify(data);
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(payload));
  const sha256=Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
  download(JSON.stringify({sha256,data}),'json');
 };
 $('csv').onclick=()=>{
  const quote=s=>'"'+String(s??'').replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"';
  const lines=[['code','name','reference_date','snapshot_date','reference','snapshot','unit','result','source','grade','raw_hex','utc_epoch']];
  for(const {k,m,a,b,state} of rows){
   const r=sets[$('right').value][k];
   lines.push([k,t(m.name),titles[$('left').value]||'M1',titles[$('right').value],a,b,m.unit,state,m.source,m.grade,r?'0x'+r[1]:'',r?.[0]]);
  }
  for(const [k,m] of Object.entries(d.catalog)){
   if(!m.program)continue;
   const s=sets[$('right').value][k],l=sets[$('left').value]?.[k];
   lines.push([k,m.name,titles[$('left').value]||'M1',titles[$('right').value],l?'0x'+l[1]:'',s?'0x'+s[1]:'','',s&&l?(l[1]===s[1]?'same':'changed'):'missing',m.source,m.grade,s?'0x'+s[1]:'',s?.[0]]);
  }
  download('\uFEFF'+lines.map(row=>row.map(quote).join(';')).join('\r\n'),'csv');
 };
 $('vtOpen').onclick=()=>location.hash='vitotronic';
 $('vtOld').onclick=()=>location.hash='registers';
 window.addEventListener('hashchange',render);
 render();
}
fetch('/settings.json').then(r=>{if(!r.ok)throw Error();return r.json()}).then(setup).catch(()=>{
 $('workspace').hidden=true;$('status').textContent=t('Archivio non disponibile. Ricarica la pagina.|Archive unavailable. Reload the page.');
});

// WO1C expanded menu. Daily snapshots, live events and dated observations
// have independent lifetimes and must never fill in for each other.
const vtSections=['Riscaldamento|Heating','Acqua calda|Hot water','Impianto|System','Informazioni|Information'];
let vtSection=0,vtPaint,vtTimer,vtSamples={},vtPacket,vtReceived;
const vtNum=x=>x.toLocaleString(locale);
function vtPair(parent,label,text){
 const row=node(parent,'div','','vt-pair');
 node(row,'span',t(label));return node(row,'b',text);
}
function vtCard(parent,title,sub){
 const box=node(parent,'article','','card');
 node(box,'small',t(sub),'eyebrow');node(box,'h2',t(title));
 return box;
}
function vtCurve(box,ref,read){
 const slope=read('2007'),level=read('2006');
 vtPair(box,'Inclinazione|Slope',slope);
 vtPair(box,'Scostamento|Level',level);
 if(!ref){
  node(box,'p',t('Punti del display assenti. La sola inclinazione non determina la curva.|No display points. Slope alone cannot determine the curve.'));return;
 }
 const fig=node(box,'figure','');
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 fig.append(svg);svg.setAttribute('viewBox','0 0 360 128');svg.setAttribute('aria-hidden','true');
 function shape(tag,attrs,text=''){
  const item=document.createElementNS(svg.namespaceURI,tag);
  Object.entries(attrs).forEach(([k,v])=>item.setAttribute(k,v));
  item.textContent=text;svg.append(item);
 }
 const min=Math.min(...ref.curve),range=Math.max(1,Math.max(...ref.curve)-min);
 const pts=ref.curve.map((v,i)=>[26+i*77,86-55*(v-min)/range]);
 shape('polyline',{points:pts.join(' '),fill:'none',stroke:'currentColor','stroke-width':3});
 const caption=[];
 pts.forEach(([x,y],i)=>{
  const outside=20-10*i;
  shape('line',{x1:x,x2:x,y1:y,y2:102,stroke:'#9cbbb8','stroke-dasharray':'3 3'});
  shape('circle',{cx:x,cy:y,r:4,fill:'currentColor'});
  shape('text',{x,y:y-12},ref.curve[i]+'°');
  shape('text',{x,y:119,fill:'#52686a'},outside+'°');
  caption.push(outside+' °C → '+ref.curve[i]+' °C');
 });
 node(fig,'figcaption',t('Esterna → mandata · °C|Outside → flow · °C')).ariaLabel=caption.join(', ');
 node(box,'p',t('Display del |Display on ')+ref.day+' · '+vtNum(ref.slope)+' / '+vtNum(ref.offset)+' K · '+vtNum(ref.room)+' °C');
 if(['2007','2006','2000'].some((k,i)=>read(k,true)!==[ref.slope,ref.offset,ref.room][i]))
  node(box,'p',t('La lettura selezionata non conferma tutti i parametri del grafico.|The snapshot does not match all chart settings.'),'vt-warn');
}
// WO1C mode numbers are local to a service. A second target is not mode 2.
function modeName(service,n){
 const names={hc:{1:'Ridotto|Reduced',2:'Normale|Normal'},dhw:{1:'Sopra|Top',2:'Normale|Normal'},loop:{3:'Consentito|Allowed'}};
 const name=names[service]?.[n];
 return name?t(name):t('Da verificare · codice |Unverified code ')+n;
}
function liveTarget(now,sample){
 const [ts,v,unit,q]=sample||[];
 if(!Number.isFinite(now)||!Number.isFinite(ts)||ts>now||now-ts>90||
    !Number.isFinite(v)||unit!=='°C'||!['ok','status:0'].includes(q))return '—';
 return vtNum(v)+' °C · '+date(ts);
}
function targetGuide(box,service,read){
 if(service==='loop'){
  node(box,'p',t('La pompa può funzionare in queste fasce. Il comando di ricircolo è indicato separatamente.|The pump may run during these periods. Its command is shown separately.'));
  return;
 }
 const heating=service==='hc';
 node(box,'p',t(heating?
 'Le temperature indicano quanto si desidera in casa. La temperatura dell’acqua nei tubi può essere diversa.|These are room targets. Water in the pipes may be at a different temperature.':
 'Sopra e Normale usano lo stesso obiettivo. Con due sonde, Sopra riguarda la parte alta del bollitore e Normale l’intero volume. Con una sola sonda si controlla la temperatura in un solo punto. «Temp. 2» è una temperatura alternativa, usata solo quando richiesta.|Top and Normal share a target. With two sensors, Top heats the upper part and Normal the entire cylinder. One sensor measures a single point. Temp. 2 is an alternative target used only when requested.'));
 const fields=heating?[['2000','Casa · Normale|Room · Normal'],['2001','Casa · Ridotto|Room · Reduced']]:
  [['6000','Sopra e Normale|Top and Normal'],['600C','Seconda temperatura impostata|Second hot water target']];
 const grid=node(box,'div','','vt-grid vt-targets');
 const column=title=>{const col=node(grid,'div','');node(col,'strong',t(title));return col};
 const saved=column('Obiettivi della lettura selezionata|Selected snapshot targets');
 const current=column('Obiettivi attuali · ultima lettura|Current targets · last reading');
 const targets=fields.map(([key,title])=>{
  vtPair(saved,title,read(key));
  return [key,vtPair(current,title,'—')];
 });
 const paint=vtPaint;
 vtPaint=()=>{
  paint?.();
  for(const [key,el] of targets)el.textContent=liveTarget(vtPacket?.now,vtSamples[key]);
 };
 vtPaint();
}
function vtWeek(box,d,right,service,read){
 const loop=service==='loop',week=d.circulation;
 const current=week?.week?.length===7&&week.week_at<=d.now&&d.now-week.week_at<=90000;
 targetGuide(box,service,read);
 node(box,'p',loop?t('Lettura separata · |Independent reading · ')+(current?date(week.week_at):t('Assente o scaduta|Missing or expired')):
 t('Orari indicativi · |Provisional schedule · ')+$('right').selectedOptions[0].text);
 calendar(box,d,right,service,current,read);
 const reference=d.display?.[loop?'loop':service==='hc'?'heating':'water'];
 const label=n=>modeName(service,n);
 const clock=v=>String(Math.floor(v/60)).padStart(2,'0')+':'+String(v%60).padStart(2,'0');
 if(reference?.length){
  node(box,'p',t('Display · lunedì · |Display · Monday · ')+d.display.day,'vt-ref');
  node(box,'p',reference.map(([a,b,n])=>clock(a)+'–'+clock(b)+' '+label(n)).join('  ·  '));
 }
 node(box,'p',t('Gli orari indicano quando il servizio è consentito. Sul display della regolazione, in caso di sovrapposizione prevale la barra più alta.|Periods show when operation is allowed. For overlaps, the highest bar on the controller display takes priority.'));
}
function vtLive(box,keys){
 const labels={'0101':'Esterna|Outside','0105':'Acqua in uscita|Outgoing water','0106':'Acqua di ritorno|Returning water','010D':'Acqua nel bollitore|Hot water tank','010B':'Accumulo|Buffer','0480':'Compressore|Compressor','0484':'Pompa secondaria|Secondary pump','048D':'Pompa del circuito 1|Circuit 1 pump','0490':'Ricircolo|Circulation','0494':'Destinazione selezionata|Selected destination','16A4':'Potenza compressore|Compressor power',room:'Ambiente richiesto|Room target',flow:'Mandata richiesta|Flow target'};
 const fields=keys.map(k=>[k,vtPair(box,labels[k],'—')]);
 const stamp=node(box,'p','');
 vtPaint=()=>{
  const data=vtPacket;
  stamp.textContent=data?t('Dati aggiornati · |Feed updated · ')+date(data.now):t('Dati non disponibili|Waiting for data or feed expired');
  for(const [k,el] of fields){
   el.textContent='—';
   if(!data)continue;
   const target=k==='room'||k==='flow';
   const [ts,v,,q]=target?[data.wo1c?.at,data.wo1c?.[k],null,'ok']:vtSamples[k]||[];
   if(!Number.isFinite(v)||!Number.isFinite(ts)||ts>data.now||data.now-ts>(target?300:k==='0101'||k==='010B'?90:30)||!['ok','status:0'].includes(q))continue;
   el.textContent=k.startsWith('04')?componentState(k,v,en):vtNum(v)+(k==='16A4'?' W':' °C');
  }
 };
 vtPaint();
}
window.vitotronicLive=data=>{
 if(vtPacket&&data.demo!==vtPacket.demo)vtSamples={};
 vtReceived=Date.now();
 if(data.full)vtSamples=data.full;
 Object.assign(vtSamples,data.set);
 for(const [k,time] of Object.entries(data.times||{}))if(vtSamples[k])vtSamples[k][0]=time;
 vtPacket=data;vtPaint?.();clearTimeout(vtTimer);
 vtTimer=setTimeout(()=>{vtPacket=null;vtPaint?.()},16000);
};

function displaySettings(d,right,rows){
 const old=location.hash==='#registers';
 $('vtClassic').hidden=!old;$('vt').hidden=old;
 $('vtOpen').setAttribute('aria-pressed',String(!old));
 $('vtOld').setAttribute('aria-pressed',String(old));
 if(old)return;
 const menu=$('vtMenu');
 if(!menu.children.length)vtSections.forEach((title,i)=>{
  const button=node(menu,'button',t(title));
  button.onclick=()=>{vtSection=i;$('right').dispatchEvent(new Event('input'))};
 });
 [...menu.children].forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===vtSection)));
 const body=$('vtBody');body.replaceChildren();
 const read=(k,numeric=false)=>{
  const r=rows.find(o=>o.k===k);
  if(!Number.isFinite(r?.b))return numeric?null:'—';
  return numeric?r.b:fmt(r.m,r.b);
 };
 vtPaint=null;
 const grid=node(body,'div','','vt-grid');
 const settings=(title,keys)=>{
  const card=vtCard(grid,title,'WO1C · '+t('Acquisizione|Snapshot'));
  for(const [k,name] of keys){
   if(k==='B000'){
    node(card,'p',t(programStatus('hc',right)));
   }else if(k==='6015'||k==='7902'){
    vtPair(card,name,t(permissionText(right[k]?.[1])));
   }else vtPair(card,name,read(k));
  }
  if(keys.some(([key])=>key==='6015')){
   const help=node(card,'details','');
   node(help,'summary',t('Come leggere questi valori|About these settings'));
   node(help,'p',t('Il consenso permette alla centralina di usare il riscaldamento elettrico. La resistenza può essere spenta anche quando è consentito.|Permission lets the controller use electric heating. The heater can still be off when permitted.'));
   node(help,'p',t('L’isteresi è la differenza di temperatura usata dalla regolazione per evitare continui avvii e arresti. 1 K di differenza equivale a 1 °C.|Hysteresis is the temperature difference used to avoid repeated starts and stops. A difference of 1 K equals 1 °C.'));
   node(help,'small','Vitotronic 200 WO1C · 5817955 IT · 11/2023 · pp. 39–43');
  }
  const select=node(card,'select','');
  select.ariaLabel=t('Acquisizione Vitotronic|Vitotronic snapshot');
  for(const opt of $('right').options)select.add(new Option(opt.text,opt.value));
  select.value=$('right').value;
  select.onchange=()=>{$('right').value=select.value;$('right').dispatchEvent(new Event('input'));$('vtBody').querySelector('select').focus()};
  return card;
 };
 const live=(title,keys)=>vtLive(vtCard(grid,title,'OptoBerry · '+t('In diretta|Live')),keys);
 const week=(title,key)=>vtWeek(vtCard(body,title,'WO1C'),d,right,key,read);
 if(vtSection===0){
  settings('Riscaldamento · CR1|Heating · HC1',[['2000','Temperatura desiderata in casa|Normal room target'],['2001','Temperatura desiderata in casa · ridotta|Reduced room target'],['200E','Limite mandata|Flow limit'],['B000','Programma · codice|Program · code']]);
  vtCurve(vtCard(grid,'Curva di riscaldamento|Heating curve','WO1C · CR1'),d.display,read);
  live('Circuito di riscaldamento|Heating circuit',['0101','room','flow','0105','0106','048D']);
  week('Programma orario riscaldamento|Heating schedule','hc');
 }else if(vtSection===1){
  settings('Acqua calda sanitaria|Domestic hot water',[['6000','Temperatura impostata per l’acqua calda|Normal hot water target'],['600C','Seconda temperatura impostata|Second hot water target'],['6006','Temperatura massima|Maximum temperature'],['6007','Isteresi pompa di calore|Heat pump hysteresis'],['6015','Aiuto elettrico per il bollitore|Electric backup for hot water']]);
  live('Bollitore e ricircolo|Cylinder and circulation',['010D','0494','0490','0480']);
  week('Programma orario acqua calda|Hot water schedule','dhw');
  week('Programma orario ricircolo|Circulation schedule','loop');
 }else if(vtSection===2){
  settings('Accumulo e integrazione|Buffer and backup',[['7203','Isteresi accumulo|Buffer hysteresis'],['7204','Massima accumulo|Buffer limit'],['7202','Valore fisso accumulo|Fixed buffer setting'],['7902','Aiuto elettrico per la casa|Electric backup for heating'],['6015','Aiuto elettrico per il bollitore|Electric backup for hot water']]);
  live('Serbatoio di accumulo|Buffer tank',['010B','0105','0106','0484']);
  const card=vtCard(body,'Programmi impianto|System schedules','WO1C');
  systemSchedules(card,d,right,read);
 }else{
  live('Pompa di calore|Heat pump',['0480','16A4','0484','0494','0105','0106']);
  const card=vtCard(grid,'Consultazione|Explore','OptoBerry');
  for(const [href,name] of [['/#plant','Stato impianto|Plant status'],['/#trend','Andamento temperature|Temperature trends'],['/energy','Bilancio energetico|Energy summary'],['/#events','Messaggi e avvisi|Messages and alerts']])node(card,'a',t(name)+' →').href=href;
  node(card,'p',t('Il protocollo di esercizio settimanale è consultabile sulla centralina.|See the controller for the weekly operating log.'));
 }
 const guide=[
  'Sul display · Programma di esercizio, funzione party, funzione economica e ferie. Le deroghe temporanee possono modificare gli orari.|On the display · Operating program, party, economy and holidays. Temporary overrides may change operation.',
  'Sul display · Produzione singola, accensione e arresto ottimizzati. Le fasce possono sovrapporsi.|On the display · One-off heating, optimised start and stop. Periods may overlap.',
  'Il valore fisso è un parametro della modalità a temperatura fissa. I consensi elettrici sono separati dai comandi effettivi.|The fixed target applies to fixed temperature mode. Electric permissions are distinct from outputs.',
  'La conferma degli avvisi, le impostazioni e il funzionamento manuale restano sulla centralina.|Acknowledging warnings, settings and manual operation remain on the controller.'
 ];
 const help=node(body,'details','','card');
 node(help,'summary',t('Guida alle letture e fonti|Reading guide and sources'));
 node(help,'p',t(guide[vtSection]));
 node(help,'p',t('Il menu segue Vitotronic 200 WO1C, 5817955 IT, 11/2023, pp. 26–34, 39–43 e 87–94. Le voci disponibili dipendono dall’impianto. Un trattino indica un dato non disponibile.|Based on Vitotronic 200 WO1C, 5817955 IT, 11/2023, pp. 26–34, 39–43 and 87–94. Available items depend on the system. A dash means unavailable.'));
 node(help,'p',t('Le misure in diretta restano attuali anche scegliendo un’altra acquisizione. La curva riporta i punti letti sul display alla data indicata. La mandata misurata può riferirsi al bollitore.|Live readings stay current when you select another snapshot. The curve shows points from the display on the stated date. Measured flow may serve the cylinder.'));
}

async function setupRecovery(){
 const modal=$('obDialog'), fields=$('obFields'), next=$('obNext'), close=$('obClose');
 const errors={
  401:'Accedi di nuovo.|Sign in again.',
  403:'Verifica la password del pannello.|Check the panel password.',
  429:'Attendi un minuto e riprova.|Wait a minute and try again.',
  space:'Spazio insufficiente sul Raspberry.|Insufficient space on the Raspberry Pi.',
  busy:'Un’altra operazione è in corso. Riprova tra poco.|A job is already running. Try again shortly.',
  conflict:'Identità diversa o dati in conflitto. Nessun dato sostituito.|Different identity or conflicting data. No data replaced.',
  invalid:'Controlla i dati, il tipo di archivio, la chiave e lo spazio disponibile.|Check the details, archive type, key and free space.'
 };
 let job='', busy=false;
 function message(value,error=false){$('obMsg').className=error?'error':'';$('obMsg').textContent=value}
 async function api(op,args={},chunk=null){
  const headers={'X-OptoBerry':'1','Content-Type':chunk?'application/octet-stream':'application/json'};
  if(chunk){headers['X-Job']=job;headers['X-Offset']=String(args.offset)}
  const r=await fetch('/recovery/'+op,{method:'POST',headers,body:chunk||JSON.stringify(args),cache:'no-store',redirect:'error'});
  if(!r.ok)throw Error(errors[r.status]|| (r.status===400?errors.invalid:'Operazione interrotta. Verifica lo stato prima di riprovare.|Operation interrupted. Check status before retrying.'));
  if(op==='download')return r.blob();
  const data=await r.json();
  if(data.error)throw Error(errors[data.error]||errors.invalid);
  return data;
 }
 function show({names}){
  $('obHome').textContent=names[0];$('obPlant').textContent=names[1];
  $('obProfile').hidden=false;$('backup').hidden=true;
 }
 try{show(await api('profile'))}catch{return}
 close.ariaLabel=t('Chiudi|Close');
 function input(title,type='text',value=''){
  const label=document.createElement('label'), el=document.createElement('input');
  label.textContent=t(title);el.type=type;el.required=true;
  if(type==='text'){el.value=value;el.maxLength=64}
  if(type==='password')el.autocomplete='current-password';
  if(type==='file')el.accept=value;
  label.append(el);fields.append(label);return el;
 }
 const password=()=>input('Password attuale del pannello|Current panel password','password');
 function step(text,fn){
  next.textContent=t(text);
  next.onclick=async()=>{
   if(busy||[...fields.querySelectorAll('input')].some(i=>!i.reportValidity()))return;
   next.disabled=close.disabled=busy=true;message(t('Operazione in corso…|Working…'));
   try{await fn()}catch(err){
    message(t(err.message.includes('|')?err.message:'Operazione interrotta. Controlla la connessione e lo stato prima di riprovare.|Interrupted. Check your connection and status before retrying.'),true)
   }finally{busy=close.disabled=next.disabled=false}
  };
 }
 function finish(text){
  fields.replaceChildren();$('obIntro').textContent='';message(text);
  step('Chiudi|Close',()=>modal.close());
 }
 function start(title,help){
  fields.replaceChildren();message('');$('obTitle').textContent=t(title);$('obIntro').textContent=t(help);
 }
 function save(blob,name){
  const url=URL.createObjectURL(blob), a=document.createElement('a');
  a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
 }
 async function wait(){
  const start=Date.now();
  for(;;){
   const state=await api('status',{job});
   if(state.done)return state;
   message(t('Elaborazione in corso. Lascia aperta la pagina.|Processing. Keep this page open.')+' '+Math.round((Date.now()-start)/1000)+' s');
   await new Promise(resolve=>setTimeout(resolve,1500));
  }
 }
 close.onclick=()=>modal.close();
 modal.oncancel=e=>{if(busy)e.preventDefault()};
 modal.onclose=()=>{
  if(job)api('cancel',{job}).catch(()=>{});
  job='';fields.replaceChildren();next.onclick=null;message('');
 };
 $('obEdit').onclick=()=>{
  start('Modifica nomi|Edit names','L’identità e lo storico restano invariati.|Identity and history stay unchanged.');
  const home=input('Nome casa|Home name','text',$('obHome').textContent);
  const plant=input('Nome impianto|Plant name','text',$('obPlant').textContent);
  const pass=password();
  step('Salva nomi|Save names',async()=>{
   show(await api('rename',{names:[home.value.trim(),plant.value.trim()],password:pass.value}));
   finish(t('Nomi salvati. Aggiorna il backup della configurazione.|Names saved. Refresh the configuration backup.'));
  });
  modal.showModal();
 };
 for(const button of document.querySelectorAll('#obBackup button'))button.onclick=()=>{
  const {kind,op}=button.dataset, history=kind==='history';
  const label=t(history?'Storico|History':'Configurazione|Configuration');
  if(op==='export'){
   const base='OptoBerry-'+kind+'-'+new Date().toISOString().slice(0,19).replaceAll(':','-');
   start(label+' · Backup','1 di 2 · Scarica una chiave nuova per questa copia. Conservala separatamente. Se la perdi, il backup sarà inutilizzabile.|1 of 2 · Download a new key for this copy. Store it separately. If lost, the backup cannot be opened.');
   step('Scarica chiave|Download key',async()=>{
    const {key}=await api('key');
    const pub=key.match(/age1[a-z0-9]{58}/)?.[0];
    if(!pub)throw Error(errors.invalid);
    save(new Blob([key]),base+'.agekey');
    start(label+' · Backup','2 di 2 · Verifica di avere salvato il file .agekey prima di scaricare il backup cifrato. Lo storico può richiedere diversi minuti.|2 of 2 · Check that the .agekey file is saved before downloading the encrypted backup. History can take several minutes.');
    const pass=password();
    step('Scarica backup|Download backup',async()=>{
     job=(await api('export',{kind,public:pub,password:pass.value})).job;
     pass.value='';
     const info=await wait();
     message(t('Trasferimento in corso…|Downloading…'));
     const blob=await api('download',{job});
     if(!blob.size||blob.size!==info.size)throw Error(errors.invalid);
     save(blob,base+'.age');
     finish(t('Download avviato. Conserva entrambi i file in posti separati.|Download started. Store both files separately.')+'\n'+base+'.age');
    });
   });
  }else{
   start(label+' · '+t('Ripristino|Restore'),'Seleziona il backup e la chiave associata. Prima della conferma verranno verificati senza cambiare i dati.|Select the backup and matching key. Both will be checked before any changes.');
   const file=input('Archivio cifrato|Encrypted archive','file','.age');
   const key=input('Chiave privata|Private key','file','.agekey,.txt');
   const pass=password();
   step('Verifica backup|Verify backup',async()=>{
    const archive=file.files[0];
    if(!archive.size||archive.size>1073741824||key.files[0].size>800)throw Error(errors.invalid);
    job=(await api('upload',{kind,size:archive.size,password:pass.value})).job;
    pass.value='';
    const stride=786432;
    for(let offset=0;offset<archive.size;offset+=stride){
     message(t('Caricamento|Uploading')+' '+Math.floor(100*offset/archive.size)+'%');
     await api('chunk',{offset},archive.slice(offset,offset+stride));
     await new Promise(resolve=>setTimeout(resolve,100));
    }
    await api('inspect',{job,key:await key.files[0].text()});
    const result=await wait();
    start(label+' · '+t('Conferma|Confirm'),history?
     'Integra campioni e cronistoria delle segnalazioni. I dati più recenti saranno conservati.|Merge samples and diagnostic history. Newer data will be preserved.':
     'Sostituisce nomi, schede, riferimenti e opzioni locali. Conserva le credenziali e la connessione MQTT. Il pannello si riavvierà.|Replaces names, equipment, references and local settings. Credentials and active MQTT are preserved. The panel will restart.');
    const counts=r=>[
     t('Campioni da aggiungere|Samples to add')+' · '+r.added.toLocaleString(locale),
     t('Intervalli nuovi o estesi|New or extended intervals')+' · '+(r.runs??0).toLocaleString(locale),
     t('Nuove cronistorie|New snapshots')+' · '+(r.batches??0).toLocaleString(locale)];
    const summary=document.createElement('strong');
    summary.textContent=new Date(result.created*1000).toLocaleString(locale);
    for(const line of history?[t('Campioni nel backup|Archived samples')+' · '+result.rows.toLocaleString(locale),...counts(result)]:result.names){
     summary.append(document.createElement('br'),line);
    }
    fields.append(summary);
    const confirm=password();
    step('Conferma ripristino|Confirm restore',async()=>{
     await api('apply',{job,password:confirm.value});confirm.value='';
     const result=await wait();
     show(await api('profile'));
     finish(history?t('Campioni aggiunti · |Samples added · ')+result.added.toLocaleString(locale)+' · '+counts(result).slice(1).join(' · '):
      t('Configurazione ripristinata. Ricarica la pagina.|Configuration restored. Reload the page.'));
    });
   });
  }
  modal.showModal();
 };
}
if(location.protocol==='https:'&&location.hostname)setupRecovery();
