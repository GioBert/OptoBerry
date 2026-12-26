'use strict';
// This preview is available only in the synthetic settings workspace.
window.mountDisplay=function(d){
 if(d.demo!==true||$('vd'))return;
 const open=node($('vtOpen').parentNode,'button',t('Display Vitotronic · Prova|Vitotronic display · Try it'),'vd-open');
 const dialog=node(document.body,'dialog','');dialog.id='vd';
 dialog.setAttribute('aria-labelledby','vd-title');
 dialog.innerHTML=`
 <div class="vd-head"><div><small>${t('FUNZIONE SPERIMENTALE · IN COSTRUZIONE|EXPERIMENTAL · UNDER CONSTRUCTION')}</small>
 <h2 id="vd-title">Display Vitotronic</h2></div>
 <button class="vd-close" aria-label="${t('Chiudi|Close')}">×</button></div>
 <div class="vd-meta">${t('Dati simulati · Sola lettura|Simulated data · Read only')}</div>
 <div class="vd-unit">
  <div class="vd-face"><div class="vd-label">VITOTRONIC <span>200 / WO1C</span></div>
   <div class="vd-screen" tabindex="0" role="group" aria-label="Vitotronic"></div>
  </div>
  <div class="vd-pad"></div>
 </div>
 <div class="vd-foot"><button class="vd-home">${t('Schermata base|Home screen')}</button>
 <button class="vd-return">${t('Torna a Regolazione|Back to controls')}</button></div>
 <details><summary>${t('Guida e origine dei dati|Help and sources')}</summary><p></p></details>`;
 const find=sel=>dialog.querySelector(sel);
 const screen=find('.vd-screen'),pad=find('.vd-pad');
 const days=t('Lunedì Martedì Mercoledì Giovedì Venerdì Sabato Domenica|Monday Tuesday Wednesday Thursday Friday Saturday Sunday').split(' ');
 const names={
 B1:'Vitotronic',M:'Menu',R:'Circuito risc. 1|Heating circuit 1',W:'Acqua calda|Hot water',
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
 const menus={
 M:[link('R','Riscaldamento|Heating'),link('W'),link('P'),link('I'),pending('Impostazioni|Settings'),pending('Funzionamento manuale|Manual mode')],
 R:[pending('Funzione party|Party mode'),pending('Funzione economica|Economy mode'),link('R1'),link('R2'),link('R3'),link('R4',schedule),pending('Programma ferie|Holiday program'),link('K3')],
 W:[pending('1x prod. ACS|One-off DHW'),link('W2'),pending('Orari acqua calda|Hot water schedule'),pending('Orari ricircolo|Circulation schedule'),link('W7'),pending('Riscald. elettrico|Electric heating'),pending('Avvio ottimizzato|Optimised start'),pending('Arresto ottimizzato|Optimised stop')],
 P:[pending('Orari accumulo|Buffer schedule'),pending('Riscald. elettrico|Electric heating'),pending('Rumore ridotto|Quiet hours'),pending('Orari elettrico|Electric schedule')],
 I:[link('J'),link('K'),link('L'),link('N'),pending('Protocollo d’esercizio|Operating log')],
 J:[outside,tank,['Mandata|Flow','','0105'],['Ritorno|Return','','0106'],pending('Stato impianto|System state')],
 K:[link('R3'),link('K2',schedule),[names.R1,'R1','2000'],[names.R2,'R2','2001'],link('K3'),['Pompa CR1|HC1 pump','','048D']],
 K3:[['Inclinazione|Slope','','2007'],['Scostamento|Level','','2006']],
 L:[pending('Stato di esercizio|Operating state'),pending('Orari acqua calda|Hot water schedule'),pending('Orari ricircolo|Circulation schedule'),link('L4'),['Uscita ricircolo|Circulation output','','0490'],pending('1x prod. ACS|One-off DHW')],
 L4:[[names.W2,'W2','6000'],['Sonda bollitore|Tank sensor','','010D']],
 N:[['Compressore|Compressor','','0480'],pending('Ventilatore|Fan'),['Pompa secondaria|Secondary pump','','0484'],['Valvola risc./ACS|Heating/DHW valve','','0494'],link('N1'),link('N2'),['Livello 1|Stage 1','','0488'],link('N3'),['Livello 2|Stage 2','','0489'],link('N4'),['CLA riscald.|Heating SPF','','1681'],['CLA acqua calda|DHW SPF','','1682'],['CLA totale|Overall SPF','','1680']],
 R4:days.map(day=>link('R5',day)),
 H:[['◀ ▶   Programma|◀ ▶   Program'],['▲ ▼   Temperatura|▲ ▼   Temperature'],['OK   Apri o chiudi guida|OK   Open or exit help'],['↩   Indietro|↩   Back'],['☰   Menu ampliato|☰   Extended menu'],['…   In costruzione|…   Under construction']]
 };
 const stack=[];
 let page='B1',index=0,day=0,subject='';
 const snapshot=d.archive[0];
 function read(k){
  if(k.startsWith('2')||k.startsWith('6')){
   const v=value(d.catalog[k],snapshot[k]);
   if(!Number.isFinite(v))return '—';

   return v.toLocaleString(locale)+(k==='2007'?'':k==='2006'?' K':' °C');
  }
  const [stamp,v,unit,q]=vtSamples[k]||[];
  const maxAge=k.startsWith('05')||k.startsWith('16')?86400:90;
  if(!vtPacket?.demo||!Number.isFinite(v)||!Number.isFinite(stamp)||stamp>vtPacket.now||vtPacket.now-stamp>maxAge||!['ok','status:0'].includes(q))return '—';
  if(k.startsWith('04'))return [0,1].includes(v)?(k==='0494'?t(['Riscald.|Heating','ACS|DHW'][v]):['Off','On'][v]):'—';
  return v.toLocaleString(locale)+(unit?' '+unit:'');
 }
 function go(id,label=''){
  stack.push({page,index,day,subject});
  if(page==='R4')day=index;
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
  top.setAttribute('aria-label',t(names.R3));
  const box=node(screen,'div','','vd-house');
  box.innerHTML='<svg viewBox="0 0 300 130" aria-hidden="true"><path d="M132 118V57L206 16L280 57" fill="none" stroke="currentColor" stroke-width="4"/><path d="M33 25a15 15 0 1 0 0 30 15 15 0 0 0 0-30" fill="none" stroke="currentColor" stroke-width="2"/><path d="M33 18v-8m0 52v8M11 40H3m52 0h8M17 24l-6-6m38 38 6 6M17 56l-6 6m38-38 6-6" stroke="currentColor" stroke-width="3"/></svg>';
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
   if(target)node(b,'span',target==='U'?'…':'▶');
   b.setAttribute('aria-current',String(index===n));
  });
 }

 function periods(){
  const raw=snapshot[(0x9200+day*8).toString(16).toUpperCase()]?.[1];
  return decodePeriods(raw||'')||[];
 }
 function graph(){
  const list=periods();
  const bar=node(screen,'div','','vd-chart');
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 1440 160');bar.append(svg);
  list.forEach((s,i)=>{
   const [ah,am,bh,bm,mode]=s.match(/\d+/g).map(Number);
   const a=ah*60+am,height=mode===2?150:70;
   const rect=document.createElementNS(svg.namespaceURI,'rect');
   for(const [attr,v] of Object.entries({x:a,y:160-height,width:bh*60+bm-a,height,fill:'currentColor',opacity:i===index?1:.32}))rect.setAttribute(attr,v);
   svg.append(rect);
  });
  const ticks=node(bar,'div');for(let i=0;i<=24;i+=4)node(ticks,'span',String(i));
  if(!list.length)node(screen,'div',t('Orari non disponibili|No schedule'));
  list.forEach((s,i)=>{
   const b=button(screen,(i+1)+'   '+s.split(' ')[0],()=>{index=i;paint()},'vd-row');
   node(b,'strong',t(s.endsWith('[2]')?'Normale|Normal':'Ridotto|Reduced'));
   b.setAttribute('aria-current',String(index===i));
  });
 }
 function paint(){
  screen.replaceChildren();
  const list=menus[page],chart=['R5','K2'].includes(page);
  if(page==='B1')base();
  else{
   const title=node(screen,'div',t(names[page]),'vd-title');
   if(chart){
    button(title,'◀ '+days[day].slice(0,3)+' ▶',()=>act('right'));graph();
   }else if(list){
    node(title,'small',(index+1)+' / '+list.length);rows(list);
   }else if(single[page])data(screen,single[page],'vd-number');
   else if(page==='R3')node(screen,'div',t('Riscaldamento e acqua calda|Heating and hot water'),'vd-message');
   else node(screen,'div',subject+' · '+t('Questa voce sarà disponibile in una fase successiva.|This item is planned for a later phase.'),'vd-message');
   node(screen,'div',chart?t('◀ ▶ Giorno   ▲ ▼ Fascia|◀ ▶ Day   ▲ ▼ Period'):list?hint:t('↩  Indietro|↩  Back'),'vd-hint');
  }
  const codes=[...screen.querySelectorAll('[data-sample]')].map(e=>e.dataset.sample);
  if(chart)codes.push((0x9200+day*8).toString(16).toUpperCase());
  find('details p').textContent=t('☰ apre il menu. Usa le frecce e OK oppure tocca una riga. ↩ torna indietro. I valori sono esempi della demo, indipendenti dalla macchina. — indica un dato assente o scaduto.|☰ opens the menu. Use arrows and OK or tap a row. ↩ goes back. Values are simulated. — means missing or stale.')+
   (codes.length?' '+t('Riferimenti|References')+' · '+codes.join(', '):'');
  screen.setAttribute('aria-label',t(names[page]));
  screen.focus({preventScroll:true});
 }
 function act(key){
  if(key==='back')return back();
  if(key==='menu')return root('M');
  if(key==='help')return page==='H'?back():go('H');
  const list=menus[page],delta=key==='up'||key==='left'?-1:1;
  if(page==='B1')return go(key==='ok'?'M':['left','right'].includes(key)?'R3':'R1');
  if(['R5','K2'].includes(page)){
   if(['left','right'].includes(key)){day=(day+delta+7)%7;index=0}
   if(['up','down'].includes(key))index=Math.max(0,Math.min(periods().length-1,index+delta));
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
 find('.vd-home').onclick=()=>root();
 find('.vd-close').onclick=()=>dialog.close();
 find('.vd-return').onclick=()=>{dialog.close();location.hash='vitotronic';$('vtOpen').focus()};
 open.onclick=()=>{dialog.showModal();root()};
 const refresh=()=>{
  if(dialog.open)screen.querySelectorAll('[data-sample]').forEach(el=>el.textContent=read(el.dataset.sample));
 };
 let timer;
 dialog.onclose=()=>clearInterval(timer);

 function launch(){
  if(location.hash==='#display'&&!dialog.open)open.click();
 }
 open.addEventListener('click',()=>{clearInterval(timer);timer=setInterval(refresh,1000)});
 window.addEventListener('hashchange',launch);
 dialog.addEventListener('close',()=>{if(location.hash==='#display')location.hash='vitotronic'});
 launch();
};
