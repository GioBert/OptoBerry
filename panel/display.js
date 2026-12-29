'use strict';
// Read only from the configuration page’s existing survey and event stream.
window.mountDisplay=function(d){
 const live=d.demo===false&&d.liveDisplay===true;
 if((!live&&d.demo!==true)||$('vd'))return;
 const open=node(d.archive.length||Object.keys(d.baseline).length?$('vtOpen').parentNode:$('status').parentNode,'button',live?t('Display Vitotronic · Sperimentale|Vitotronic display · Experimental'):t('Display Vitotronic · Prova|Vitotronic display · Try it'),'vd-open');
 const dialog=node(document.body,'dialog','');dialog.id='vd';
 dialog.setAttribute('aria-labelledby','vd-title');
 dialog.innerHTML=`
 <div class="vd-head"><div><small>${t('FUNZIONE SPERIMENTALE · IN COSTRUZIONE|EXPERIMENTAL · UNDER CONSTRUCTION')}</small>
 <h2 id="vd-title">Display Vitotronic</h2></div>
 <button class="vd-close" aria-label="${t('Chiudi|Close')}">×</button></div>
 <div class="vd-meta">${live?t('OptoBerry · Sola lettura|OptoBerry · Read only'):t('Dati simulati · Sola lettura|Simulated data · Read only')} <span></span></div>
 <div class="vd-shortcuts">
  <button class="vd-diag">${t('Diagnostica|Diagnostics')}</button>
  <button class="vd-alert" aria-live="polite">${t('Avvisi|Alerts')}</button>
 </div>
 <div class="vd-unit">
  <div class="vd-face"><div class="vd-label">VITOTRONIC <span>200 / WO1C</span></div>
   <div class="vd-screen" tabindex="0" role="group" aria-label="Vitotronic"></div>
  </div>
  <div class="vd-pad"></div>
 </div>
 <div class="vd-foot"><button class="vd-home">${t('Schermata base|Home screen')}</button>
 <button class="vd-return">${t('Torna a Regolazione|Back to controls')}</button></div>
 <details><summary>${t('Guida e origine dei dati|Help and sources')}</summary><p></p><ul class="vd-source"></ul></details>`;
 const find=sel=>dialog.querySelector(sel);
 const screen=find('.vd-screen'),pad=find('.vd-pad');
 const days=t('Lunedì Martedì Mercoledì Giovedì Venerdì Sabato Domenica|Monday Tuesday Wednesday Thursday Friday Saturday Sunday').split(' ');
 const names={
 D:'Diagnostica|Diagnostics',A1:'Avvisi|Alerts',A2:'Dettaglio avvisi|Alert details',
 TW:'Settimana|Week',T:'Protocollo d’esercizio|Operating log',S:'Impostazioni|Settings',S1:'Ora/data|Time/date',S2:'Lingua|Language',
 S3:'Contrasto|Contrast',S4:'Luminosità|Brightness',S5:'Comando|Control panel',S6:'Salvaschermo|Screen saver',
 S7:'Unità di temperatura|Temperature unit',S8:'Nome circuito|Circuit name',S9:'Circuito risc. 1|Heating circuit 1',
 S10:'Impostazione base|Default settings',B1:'Vitotronic',M:'Menu',R:'Circuito risc. 1|Heating circuit 1',W:'Acqua calda|Hot water',
 P:'Impianto|System',I:'Informazioni|Information',J:'Impianto|System',K:'Circuito risc. 1|Heating circuit 1',
 L:'Acqua calda|Hot water',N:'Pompa di calore|Heat pump',K3:'Curva riscaldamento|Heating curve',
 R4:'Giorni di riscaldamento|Heating days',R5:'Riscaldamento|Heating',K2:'Orari CR1|HC1 hours',
 L4:'Temperatura ACS|DHW temperature',H:'Avvertenze d’uso|Operating tips',U:'In costruzione|Under construction',
 R3:'Programma di esercizio|Operating program',R1:'Temp. nom. ambiente|Normal room target',
 R2:'Temp. amb. ridotta|Reduced room target',W2:'Temp. nominale ACS|DHW target',W7:'Temp. nominale ACS 2|DHW target 2',
 N1:'Ore compressore|Compressor hours',N2:'Avvii compressore|Compressor starts',N3:'Ore livello 1|Stage 1 hours',N4:'Ore livello 2|Stage 2 hours'
 };
 const single={R1:'2000',R2:'2001',W2:'6000',W7:'600C',N1:'0580',N2:'0500',N3:'0588',N4:'0589'};
 // Each row is a label, optional target screen and optional data key.
 const link=(id,label=names[id])=>[label,id],pending=label=>link('U',label);
 const outside=['Temperatura esterna|Outside','', '0101'],tank=['Accumulo|Buffer','','010B'];
 const schedule='Progr. oraria riscald.|Heating schedule';
 const schedules={
  R5:['R4','K2','Riscaldamento|Heating',0x9200,['','Ridotto|Reduced','Normale|Normal']],
  W4:['W3','L2','Acqua calda|Hot water',0x92e0,['','Sopra|Top','Normale|Normal']],
  W6:['W5','L3','Ricircolo|Circulation',0x9318,['','','','On']],
  P2:['P1','J4','Accumulo|Buffer','buffer',['','Sopra|Top']],
  P5:['P4','J5','Elettrico|Electric','electric',['','Stadio 1|Stage 1']],
  P7:['P6','J2','Rumore ridotto|Quiet hours','quiet',['','Stadio 1|Stage 1']]
 };
 const charts={},selectors={};
 for(const [id,entry] of Object.entries(schedules)){
  const [picker,info,title]=entry;
  names[id]=names[info]=title;
  names[picker]=t(title)+' · '+t('Giorni|Days');
  charts[id]=charts[info]=entry;
  selectors[picker]=days.map(day=>link(id,day));
 }
 Object.assign(names,{
  W8:'Elettrico ACS|DHW backup',P3:'Elettrico CR1|HC1 backup',J1:'Stato impianto|System status',
  J3:'Stato accumulo|Buffer status',L1:'Stato ACS|DHW status',K1:'Stato CR1|HC1 status',
  R10:'Inclinazione|Slope',R11:'Scostamento|Level',V:'Da verificare|Unverified'
 });
 Object.assign(single,{R10:'2007',R11:'2006'});
 const uncertain=label=>link('V',label);
 const permission=(key)=>[['Consenso|Permission','',key],['Uscita stadio 1|Stage 1 output','','0488'],['Uscita stadio 2|Stage 2 output','','0489'],['Ramo valvola|Valve branch','','0494']];
 const hcStatus=[['Programma · cod.|Program code','','B000'],['Richiesta · cod.|Demand code','','1180'],['Obiettivo ambiente|Room target','','room'],['Obiettivo mandata|Flow target','','flow'],uncertain('Regime CR1|HC1 mode')];
 const menus={
 S:[link('S1'),link('S2'),link('S3'),link('S4'),link('S7'),link('S8'),link('S10')],
 S1:[['Ora esatta|Time','','08E0'],['Data|Date','','clockDate']],
 S4:[link('S5'),link('S6')],S8:[link('S9')],
 ...selectors,W8:permission('6015'),P3:permission('7902'),R3:hcStatus,K1:hcStatus,
 J1:[['Compressore|Compressor','','0480'],['Ramo valvola|Valve branch','','0494'],['Pompa secondaria|Secondary pump','','0484'],uncertain('Regime impianto|System mode')],
 J3:[tank,uncertain('Regime accumulo|Buffer mode')],
 L1:[['Richiesta · cod.|Demand code','','1185'],['Nominale attivo|Active target','','acs'],['Sonda bollitore|Tank sensor','','010D'],['Ramo valvola|Valve branch','','0494'],uncertain('Regime ACS|DHW mode')],

 M:[link('R','Riscaldamento|Heating'),link('W'),link('P'),link('I'),link('S'),pending('Funzionamento manuale|Manual mode')],
 R:[uncertain('Funzione party|Party mode'),uncertain('Funzione economica|Economy mode'),link('R1'),link('R2'),link('R3'),link('R4',schedule),uncertain('Programma ferie|Holiday program'),link('K3')],
 W:[uncertain('1x prod. ACS|One-off DHW'),link('W2'),link('W3','Orari acqua calda|Hot water schedule'),link('W5','Orari ricircolo|Circulation schedule'),link('W7'),link('W8','Riscald. elettrico|Electric heating'),uncertain('Avvio ottimizzato|Optimised start'),uncertain('Arresto ottimizzato|Optimised stop')],
 P:[link('P1','Orari accumulo|Buffer schedule'),link('P3','Riscald. elettrico|Electric heating'),link('P6','Rumore ridotto|Quiet hours'),link('P4','Orari elettrico|Electric schedule')],
 I:[link('J'),link('K'),link('L'),link('N'),link('T'),link('D'),link('A1')],
 J:[outside,tank,['Mandata|Flow','','0105'],['Ritorno|Return','','0106'],link('J1'),link('J2','Orari silenziosi|Quiet hours'),link('J3'),link('J4','Orari accumulo|Buffer schedule'),link('J5','Orari elettrico|Electric schedule'),['Ora centralina|Controller time','','08E0']],
 K:[link('K1'),link('K2',schedule),[names.R1,'R1','2000'],[names.R2,'R2','2001'],link('K3'),['Pompa CR1|HC1 pump','','048D'],['Ambiente richiesto|Room target','','room'],['Mandata richiesta|Flow target','','flow']],
 K3:[[names.R10,'R10','2007'],[names.R11,'R11','2006']],
 L:[link('L1','Stato di esercizio|Operating state'),link('L2','Orari acqua calda|Hot water schedule'),link('L3','Orari ricircolo|Circulation schedule'),link('L4'),['Uscita ricircolo|Circulation output','','0490'],uncertain('1x prod. ACS|One-off DHW')],
 L4:[[names.W2,'W2','6000'],['Sonda bollitore|Tank sensor','','010D']],
 N:[['Compressore|Compressor','','0480'],pending('Ventilatore|Fan'),['Pompa secondaria|Secondary pump','','0484'],['Valvola risc./ACS|Heating/DHW valve','','0494'],link('N1'),link('N2'),['Livello 1|Stage 1','','0488'],link('N3'),['Livello 2|Stage 2','','0489'],link('N4'),['CLA riscald.|Heating SPF','','1681'],['CLA acqua calda|DHW SPF','','1682'],['CLA totale|Overall SPF','','1680']],

 H:[]
 };
 const observation=d.observations;
 const weeks=observation?.weeks||[];
 const preferences=observation?.settings||{};
 const settingKey={S2:'language',S3:'contrast',S5:'control',S6:'saver',S7:'unit',S9:'circuit'};
 const observed=()=>t(d.demo?'Esempio|Example':'Rilievo|Observed')+' · '+observation.day;
 const preferenceCode={S2:'7001',S7:'B200',S9:'B280'};
 let lastPreference;
 function currentPreference(){
  const code=preferenceCode[page];
  const row=live&&code&&vtPacket?.wo1c?.preferences?.[code];
  if(Array.isArray(row)&&fresh(row[0],1800)&&typeof row[1]==='string'&&row[1].trim())
   return {value:row[1],label:'Optolink · '+code+' · '+date(row[0])};
  const value=preferences[settingKey[page]];
  return {value,label:value?observed():t('Rilievo assente|No observation')};
 }
 function setting(){
  const state=currentPreference();
  lastPreference=JSON.stringify(state);
  const {value:v,label}=state;
  if(!v)return node(screen,'div',label,'vd-message');
  node(screen,'div',label,'vd-note');
  if(['S3','S5','S6'].includes(page)){
   const level={below:'Poco sotto metà|Just below half',middle:'A metà|Halfway',above:'Oltre metà|Above half'};
   node(screen,'div',t(level[v]),'vd-message');
  }else if(page==='S7'||page==='S2'){
   const choices=page==='S7'?['C','F']:[v];
   const languages={IT:'Italiano',HR:'Hrvatski',LV:'Latviešu',LT:'Lietuvių',EN:'English',C:'Celsius',F:'Fahrenheit'};
   for(const code of choices){
    const row=node(screen,'div',(code===v?'☑ ':'☐ ')+(languages[code]||code),'vd-choice');
    node(row,'span',(page==='S7'?'°':'')+code);
   }
  }else node(screen,'div',v,'vd-message');
 }
 function weekDetail(title){
  const [cw,tin,tout,hp1,hp2,ac,nc]=weeks[stack.at(-1).index];
  node(title,'span','CW '+cw);
  node(screen,'div',observed(),'vd-note');
  const box=node(screen,'div','','vd-pairs');
  for(const [name,value] of [['T.in',tin],['T.out',tout],['HP1',hp1],['HP2',hp2],['AC',ac],['NC',nc]]){
   const temp=name.startsWith('T.');
   const cell=node(box,'div',name);
   node(cell,'strong',temp?value.toLocaleString(locale,{minimumFractionDigits:1,maximumFractionDigits:1})+' °C':value+' h');
  }
 }
 function logbook(){
  if(!weeks.length)return node(screen,'div',t('Protocollo non disponibile|No log available'),'vd-message');
  node(screen,'div',observed(),'vd-note');
  const grid=node(screen,'div','','vd-logbook');
  const columns=['CW','T.in','T.out','HP1','HP2','AC','NC'];
  const header=node(grid,'div','','vd-week');
  columns.forEach(label=>node(header,'span',label));
  const first=Math.floor(index/4)*4;
  weeks.slice(first,first+4).forEach((row,i)=>{
   const b=button(grid,'',()=>{index=first+i;go('TW')},'vd-week');
   b.setAttribute('aria-current',String(first+i===index));
   row.forEach((v,j)=>node(b,'span',j===1||j===2?v.toLocaleString(locale,{minimumFractionDigits:1,maximumFractionDigits:1}):String(v)));
  });
 }
 function helpFor(id){
  const shortcuts=['◀ ▶   Programma|◀ ▶   Program','▲ ▼   Temperatura|▲ ▼   Temperature','OK   Apri il menu|OK   Open menu','? lungo · Diagnostica|Hold ? · Diagnostics'];
  const common=['▲ ▼   Scorri|▲ ▼   Scroll','OK   Apri dettaglio|OK   Open details','↩   Indietro|↩   Back','☰   Menu ampliato|☰   Extended menu','—   Dato non disponibile|—   Data unavailable','…   Voce da verificare|…   Check on controller'];
  let tips=[];
  if(id==='B1')tips=shortcuts;
  else if(id==='T'||id==='TW')tips=['CW · Settimana|CW · Week','T.in / T.out · °C','HP1 / HP2 / AC / NC · h','▲ ▼   Una settimana|▲ ▼   One week','◀ ▶   Quattro settimane|◀ ▶   Four weeks','Rilievo senza anno CW|No year assigned to CW'];
  else if(id==='R2')tips=['Circuito risc. 1|Heating circuit 1','Nominale ridotto|Reduced setting','Vale in regime ridotto|For reduced mode','Non è una misura|Not a measurement'];
  else if(id==='D')tips=['◀ ▶   Cambia pagina|◀ ▶   Change page','▼   Circuito o utenze|▼   Circuit or loads','▲   Generatori|▲   Generators','OK   Indietro|OK   Back'];
  else if(id.startsWith('A'))tips=['Stato dai blocchi attivi|State from signal blocks','Memoria separata|Separate stored code','Verifica sul dispositivo|Check on controller'];
  else if(id.startsWith('S'))tips=['Orologio centralina|Controller clock','Optolink o rilievo datato|Optolink or dated record','Nessuna modifica|Read only'];
  else if(charts[id])tips=['◀ ▶   Cambia giorno|◀ ▶   Change day','▲ ▼   Scegli fascia|▲ ▼   Select period','Fascia ≠ stato attivo|Period ≠ actual state'];
  else if(single[id])tips=[names[id],'Consulta fonte e ora|See source and time','Sola lettura|Read only'];
  return [...tips,...(tips.length?common.slice(2):common)].map(label=>[label]);
 }
 const stack=[];
 let page='B1',index=0,day=0,subject='';
 const snapshot=d.archive[0]||{};
 const elapsed=()=>live?Math.floor((Date.now()-vtReceived)/1000):0;
 const connected=()=>vtPacket?.demo===d.demo&&Number.isFinite(vtPacket.now)&&elapsed()>=0&&elapsed()<16;
 const loaded=Date.now();
 function fresh(stamp,limit,setting=false){
  if(!live&&setting)return true;
  const now=setting?d.now+Math.floor((Date.now()-loaded)/1000):vtPacket?.now+elapsed();
  return Number.isFinite(stamp)&&(setting||connected())&&now>=stamp&&now-stamp<=limit;
 }
 const isTarget=k=>k==='room'||k==='flow';
 const isSetting=k=>k.startsWith('9')||['2006','2007'].includes(k)||(!live&&['2000','2001','6000','600C'].includes(k));
 // Decode the calendar date independently of the controller's weekday encoding.
 function controllerTime(){
  const [stamp,,,q,raw]=vtSamples['08E0']||[];
  if(!fresh(stamp,130)||q!=='raw'||!/^\d{16}$/.test(raw))return null;
  const [c,y,m,d,,h,min,s]=raw.match(/../g).map(Number);
  const date=new Date(Date.UTC(c*100+y,m-1,d));
  if(c!==20||date.getUTCMonth()!==m-1||date.getUTCDate()!==d||h>23||min>59||s>59)return null;
  return {day:(date.getUTCDay()+6)%7,minutes:h*60+min,date:date.toLocaleDateString(locale,{timeZone:'UTC'})};
 }
 const probes={ '160D':'°C','01C3':'°C',B404:'°C',B434:'K',B40B:'K' };
 const refrigerant='Circuito R410A|R410A circuit';
 const instruments=[
  ['Generatori|Generators',['Compressore|Compressor','0480'],['Pompa secondaria|Secondary pump','0484'],['Mandata|Flow','0105'],['Ritorno|Return','0106']],
  ['Utilizzatori|Loads',['ACS nominale|DHW target','6000'],['Bollitore|Cylinder','010D'],['Accumulo|Buffer','010B'],['Ambiente richiesto|Room target','room']],
  [refrigerant,['Alta pressione|High pressure','B411'],['Bassa pressione|Low pressure','B410'],['Condensazione|Condensing','0E12'],['Evaporazione|Evaporating','0E10']],
  [refrigerant,['Gas caldo|Hot gas','0E1B'],['Aspirazione|Suction','011E'],['Liquido|Liquid','B404'],['Mandata primaria|Primary flow','01C3']],
  [refrigerant,['Surrisc. effettivo|Superheat','B434'],['Surrisc. nominale|Target superheat','B40B'],['Mandata acqua|Water flow','0105'],['Ritorno acqua|Water return','0106']],
  ['Temperature|Temperatures',['Esterna|Outside','0101'],['Esterna media|Mean outside','160D'],['Mandata richiesta|Flow target','flow'],['ACS attiva · nom.|Active DHW target','acs']]
 ];
 function diagnostics(title){
  const [, ...fields]=instruments[index];
  const controls=node(title,'div','','vd-days');
  button(controls,'◀',()=>act('left')).ariaLabel=t('Pagina precedente|Previous page');
  node(controls,'span',(index+1)+'/'+instruments.length);
  button(controls,'▶',()=>act('right')).ariaLabel=t('Pagina successiva|Next page');
  for(const [label,k] of fields)data(node(screen,'div',t(label),'vd-reading'),k);
 }
 const blocks=['0700','0704','0708'];
 function rawSample(k){
  const row=vtSamples[k];
  return fresh(row?.[0],70)&&row[3]==='raw'&&typeof row[4]==='string'&&
   row[4].length===(k==='0710'?18:64)&&/^[0-9a-f]+$/i.test(row[4])?row[4].toUpperCase():null;
 }
 function signal(){
  // The shared panel classifier owns the meaning and priority of current bits.
  const alert=vtPacket?.alert;
  if(!connected()||!blocks.every(rawSample)||typeof alert?.active!=='boolean')return null;
  return alert;
 }
 function alertsView(){
  if(live)find('.vd-meta span').textContent=connected()?' · '+date(vtPacket.now):t(' · Flusso assente| · Feed offline');
  const alert=signal();
  const status=!alert?t('Dati avvisi assenti|Alert data unavailable'):alert.active?
   t('Segnali attivi|Active signals')+' · '+alert.count:t('Nessun segnale attivo|No active signal');
  const badge=find('.vd-alert');
  const caption=alert?.active?'⚠ '+alert.code+' · '+status:t('Avvisi|Alerts')+(alert?'':' · ?');
  if(badge.textContent!==caption)badge.textContent=caption;
  badge.dataset.state=alert?.active?'active':alert?'clear':'unknown';
  if(page!=='A1'&&page!=='A2')return;
  const summary=alert?.active?alert.code+' · '+(en?alert.en:alert.it):status;
  if(page==='A1'){
   find('.vd-summary').textContent=summary;
   find('.vd-count').textContent=alert?.active?status:t('Stato corrente|Current status');
  }else{
   const codes=alert?.active?alert.codes.split(','):[];
   index=Math.min(index,Math.max(0,codes.length-1));
   find('.vd-summary').textContent=index===0?summary:t('Messaggio da verificare|Check controller message');
   find('.vd-code').textContent=codes.length?(index+1)+'/'+codes.length+' · '+codes[index]:'—';
   find('.vd-hint').textContent=codes.length>1?t('▲ ▼ Codici · ↩ Indietro|▲ ▼ Codes · ↩ Back'):t('↩  Indietro|↩  Back');
  }
 }
 function alertScreen(){
  if(page==='A1')node(screen,'div','','vd-count');
  node(screen,'div','','vd-summary');
  if(page==='A1'){
   data(node(screen,'div',t('Ultimo in memoria|Last stored'),'vd-reading'),'0710');
   button(screen,t('Dettaglio  ▶|Details  ▶'),()=>go('A2'),'vd-row').setAttribute('aria-current','true');
  }else{
   node(screen,'div','','vd-code');
   data(node(screen,'div',t('Compressore|Compressor'),'vd-reading'),'0480');
   if(d.portable)node(screen,'div',t('Demo offline|Offline demo'),'vd-count');
   else{
    const link=node(screen,'a',t('Apri Messaggi ↗|Open messages ↗'),'vd-log');
    link.href='/#events';link.target='_blank';link.rel='noopener noreferrer';
   }
  }
 }
 const extra=k=>Object.hasOwn(probes,k)||['acs','1180','1185'].includes(k);
 function extended(k){
  if(k==='08E0'){
   const now=controllerTime();
   return now?days[now.day].slice(0,3)+' '+hhmm(now.minutes):'—';
  }
  const [stamp,v]=vtPacket?.wo1c?.extra?.[k]||[];
  if(!fresh(stamp,k==='160D'?300:180)||!Number.isFinite(v))return '—';
  if(Object.hasOwn(probes,k))return v>-100&&v<200?v.toLocaleString(locale)+' '+probes[k]:'—';
  if(k==='acs')return v>0&&v<100?v.toLocaleString(locale)+' °C':'—';
  return Number.isInteger(v)&&v>=0&&v<=254?String(v):'—';
 }
 function read(k){
  if(k==='clockDate')return controllerTime()?.date||'—';
  if(k==='0710')return rawSample(k)?.slice(0,2)||'—';
  if(extra(k)||k==='08E0')return extended(k);
  if(isTarget(k)){
   const group=vtPacket?.wo1c;
   return fresh(group?.at,120)&&Number.isFinite(group[k])
    ?group[k].toLocaleString(locale)+' °C':'—';
  }
  if(isSetting(k)){
   if(!fresh(snapshot[k]?.[0],90000,true)||!d.catalog[k]||!/^[a-f0-9]{4}$/i.test(snapshot[k]?.[1]))return '—';
   const v=value(d.catalog[k],snapshot[k]);
   if(!Number.isFinite(v))return '—';

   return v.toLocaleString(locale)+(k==='2007'?'':k==='2006'?' K':' °C');
  }
  const row=vtSamples[k];
  if(!Array.isArray(row))return '—';
  const [stamp,v,unit,q]=row;
  const maxAge=/^(B41[01]|0E1[02B]|011E)$/.test(k)?40:k==='0480'?20:/^(05|16)/.test(k)?610:/^[267B]/.test(k)?130:['0101','010B'].includes(k)?70:30;
  if(!fresh(stamp,maxAge)||!Number.isFinite(v)||!['ok','status:0'].includes(q))return '—';
  if(k==='6015'||k==='7902')return [0,1].includes(v)?t(['☐ No|☐ No','☑ Sì|☑ Yes'][v]):'—';
  if(k==='B000')return Number.isInteger(v)&&v>=0&&v<255?String(v):'—';
  if(k.startsWith('04'))return [0,1].includes(v)?(k==='0494'?t(['Riscald.|Heating','ACS|DHW'][v]):['Off','On'][v]):'—';
  return v.toLocaleString(locale)+(unit?' '+unit:'');
 }
 function go(id,label=''){
  stack.push({page,index,day,subject});
  if(id==='H')menus.H=helpFor(page);
  if(charts[id])day=selectors[page]?index:controllerTime()?.day??0;
  page=id;index=0;subject=label;paint();
 }
 function back(){
  if(!stack.length)return;
  ({page,index,day,subject}=stack.pop());paint();
 }
 function root(id='B1'){
  stack.length=0;page='B1';index=day=0;subject='';
  if(id==='B1')paint();else go(id);
 }
 const hint='▲ ▼  '+t('Seleziona|Select');
 function button(parent,label,fn,cls=''){
  const b=node(parent,'button',label,cls);b.onclick=fn;return b;
 }
 function data(parent,key,cls=''){
  const el=node(parent,'strong',read(key),cls);el.dataset.sample=key;
 }
 function base(){
  const top=button(screen,'',()=>go('R3'),'vd-mode');
  top.innerHTML='<span>◀</span><svg viewBox="0 0 84 30" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="4"><path d="M3 9v14m0-7h25q5 0 5 6v5M16 16V6M9 6h14M46 4h34v22H46zM53 4v22m7-22v22m7-22v22m7-22v22"/></svg><span>▶</span>';
  if(live)top.textContent=t('◀  Programma  ▶|◀  Program  ▶');
  top.setAttribute('aria-label',t(names.R3));
  const box=node(screen,'div','','vd-house');
  box.innerHTML='<svg viewBox="0 0 300 130" aria-hidden="true"><path d="M132 118V57L206 16L280 57" fill="none" stroke="currentColor" stroke-width="4"/><path d="M33 25a15 15 0 1 0 0 30 15 15 0 0 0 0-30" fill="none" stroke="currentColor" stroke-width="2"/><path d="M33 18v-8m0 52v8M11 40H3m52 0h8M17 24l-6-6m38 38 6 6M17 56l-6 6m38-38 6-6" stroke="currentColor" stroke-width="3"/></svg>';
  if(live){
   const [,bulb,rays]=box.querySelectorAll('path');
   bulb.setAttribute('d','M29 43V23a5 5 0 0 1 10 0v20a10 10 0 1 1-10 0Z');
   rays.setAttribute('d','M34 33v19m11-25h6m-6 7h6');
  }
  data(box,'0101','vd-ext');
  const room=button(box,'',()=>go('R1'),'vd-room');
  room.setAttribute('aria-label',t(names.R1));data(room,'2000');node(room,'span','▲\n▼');
  const line=node(screen,'div',t('Temp. di mandata|Flow temperature'),'vd-flow');data(line,'0105');
 }
 function rows(list){
  const first=Math.max(0,index-3);
  list.slice(first,first+4).forEach(([name,target,k],i)=>{
   const n=first+i;
   const b=button(screen,t(name),()=>{index=n;act('ok')},'vd-row');
   if(k)data(b,k);
   if(target)node(b,'span',['U','V'].includes(target)?'…':'▶');
   b.setAttribute('aria-current',String(index===n));
  });
 }

 function hhmm(m){
  return [Math.floor(m/60),m%60].map(n=>String(n).padStart(2,'0')).join(':');
 }
 function calendar(){
  const [,info,,base,labels]=charts[page];
  const reference=typeof base==='string';
  const loop=base===0x9318;
  const key=reference?base:(base+day*8).toString(16).toUpperCase();
  const group=vtPacket?.demo===d.demo?vtPacket.wo1c:null;
  const [stamp,raw]=loop?[group?.week_at,group?.week?.[day]]:snapshot[key]||[];
  const result={key,stamp,slots:[],reference,info:page===info};
  if(reference){
   result.stamp=d.display?.day;
   if(day===0&&result.stamp)result.slots=d.display[key]||[];
  }else if(fresh(stamp,90000,!loop)&&typeof raw==='string'&&/^[a-f0-9]{48}$/i.test(raw)){
   const blocks=loop?circulationSlots(raw):raw.match(/.{6}/g);
   const minutes=x=>(x>>3)*60+(x&7)*10;
   for(const block of blocks){
    if(block==='000000')continue;
    const [a,b,n]=block.match(/../g).map(x=>parseInt(x,16));
    if(a>=b||b>192||(a&7)>5||(b&7)>5||!labels[n]){
     result.slots=[];result.invalid=true;break;
    }
    result.slots.push([minutes(a),minutes(b),n]);
   }
  }
  result.labels=labels;
  return result;
 }
 let chartState;
 function graph(){
  const plan=calendar(),list=plan.slots;
  chartState=JSON.stringify(plan);
  index=Math.max(0,Math.min(index,list.length-1));
  if(plan.reference)node(screen,'div',plan.stamp&&day===0?t('Rilievo · |Observed · ')+plan.stamp:t('Solo lunedì, se rilevato|Monday observation only'),'vd-note');
  if(!list.length){
   node(screen,'div',plan.invalid?t('Fasce da verificare|Check periods'):t('Orari non disponibili|No schedule'),'vd-message');
   return;
  }
  const bar=node(screen,'div','','vd-chart');
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 1440 150');bar.append(svg);
  function rect(x,y,width,height,opacity){
   const el=document.createElementNS(svg.namespaceURI,'rect');
   for(const [attr,v] of Object.entries({x,y,width,height,fill:'currentColor',opacity}))el.setAttribute(attr,v);
   svg.append(el);return el;
  }
  // Separate lanes preserve overlapping periods without assuming priority.
  const step=150/list.length;
  list.forEach(([a,b],i)=>rect(a,i*step,b-a,step-5,i===index?1:.45));
  const ticks=node(bar,'div');for(let i=0;i<=24;i+=4)node(ticks,'span',String(i));
  if(plan.info&&!plan.reference){
   rect(0,0,9,150,1).classList.add('vd-now');
   timeMarker();
  }
  const count=plan.reference?2:3,first=Math.max(0,index-count+1);
  list.slice(first,first+count).forEach(([a,b,n],offset)=>{
   const i=first+offset;
   const btn=button(screen,(i+1)+'   '+hhmm(a)+'–'+hhmm(b),()=>{index=i;paint()},'vd-row');
   node(btn,'strong',plan.labels[n]?t(plan.labels[n]):t('Fase |Phase ')+n);
   btn.setAttribute('aria-current',String(index===i));
  });
 }
 function timeMarker(){
  const marker=find('.vd-now');
  if(!marker)return;
  const now=controllerTime();
  marker.setAttribute('visibility',now?.day===day?'visible':'hidden');
  marker.setAttribute('x',now?.minutes||0);
 }
 function curve(){
  const ref=d.display;
  if(!ref?.curve)return;
  node(screen,'div',t('Rilievo · |Observed · ')+ref.day,'vd-note');
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 360 96');
  svg.classList.add('vd-curve');
  const points=ref.curve.map((v,i)=>[26+i*77,68-v*0.52]);
  const line=document.createElementNS(svg.namespaceURI,'polyline');
  for(const [k,v] of Object.entries({points:points.join(' '),fill:'none',stroke:'currentColor','stroke-width':2}))line.setAttribute(k,v);
  svg.append(line);
  points.forEach(([x,y],i)=>{
   for(const [value,h] of [[ref.curve[i],y-6],[20-10*i,91]]){
    const text=document.createElementNS(svg.namespaceURI,'text');
    text.setAttribute('x',x);text.setAttribute('y',h);
    text.setAttribute('text-anchor','middle');text.setAttribute('fill',h===91?'#ffdf91':'currentColor');
    text.textContent=value+'°';svg.append(text);
   }
  });
  screen.append(svg);
 }
 function paint(){
  screen.replaceChildren();
  const list=menus[page],chart=charts[page];
  if(page==='B1')base();
  else{
   const title=node(screen,'div',t(page==='D'?instruments[index][0]:names[page]),'vd-title');
   if(page==='TW')weekDetail(title);
   else if(page==='T'){
    if(weeks.length)node(title,'small',(index+1)+'/'+weeks.length);
    logbook();
   }else if(settingKey[page])setting();
   else if(page==='S10')node(screen,'div',t('Ripristino non disponibile in sola lettura.|Reset unavailable in read-only mode.'),'vd-message');
   else if(page==='D')diagnostics(title);
   else if(page==='A1'||page==='A2')alertScreen();
   else if(chart){
    const controls=node(title,'div','','vd-days');
    button(controls,'◀',()=>act('left')).setAttribute('aria-label',t('Giorno precedente|Previous day'));
    node(controls,'span',days[day].slice(0,3));
    button(controls,'▶',()=>act('right')).setAttribute('aria-label',t('Giorno successivo|Next day'));
    graph();
   }else if(list){
    node(title,'small',(index+1)+' / '+list.length);rows(list);
   }else if(page==='R10'||page==='R11'){
    data(screen,single[page],'vd-parameter');curve();
   }else if(single[page])data(screen,single[page],'vd-number');
   else if(page==='V')node(screen,'div',subject+t(' · Stato non confermato. Verifica sulla centralina.| · State unconfirmed. Check the controller.'),'vd-message');
   else node(screen,'div',subject+' · '+t('Questa voce sarà disponibile in una fase successiva.|This item is planned for a later phase.'),'vd-message');
   node(screen,'div',page==='T'&&weeks.length?t('▲ ▼ CW  ◀ ▶ Pag.  OK Zoom|▲ ▼ CW  ◀ ▶ Page  OK Zoom'):page==='H'?t('▲ ▼ Scorri · OK Esci|▲ ▼ Scroll · OK Exit'):page==='D'?t(index>=2&&index<=4?'◀ ▶ Pagine · ▼ Utenze|◀ ▶ Pages · ▼ Loads':'◀ ▶ Pagine · ▼ Circuito|◀ ▶ Pages · ▼ Circuit'):page==='A1'?t('OK  Dettaglio|OK  Details'):chart?t('◀ ▶ Giorno   ▲ ▼ Fascia|◀ ▶ Day   ▲ ▼ Period'):list?hint:t('↩  Indietro|↩  Back'),'vd-hint');
  }
  alertsView();
  const codes=[...screen.querySelectorAll('[data-sample]')].map(e=>e.dataset.sample);
  if(chart){
   const plan=calendar();
   codes.push(plan.key);
   if(plan.info&&!plan.reference)codes.push('08E0');
  }
  if(page==='S1')codes.pop();
  if(page==='A1'||page==='A2')codes.push(...blocks);
  find('details p').textContent=t('☰ apre il menu. Usa le frecce e OK oppure tocca una riga. ↩ torna indietro. — indica un dato assente o scaduto.|☰ opens the menu. Use arrows and OK or tap a row. ↩ goes back. — means missing or stale.')+
   (['T','TW'].includes(page)?t(' Trascrizione del display. CW indica la settimana, T.in e T.out sono in °C, le altre colonne in ore. Anno e significato dei singoli canali da confermare. Nessun aggiornamento automatico.| Controller transcription. CW is the week, T.in and T.out are in °C, other columns in hours. Year and channel meanings are unconfirmed. No automatic updates.'):'')+
   (settingKey[page]?t(' Lingua, unità e nome circuito usano Optolink se la lettura è valida entro 30 minuti. Altrimenti compare il rilievo datato, se presente. Le barre sono indicative. La lingua del pannello è indipendente.| Language, unit and circuit name use Optolink readings up to 30 minutes old, falling back to a dated observation when available. Bars are approximate. Panel language is independent.'):'')+
   (page==='B1'?t(' Tieni premuto ? per la diagnostica.| Hold ? for diagnostics.'):'')+
   (page==='D'?t(' Misure acquisite in istanti diversi. Le uscite sono comandi. Le percentuali non confermate sono omesse.| Samples may differ in time. Outputs are commands. Unconfirmed percentages are omitted.'):'')+
   (page==='A1'||page==='A2'?t(' Verifica sulla centralina. La memoria non indica un avviso attivo. L’assenza di segnali non prova la risoluzione di un guasto. Il dettaglio mostra fino a 20 codici e la descrizione prioritaria.| Check the controller. Stored codes do not indicate active alerts. No signal does not prove a fault has been resolved. Details show up to 20 codes and the highest priority description.'):'')+
   (['R10','R11'].includes(page)?t(' Parametro dal rilievo giornaliero. Il grafico, se disponibile, riporta solo i punti del display alla data indicata. In giallo la temperatura esterna, in bianco la mandata.| Daily setting. The optional graph shows only the dated controller points. Yellow is outside temperature, white is flow.'):'')+
   (live&&page==='B1'?t(' In casa è indicato il nominale normale. La mandata può servire anche il bollitore.| The house shows the normal setting. Flow may also serve the cylinder.'): '')+
   (chart?t(' Ogni riga è una fascia programmata. La selezione non indica attività o priorità. La linea gialla indica l’ora della centralina nel giorno corrispondente.| Each row is a scheduled period. Selection does not imply activity or priority. The yellow line shows controller time on the matching day.'):'')+
   (['R3','K1','L1'].includes(page)?t(' Codici grezzi. La richiesta non identifica il regime attivo.| Raw codes. Demand does not identify the active mode.'):'')+
   (['P3','W8'].includes(page)?t(' Il consenso è specifico del servizio. Le uscite sono comuni ai due servizi e non misurano il consumo.| Permission applies to this service. Shared outputs do not measure consumption.'):'')+
   (live&&['K','L','N'].includes(page)?t(' Le uscite indicano comandi della centralina. Verifica lo stato fisico sul posto.| Outputs reflect controller commands. Check physical operation on site.'): '')+
   (page==='K'?t(' La richiesta segue la regolazione. I nominali normale e ridotto sono impostazioni.| Targets follow the controller. Normal and reduced temperatures are settings.'):'');
  const source=find('.vd-source');
  source.replaceChildren();
  for(const k of codes)node(source,'li').dataset.origin=k;
  sources();
  screen.setAttribute('aria-label',t(names[page]));
  screen.focus({preventScroll:true});
 }
 function sources(){
  for(const el of find('.vd-source').children){
   const k=el.dataset.origin;
   if(charts[page]&&k!=='08E0'){
    const plan=calendar();
    const label=plan.reference?t('Rilievo del lunedì|Monday observation'):t('Programma|Schedule')+' · '+k;
    const when=plan.reference?plan.stamp:Number.isFinite(plan.stamp)?date(plan.stamp):null;
    el.textContent=[label,when||'—'].join(' · ')+(plan.slots.length?'':t(' · Non disponibile| · Unavailable'));
    continue;
   }
   const stamp=isSetting(k)?snapshot[k]?.[0]:vtPacket?.demo!==d.demo?null:extra(k)?vtPacket?.wo1c?.extra?.[k]?.[0]:isTarget(k)?vtPacket?.wo1c?.at:vtSamples[k]?.[0];
   const available=blocks.includes(k)?!!rawSample(k):read(k)!=='—';
   const code=k==='acs'?'1185 [4–5]':k==='room'?'1280 + 1180':k==='flow'?'1280 + 1800':k;
   const label=live?t(isSetting(k)?'Rilievo giornaliero|Daily survey':'Campione|Sample'):t(isSetting(k)?'Configurazione demo|Demo settings':'Campione demo|Demo sample');
   const when=Number.isFinite(stamp)?date(stamp):'—';
   el.textContent=[label,code,when].join(' · ')+(available?'':t(' · Non disponibile| · Unavailable'));
  }
 }
 function act(key){
  if(key==='back')return back();
  if(key==='menu')return root('M');
  if(key==='help')return page==='H'?back():go('H');
  const list=menus[page],delta=key==='up'||key==='left'?-1:1;
  if(page==='T'&&weeks.length){
   if(key==='ok')return go('TW');
   const step=['left','right'].includes(key)?4:1;
   index=Math.max(0,Math.min(weeks.length-1,index+delta*step));
   return paint();
  }
  if(page==='D'){
   if(key==='ok')return back();
   if(key==='down'){
    if(index<2||index===5){
     if(stack.at(-1)?.page!=='D')stack.push({page,index,day,subject});
     index=2;
    }else{
     if(stack.at(-1)?.page==='D')stack.pop();
     index=1;
    }
   }else if(key==='up')index=0;
   else index=(index+delta+instruments.length)%instruments.length;
   return paint();
  }
  if(page==='A1')return key==='ok'||key==='right'?go('A2'):key==='left'?back():undefined;
  if(page==='A2'){
   if(key==='left'||key==='ok')return back();
   index=Math.max(0,index+delta);return alertsView();
  }
  if(page==='B1')return go(key==='ok'?'M':['left','right'].includes(key)?'R3':'R1');
  if(charts[page]){
   if(['left','right'].includes(key)){day=(day+delta+7)%7;index=0}
   if(['up','down'].includes(key))index=Math.max(0,Math.min(calendar().slots.length-1,index+delta));
  }else if(key==='ok'||key==='right'){
   if(!list||page==='H')return back();
   const [label,target]=list[index];
   if(target)return go(target,t(label));
  }else if(key==='left')return back();
  else if(list)index=Math.max(0,Math.min(list.length-1,index+delta));
  paint();
 }
 const keys={ArrowUp:'up',ArrowDown:'down',ArrowLeft:'left',ArrowRight:'right',Enter:'ok',Backspace:'back','?':'help',m:'menu'};
 for(const [key,icon,label] of [
  ['back','↩','Indietro|Back'],['menu','☰','Menu'],['up','▲','Su|Up'],['left','◀','Sinistra|Left'],
  ['ok','OK','OK'],['right','▶','Destra|Right'],['down','▼','Giù|Down'],['help','?','Aiuto|Help']]){
  const b=button(pad,icon,()=>act(key),'vd-'+key);
  b.setAttribute('aria-label',t(label));b.title=t(label);
 }
 dialog.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||!Object.hasOwn(keys,e.key))return;
  if(e.key==='Enter'&&e.target!==screen)return;
  e.preventDefault();act(keys[e.key]);
 });
 find('.vd-diag').onclick=()=>{if(page!=='D')go('D')};
 find('.vd-alert').onclick=()=>{if(page!=='A1'&&page!=='A2')go('A1')};
 const helpButton=find('.vd-help');
 let hold,held=false;
 helpButton.onpointerdown=()=>{
  held=false;
  if(page==='B1')hold=setTimeout(()=>{held=true;go('D')},700);
 };
 helpButton.onpointercancel=helpButton.onpointerleave=helpButton.onpointerup=()=>clearTimeout(hold);
 helpButton.onclick=()=>{if(!held)act('help');held=false};
 find('.vd-home').onclick=()=>root();
 find('.vd-close').onclick=()=>dialog.close();
 find('.vd-return').hidden=!d.archive.length&&!Object.keys(d.baseline).length;
 find('.vd-return').onclick=()=>{dialog.close();location.hash='vitotronic';$('vtOpen').focus()};
 open.onclick=()=>{dialog.showModal();root()};
 const refresh=()=>{
  if(!dialog.open)return;
  alertsView();
  if(charts[page]){
   if(chartState!==JSON.stringify(calendar()))paint();
   else timeMarker();
  }
  if(preferenceCode[page]&&lastPreference!==JSON.stringify(currentPreference()))paint();
  if(find('details').open)sources();
  if(dialog.open)screen.querySelectorAll('[data-sample]').forEach(el=>el.textContent=read(el.dataset.sample));
 };
 let timer;
 dialog.onclose=()=>clearInterval(timer);

 function launch(){
  if(location.hash==='#display'&&!dialog.open)open.click();
 }
 open.addEventListener('click',()=>{clearInterval(timer);refresh();timer=setInterval(refresh,1000)});
 window.addEventListener('hashchange',launch);
 dialog.addEventListener('close',()=>{if(location.hash==='#display')location.hash='vitotronic'});
 launch();
};
