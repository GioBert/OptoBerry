'use strict';
document.getElementById('year5').textContent=new Date().getFullYear();
const $=id=>document.getElementById(id);
const all=s=>[...document.querySelectorAll(s)];
const put=(el,text)=>{if(el.textContent!==String(text)) el.textContent=text};
const words={
network:'Sinottico|Schematic',floor:'Circuito 1|Circuit 1',buffer:'Accumulo|Buffer',cylinder:'Bollitore|DHW tank',lower:'Sonda|Sensor',
use:'Utenze ACS|Hot taps',cmd1:'Pompa CR1|HC1 pump',recirc:'Ricircolo|Circulation',zonePump:'Pompa circuito 1|Circuit 1 pump',frequency:'Frequenza|Frequency',
branch:'Deviatrice|Diverter',passHot:'Bypass mandata · NC|Supply bypass · NC',passCold:'Bypass ritorno · NC|Return bypass · NC',bypasses:'Bypass NC · da progetto|NC bypasses · design',
pathHot:'Mandata selezionata|Selected supply',pathCold:'Ritorno|Return',pathUnknown:'Bypass e ricircolo da verificare|Unverified bypasses and recirculation',
networkNote:'Tocca un valore per il dettaglio. Le uscite indicano comandi, la portata non è misurata. NC = normalmente chiuso da progetto.|Select a reading for details. Outputs show commands. Flow is not measured. NC = normally closed by design.',
inventory:'Schede componenti|Equipment details',
energy:'Energia|Energy',config:'Configurazione|Configuration',
plant:'Impianto|Plant',trend:'Andamento|Trends',events:'Messaggi|Messages',system:'Sistema|System',
tech:'Dettagli tecnici|Technical view',diagram:'Schema funzionale|Functional diagram',
outside:'Esterno|Outside',comp:'Compressore|Compressor',flow:'Mandata|Supply',back:'Ritorno|Return',
heat:'Riscaldamento|Heating',water:'Acqua calda|Hot water',target:'Obiettivo|Target',
electric:'Assorbimento compressore|Compressor input',waterpower:'16A1 · grezzo|16A1 · raw',defrost:'Possibile sbrinamento|Possible defrost',thermal:'Termica C1|C1 output',
pump:'Pompa secondaria|Secondary pump',delta:'Salto termico|Temperature difference',table:'Dati del grafico|Chart data',
channels:'Registri Optolink|Optolink registers',feed:'Aggiornamento delle misure|Reading updates',
legend:'A · riscontro specifico   /   B · da catalogo   /   C · da confermare. Tocca una voce per vedere fonte e qualità.|A · cross-checked   /   B · catalogue   /   C · provisional. Select a row for sources and quality.',
explore:'Apri andamento|View trends',
waiting:'In attesa di dati|Waiting for data',lost:'Connessione interrotta|Disconnected',
fresh:'In diretta|Live',partial:'Dati parziali|Partial data',unknown:'Stato incerto|Uncertain state',
none:'Nessun confronto|No comparison',live:'Dati aggiornati|Fresh readings',
see:'Ultima misura|Last sample',age:'Età|Age',period:'Intervallo|Interval',
old:'Non aggiornato|Stale',quality:'Qualità|Quality',data:'Campioni disponibili|Available readings',
warn:'Le misure mancanti o scadute sono indicate con un trattino. Verifica lettore e collegamento Optolink.|Missing or stale readings appear as dashes. Check the reader and Optolink connection.',
error:'Storico non disponibile|History unavailable',empty:'Nessun campione nel periodo|No samples in this interval',
idle:'Compressore spento|Compressor off',hour:'Ora|Time',raw:'Byte ricevuti|Received bytes',
historical:'Codice memorizzato|Stored code',noalarm:'I blocchi a zero non escludono guasti. Per confermare un allarme attivo consulta il display della macchina.|Zero blocks do not rule out faults. Check the unit display for active alarms.',
origin:'Fonte e interpretazione|Source and interpretation',find:'Cerca nome o indirizzo|Search name or address',
manual:'Riferimento funzionale · manuale Viessmann WO1C, edizione 09/2020. Indirizzi da cataloghi comunitari CU401B_S e OpenV.|Functional reference · Viessmann WO1C manual, 09/2020. Addresses from CU401B_S and OpenV community catalogues.',
stamp:'Cronologia incerta per variazione dell’orologio. I campioni sovrapposti sono esclusi.|Clock change detected. Overlapping samples are excluded.',
};
const labels={
'0480':words.comp,'1A54':'Frequenza compressore|Compressor frequency','16A4':words.electric,
'16A0':'Potenza termica indicata C1|Indicated heat output C1','16A1':words.waterpower,
'0105':words.flow,'0106':words.back,'010D':'Sonda del bollitore|Tank sensor','0484':words.pump,
'048D':'Pompa circuito 1|Circuit 1 pump','0490':'Ricircolo ACS|DHW recirculation','0494':'Destinazione valvola|Valve destination',
'0488':'Resistenza 1|Electric stage 1','0489':'Resistenza 2|Electric stage 2','04C6':'Segnale accumulo sbrinamento|Defrost buffer signal',
'B410':'Pressione di aspirazione|Suction pressure','B411':'Pressione gas caldo|Discharge pressure',
'0E10':'Evaporazione|Evaporation','0E12':'Condensazione|Condensation','0E1B':'Gas caldo|Hot gas','011E':'Gas aspirato|Suction gas',
'0101':words.outside,'010B':'Accumulo inerziale|Buffer temperature','0700':'Messaggi impianto|System messages',
'0704':'Messaggi compressore 1|Compressor 1 messages','0708':'Messaggi compressore|Compressor messages',
'0710':words.historical,'04C1':'Antigelo|Frost protection','6000':'Obiettivo ACS|DHW target','600C':'Obiettivo ACS 2|DHW target 2',
'2000':'Ambiente normale|Normal room target','2001':'Ambiente ridotto|Reduced room target',
'B000':'Programma circuito 1|Circuit 1 program','7902':'Consenso elettrico riscaldamento|Heating backup enabled',
'6015':'Consenso elettrico ACS|DHW backup enabled','08E0':'Orologio centralina|Controller clock','2007':'Pendenza curva|Heating curve slope',
'0500':'Avvii compressore|Compressor starts','0580':'Ore compressore|Compressor hours','0584':'Ore pompa secondaria|Secondary pump hours',
'0588':'Ore resistenza 1|Stage 1 hours','0589':'Ore resistenza 2|Stage 2 hours','0590':'Ore ricircolo|Recirculation hours',
'163F':'Fattore energia|Energy factor','1640':'Calore riscaldamento|Heating energy','1650':'Calore ACS|DHW energy',
'1660':'Elettricità riscaldamento|Heating electricity','1670':'Elettricità ACS|DHW electricity',
'1680':'JAZ totale|Overall JAZ','1681':'JAZ riscaldamento|Heating JAZ','1682':'JAZ ACS|DHW JAZ'};
const keys=Object.keys(labels);
const grade=k=>k==='08E0'?'A':['1A54','0700','0704','0708','0710','04C1'].includes(k)?'C':'B';
let en=(()=>{try{return localStorage.lang==='en'}catch{return false}})(), rows={}, periods={}, received=0, stamp=0, stream, page, detail,
    hours=1, technical=false, serial=0, previous='', mode='', lastModeTime=0, plots=[], graphTime=0;
const tr=s=>s.split('|')[+en]||s.split('|')[0];
const t=k=>tr(words[k]), nameOf=k=>tr(labels[k]);
const now=()=>stamp+Math.floor((performance.now()-received)/1000);
const connected=()=>stamp>0 && performance.now()-received<15000;
const age=k=>now()-rows[k]?.[0];
const valid=k=>connected()&&age(k)>=0&&age(k)<=periods[k]*2+10;
const val=k=>valid(k)&&Number.isFinite(rows[k][1])&&rows[k][3]!=='check_state'?rows[k][1]:null;
const num=(n,d=1)=>n.toLocaleString(en?'en-GB':'it-IT',{maximumFractionDigits:d,minimumFractionDigits:d});
const date=(v,full=true)=>new Date(v*1000).toLocaleString(en?'en-GB':'it-IT',full?{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit'}:{hour:'2-digit',minute:'2-digit'});
const numeric=k=>!['08E0','0700','0704','0708','0710'].includes(k);
function show(k){
 if(!valid(k))return '—';
 let [time,v,u,q,raw]=rows[k];
 if(!numeric(k))return k==='0710'?'0x'+raw.slice(0,2).toUpperCase():k==='08E0'?raw:(/^0+$/.test(raw)?tr('Blocco a zero|Zero block'):tr('Bit presenti|Bits set'));
 if(v==null)return '—';
 if(q==='check_state')return tr('Codice |Code ')+v+' ?';

 if(k.startsWith('04')&&k!=='04C1')return componentState(k,v,en,k==='0494');
 if(u==='W')return num(v/1000,2)+' kW';
 return (q==='estimate'?'≈ ':'')+num(v,['°C','bar'].includes(u)||!Number.isInteger(v)?1:0)+' '+u;
}
function node(tag,text,parent){
 const e=document.createElement(tag);e.textContent=text;parent.append(e);return e;
}
function view(){
 page=location.hash.slice(1);
 if(!['plant','trend','events','system'].includes(page))page='plant';
 for(const id of ['plant','trend','events','system'])$(id).hidden=id!==page&&!(page==='plant'&&id==='trend');
 all('nav a').forEach(e=>{if(e.hash==='#'+page)e.setAttribute('aria-current','page');else e.removeAttribute('aria-current')});
 put($('title'),t(page));$('registers').hidden=!technical&&page!=='system';
 $('tech').setAttribute('aria-pressed',String(technical));
 if(!$('trend').hidden)draw();
 render();
}
function register(k,parent){
 const el=node('button','',parent);el.className='reg';el.dataset.key=k;
 node('code',k,el);node('span',nameOf(k),el);node('b','—',el).dataset.v=k;node('small','',el).dataset.age=k;
}
function translate(){
 buildPlant();buildInventory();
 all('[data-it]').forEach(x=>put(x,tr(x.dataset.it)));
 document.documentElement.lang=en?'en':'it';
 const brandLink=document.querySelector('a.brand');
 if(brandLink){
  brandLink.title=en?'OptoBerry on GitHub (new tab)':'OptoBerry su GitHub (nuova scheda)';
  brandLink.setAttribute('aria-label',brandLink.title);
 }
put($('lang'),en?'IT':'EN');
 all('[data-i]').forEach(e=>put(e,t(e.dataset.i)));
 $('filter').placeholder=t('find');$('filter').value='';
 $('regs').replaceChildren();keys.forEach(k=>register(k,$('regs')));
 $('codes').replaceChildren();node('p',t('noalarm'),$('codes'));
 for(const k of ['0710','0700','0704','0708'])register(k,$('codes'));
 node('p','',$('codes')).id='message';
 node('p',t('manual'),$('codes'));
 $('ranges').replaceChildren();
 for(const h of [1,6,24,168]){
  const b=node('button',h===168?(en?'7 d':'7 g'):h+' h',$('ranges'));
  b.dataset.hours=h;b.onclick=()=>{hours=h;draw()};
 }
 choices($('first').value||'0105',$('second').value||'0106');
 plotCaption();
 view();
}
const chartKeys=['1280','B404','B434','B40B'];
Object.assign(labels,{'1280':'Mandata richiesta CR1|HC1 flow target','B404':'Refrigerante liquido|Liquid refrigerant',
 'B434':'Surriscaldamento effettivo|Actual superheat','B40B':'Surriscaldamento nominale|Target superheat'});
Object.assign(words,{demand:'Richieste e temperature|Demand and temperatures',coolant:'Circuito frigorifero|Refrigerant circuit',
 rawNote:'Fabbisogni e flussostato sono codici della regolazione. Il flussostato non misura la portata.|Demand and flow switch values are controller codes. The switch does not measure flow rate.',
 compareGas:'Confronta surriscaldamento|Compare superheat',loads:'Ore per classe di carico|Hours by load class',
 cycles:'Cicli del compressore|Compressor cycles',flowPlot:'Uscita e obiettivo|Outlet and target',gasPlot:'Surriscaldamento|Superheat'});
const units=k=>chartKeys.includes(k)?(['B434','B40B'].includes(k)?'K':'°C'):rows[k]?.[2];
const fields=[
 ['160D','Esterna media|Mean outside','°C'],['acs','Obiettivo ACS attivo|Active DHW target','°C'],
 ['1180','Fabbisogno CR1|HC1 demand',''],['1185','Fabbisogno ACS|DHW demand',''],['03C1','Flussostato|Flow switch',''],
 ['01C3','Mandata primaria|Primary flow','°C'],['B404',labels.B404,'°C'],['B434',labels.B434,'K'],['B40B',labels.B40B,'K']];
const loadKeys=['1620','1622','1624','1626','1628'];
let cycleData=null, cycleFetch=0, cycleError=false, lastPlus='';
function field(parent,label,value,key){
 const div=node('div','',parent);node('span',tr(label),div);
 node('b',value,div);
 if(technical&&key)node('small',key==='acs'?'1185':key,div)
}
function renderPlus(){
 const x=extra.extra||{};
 const live=connected();
 const v=k=>{
  const pair=x[k],max=loadKeys.includes(k)?25200:k==='160D'?300:180;
  if(!live||!pair||now()-pair[0]<0||now()-pair[0]>max)return null;
  return Number.isFinite(pair[1])?pair[1]:null;
 };
 const signature=JSON.stringify([en,technical,live,fields.map(([k])=>v(k)),loadKeys.map(v),x['1180']?.[0],cycleData,cycleError]);
 if(signature===lastPlus)return;
 lastPlus=signature;
 put($('plusTime'),v('1180')!==null?'CR1 · '+date(x['1180'][0],false):'—');
 for(const id of ['demandFields','gasFields','cycleStats','loadbars'])$(id).replaceChildren();
 fields.forEach(([key,label,unit],i)=>{
  const n=v(key);
  field($(i<5?'demandFields':'gasFields'),label,n===null?'—':unit?num(n)+' '+unit:tr('Codice |Code ')+n,key);
 });
 put($('gasNote'),tr('Confronta i valori con il compressore acceso e a regime stabile.|Compare readings during steady compressor operation.'));
 const complete=loadKeys.every(k=>v(k)!==null);
 const sum=loadKeys.reduce((n,k)=>n+(v(k)||0),0);
 loadKeys.forEach((key,i)=>{
  const line=node('div','',$('loadbars')),n=v(key);
  node('span',tr('Classe |Class ')+(i+1),line);
  const bar=node('progress','',line);bar.max=sum||1;bar.value=complete?n:0;
  bar.setAttribute('aria-label',tr('Classe |Class ')+(i+1));
  node('b',n===null?'—':num(n,0)+' h',line);
  node('span',complete&&sum?num(100*n/sum)+'%':'—',line);
 });
 put($('loadNote'),complete?tr('Somma delle classi · |Class total · ')+num(sum,0)+' h. '+tr('Può differire dal contaore.|May differ from runtime counter.'):tr('In attesa delle cinque letture.|Waiting for all five readings.'));
 const c=cycleData;
 if(c&&c.coverage>0&&!cycleError){
  field($('cycleStats'),'Avviamenti|Starts',c.starts);
  field($('cycleStats'),'Cicli completi|Complete cycles',c.complete);
  field($('cycleStats'),'Tempo di funzionamento|Runtime',num(c.seconds/3600)+' h');
  field($('cycleStats'),'Durata media|Mean duration',c.mean==null?'—':num(c.mean/60)+' min');
  put($('coverage'),tr('Dati disponibili |Data coverage ')+num(c.coverage)+'% · '+date(c.end,false)+' · '+tr('Media sui cicli completi.|Mean of complete cycles.'));
 }else put($('coverage'),cycleError?t('error'):c?t('empty'):tr('Lettura dello storico…|Loading history…'));
}
async function loadCycles(){
 if(document.hidden||$('plant').hidden||Date.now()-cycleFetch<180000)return;
 cycleFetch=Date.now();
 try{
  const r=await fetch('/history?key=cycles&hours=24');
  if(!r.ok)throw Error();
  cycleData=await r.json();cycleError=false;
 }catch{cycleError=true;cycleFetch=Date.now()-150000}
 renderPlus();
}
function preset(a,b){
 choices(a,b);draw();
 $('trend').scrollIntoView({block:'start'});
}
$('flowPlot').onclick=()=>preset('0105','1280');
$('gasPlot').onclick=$('compareGas').onclick=()=>preset('B434','B40B');

function choices(a,b){
 for(const [id,k] of [['first',a],['second',b]]){
  const el=$(id);el.replaceChildren();
  if(id==='second')el.add(new Option(t('none'),''));
  for(const key of keys.concat(chartKeys).filter(numeric)){
   if(id==='second'&&(key===a||!units(a)||units(key)!==units(a))&&key!==b)continue;
   el.add(new Option(nameOf(key),key));
  }
  el.value=k;
 }
}
// The diagram is a read-only projection of the existing register stream.
const compactPlant=matchMedia('(max-width: 760px)');
function buildPlant(){
 const mobile=compactPlant.matches;
 const svg=$('network');
 svg.setAttribute('viewBox',mobile?'0 0 364 602':'0 0 1000 420');
 svg.setAttribute('aria-label',t('network'));
 const text=(x,y,label,cls='')=>`<text x="${x}" y="${y}" class="${cls}">${label}</text>`;
 const value=(x,y,key,cls='value')=>`<text x="${x}" y="${y}" class="${cls}" data-v="${key}">—</text>`;
 const path=(d,cls)=>`<path class="${cls}" d="${d}"/>`;
 const at=(x,y,body)=>`<g transform="translate(${x} ${y})">${body}</g>`;
 const pick=(key,x,y,w,h,body,cls='')=>`<g class="pick ${cls}" data-key="${key}" tabindex="0" role="button" transform="translate(${x} ${y})"><title>${nameOf(key)}</title><rect class="hit" width="${w}" height="${h}" rx="10"/>${body}</g>`;
 const chip=(k,x,y,label,w=112)=>pick(k,x,y,w,54,text(w/2,19,label)+value(w/2,41,k,'reading'));
 const pump=(x,y,key)=>pick(key,x-22,y-22,44,44,at(22,22,'<circle r="15" class="pumpBody"/><path d="M-6 -8L9 0 -6 8Z" fill="currentColor"/>'),'symbol');
 const arrow=(x,y,back=false)=>at(x,y,`<path d="M-6 -5L2 0 -6 5" transform="rotate(${back?180:0})" class="direction"/>`);
 const tank=(key,x,y,w,title,water)=>pick(key,x,y,w,136,
  `<rect x="2" y="2" width="${w-4}" height="132" rx="24" fill="url(#${water?'steel':'ocean'})" stroke="${water?'#62767b':'#235472'}" stroke-width="2"/>`+
  text(w/2,28,title,'unit')+
  (water?path('M2 42H76q14 0 0 10H35q-14 0 0 10H76q14 0 0 10H2','coil')+value(w/2,103,key)+text(w/2,121,t('lower')):
   value(w/2,62,key)+path('M3 83H42q9 0 0 5H3M3 103H42q9 0 0 5H3','rods')+text(w-34,99,'× 2','unit')),
  water?'vessel':'vessel blue');
 const [bx,by,fx,fy,tx,ty,ax,ay]=mobile?[56,222,236,222,56,433,236,433]:[445,66,796,66,445,263,796,263];
 const bw=mobile?118:140,fw=mobile?118:176;
 const supply=mobile?'M16 162V264H56M174 264H236':'M320 146V108H445M585 108H796';
 const dhw=mobile?'M16 264V475H56':'M320 146V305H445';
 const back=mobile?'M236 328H174M56 328H36V270M36 258V136M56 505H36V481M36 469V328':'M796 172H585M445 172H365V237H327M313 237H211M445 335H365V237';
 const bypass=mobile?'M16 264V198H224V264M36 328V382H224V328':'M402 108V28H747V108M402 172V228H747V172';
 const header=mobile?at(0,0,
  pick('0480',10,10,158,126,text(79,24,'Vitocal 200-S','unit')+text(79,49,t('comp'))+value(79,76,'0480')+text(79,108,'Viessmann'))+
  chip('0105',181,10,t('flow'),83)+chip('0106',270,10,t('back'),84)+
  chip('0101',181,74,t('outside'),83)+chip('1A54',270,74,'Hz',84)+
  chip('0494',58,136,t('branch'),121)+chip('0484',188,136,t('pump'),166)):
  pick('0480',28,94,183,184,text(91,28,'Vitocal 200-S','headingText')+
   '<g transform="translate(91 78)"><circle r="34" class="pumpBody"/><circle r="5" fill="currentColor"/>'+
   [0,90,180,270].map(n=>`<path transform="rotate(${n})" d="M0 -4Q-24 -22 -8 -27Q10 -32 3 -5Z" fill="currentColor"/>`).join('')+'</g>'+
   text(91,137,t('comp'))+value(91,164,'0480'))+
  chip('0101',28,22,t('outside'),183)+chip('1A54',28,296,t('frequency'),183)+
  chip('0105',219,55,t('flow'),92)+chip('0106',219,253,t('back'),92)+
  chip('0494',229,158,t('branch'),84)+chip('0484',28,357,t('pump'),183);
 const px=mobile?205:674,py=by+42;
 const valve=at(mobile?16:320,mobile?162:146,'<circle r="10" fill="white" stroke="currentColor" stroke-width="2"/><path d="M-6 -5L5 0 -6 5Z" fill="currentColor"/>');
 const floor=pick('048D',fx,fy,fw,136,text(fw/2,24,t('floor'),'unit')+
  at((fw-84)/2,36,path('M0 0H78q10 0 0 10H6q-10 0 0 10H78q10 0 0 10H0','coil'))+
  text(fw/2,94,t('cmd1'))+value(fw/2,118,'048D','reading'));
 const water=pick('0490',ax,ay,fw,136,text(fw/2,24,t('use'),'unit')+
  at(fw/2,51,path('M-29 7V-4Q-29 -14 -19 -14H-6V-21M-17 -21H5M-6 -14H9Q24 -14 24 0V4H14V0Q14 -4 9 -4H-18V7Z M19 10q-8 12 0 12q8 0 0 -12','tap'))+
  text(fw/2,94,t('recirc'))+value(fw/2,118,'0490','reading'));
 const primary=mobile?'M78 126H16V162':'M211 146H320';
 svg.innerHTML=`<defs><linearGradient id="ocean"><stop stop-color="#214861"/><stop offset=".48" stop-color="#276185"/><stop offset="1" stop-color="#193f60"/></linearGradient><linearGradient id="steel"><stop stop-color="#d0dfdf"/><stop offset=".48" stop-color="#f8fbfb"/><stop offset="1" stop-color="#d4e1e3"/></linearGradient></defs>`+
  path(bypass,'bypass')+path(back,'cool')+path(supply,'supply')+path(dhw,'dhwLine')+path(primary,'common')+
  path('M'+(tx+bw)+' '+(ty+42)+'H'+ax,'tapLine')+path('M'+ax+' '+(ty+104)+'H'+(tx+bw),'recircLine')+
  arrow(mobile?222:734,by+42)+arrow(mobile?208:708,by+106,true)+arrow(mobile?210:710,ty+42)+
  pump(px,py,'048D')+pump(px,ty+104,'0490')+valve+header+
  tank('010B',bx,by,bw,t('buffer'),false)+floor+tank('010D',tx,ty,bw,t('cylinder'),true)+water+
  (mobile?text(225,587,t('target'))+value(309,587,'6000','reading')+text(205,241,en?'HC1':'CR1','tiny')+text(205,518,en?'DHW':'ACS','tiny')+text(205,406,t('bypasses'),'tiny'):
   text(674,82,t('zonePump'))+text(674,348,t('recirc'))+text(573,19,t('passHot'))+text(573,247,t('passCold'))+
   text(684,290,t('water'))+text(684,192,t('back'))+chip('6000',234,350,t('target')));
}
compactPlant.addEventListener('change',()=>{buildPlant();render()});
$('network').addEventListener('keydown',e=>{
 if(e.target.dataset.key&&['Enter',' '].includes(e.key)){e.preventDefault();inspect(e.target.dataset.key)}
});

function refreshMode(){
 const c=val('0480'),v=val('0494'),f=val('04C6');
 const candidate=c===0?'idle':c!==1?'unknown':f===1?'defrost':f!==0?'unknown':v===1?'water':v===0?'heat':'unknown';
 const at=Math.min(...['0494','04C6','0480'].map(k=>rows[k]?.[0]||0));
 if(candidate!==previous||at<lastModeTime||at-lastModeTime>20)mode=['heat','water'].includes(candidate)?'unknown':candidate;
 else if(at>lastModeTime)mode=candidate;
 lastModeTime=at;previous=candidate;
 $('network').dataset.route=mode;
 const status=!stamp?'waiting':!connected()?'lost':mode;
 const label={heat:'Modalità riscaldamento|Heating mode',water:'Produzione acqua calda|Heating water',idle:'Compressore spento|Compressor off',defrost:'Possibile sbrinamento|Possible defrost',unknown:'Verifica dello stato|Checking status',waiting:'Lettura in corso…|Loading…',lost:'Impianto non raggiungibile|Connection lost'};
 put($('situation'),tr(label[status]||label.unknown));
 const reason={
  heat:'La centralina ha attivato il compressore e selezionato il circuito di riscaldamento.|The controller has switched on the compressor and selected heating.',
  water:'La centralina ha attivato il compressore e selezionato il bollitore.|The controller has switched on the compressor and selected the hot water tank.',
  idle:'Le pompe possono continuare a far circolare l’acqua.|The pumps may still circulate water.',
  defrost:'La centralina segnala un possibile ciclo di sbrinamento.|The controller indicates a possible defrost cycle.',
  lost:'Le misure non sono aggiornate.|Readings are out of date.'
 };
 put($('reason'),tr(reason[status]||'La modalità sarà visibile dopo la conferma delle letture.|Waiting for consistent controller readings.'));
 document.body.dataset.scene=({heat:0,water:1,idle:2,defrost:3})[status]??5;
 document.body.style.setProperty('--route',({heat:'#d45b22',water:'#2177a7',defrost:'#7261b5',lost:'#bb3434'})[status]||'#667d80');
 document.body.classList.toggle('spin',c===1&&mode!=='defrost');
 put($('running'),tr('Compressore |Compressor ')+show('0480').toLowerCase());
 for(const [id,k] of [['zone','048D'],['loop5','0490']]){
  const value=val(k);
  put($(id),value===1?tr('Comando attivo|Command on'):value===0?tr('Comando inattivo|Command off'):tr('Dato assente|No reading'));
 }
 put($('goal'),tr('Obiettivo base |Base target ')+show('6000'));
 const flow=val('0105');
 const aligned=mode==='heat'&&flow!==null&&Number.isFinite(extra.flow)&&connected()&&now()>=extra.at&&now()-extra.at<=120&&Math.abs(rows['0105'][0]-extra.at)<=15;
 $('flowGap').hidden=!aligned;
 if(aligned)put($('flowGap'),tr('Uscita · |Outlet · ')+(Math.abs(flow-extra.flow)<0.05?tr('Uscita in linea con l’obiettivo|Outlet on target'):num(Math.abs(flow-extra.flow))+' °C '+tr(flow>extra.flow?'sopra l’obiettivo di riscaldamento|above heating target':'sotto l’obiettivo di riscaldamento|below heating target')));

 put($('compare5'),tr('Andamento del riscaldamento →|Heating trends →'));
 put($('room5'),$('roomGoal').textContent);put($('flow5'),$('flowGoal').textContent);
 put($('weekTitle'),tr('Orari del ricircolo acqua calda|Hot water circulation schedule'));
}
scheduleView.setup();
let extra={}, previousWeek='';
function renderCircuit(){
 const text=(id,s)=>put($(id),tr(s));
 const fresh=at=>connected()&&Number.isFinite(at)&&now()>=at;
 const targets=fresh(extra.at)&&now()-extra.at<=120;
 const weekly=fresh(extra.week_at)&&now()-extra.week_at<=90000&&extra.week?.length===7;
 $('cr1').hidden=!Object.keys(extra).length&&!$('cr1').dataset.seen;
 if(Object.keys(extra).length)$('cr1').dataset.seen='1';
 text('crTitle','Obiettivi CR1|HC1 targets');
 text('flowLabel','Mandata richiesta|Flow target');
 text('roomLabel','Ambiente richiesto|Room target');
 text('diffLabel','Mandata − obiettivo|Flow − target');
 put($('crStamp'),targets?date(extra.at,false):tr('Dati non disponibili|No data'));
 const temp=v=>targets&&Number.isFinite(v)?num(v)+' °C':'—';
 put($('flowGoal'),temp(extra.flow));put($('roomGoal'),temp(extra.room));
 const measured=val('0105');
 const paired=targets&&Number.isFinite(extra.delta);
 const ok=paired||(targets&&Number.isFinite(extra.flow)&&measured!==null&&Math.abs(rows['0105'][0]-extra.at)<=15);
 const delta=paired?extra.delta:ok?Math.round((measured-extra.flow)*10)/10:0;
 put($('flowDiff'),ok?(delta>0?'+':'')+num(delta)+' K':'—');
 text('weekTitle','Programma ricircolo ACS|DHW circulation schedule');
 put($('weekStamp'),weekly?date(extra.week_at):tr('Non disponibile|Unavailable'));
 text('weekNote',weekly?'Orari consentiti. Per il comando guarda Acqua calda.|Allowed periods. See Hot water for the command.':'In attesa di una settimana completa.|Waiting for a complete week.');
 const signature=JSON.stringify([en,weekly?extra.week:null]);
 if(previousWeek===signature)return;
 previousWeek=signature;
 const container=$('weekRows');container.replaceChildren();
 if(!weekly)return;
 scheduleView.render(container,'loop',extra.week,en);
}
function readingStatus(count,last){
 const unavailable=$('notice').dataset.level==='unknown';
 const partial=stamp && count<keys.length;
 const live=connected();
 const label=!stamp?t('waiting'):!live?tr('Disconnesso|Disconnected'):
  partial?t('partial')+' · '+count+'/'+keys.length:
  unavailable?tr('Avvisi assenti|Alerts unavailable'):t('fresh');
 put($('qualityState'),label);
 put($('qualityTime'),last&&live&&!partial&&!unavailable?' · '+date(last).slice(-8):'');
 $('live').classList.toggle('warn',!!partial||unavailable);
 if(!$('qualityBox').open)return;
 put($('qualitySummary'),t('data')+' · '+count+'/'+keys.length+(last?' · '+date(last):''));
 $('alert').hidden=!partial;
 put($('alert'),t('warn'));
 $('qualityNotice').hidden=!unavailable;
 put($('qualityNotice'),tr('Dati degli avvisi non disponibili. Controlla il display della macchina.|Alert data unavailable. Check the controller display.'));
 const list=$('qualityList');
 list.replaceChildren();
 if(partial)for(const k of keys)if(!valid(k))node('li',k+' · '+nameOf(k),list);
}
$('live').onclick=()=>{$('qualityBox').showModal();render()};
function render(){
 renderCircuit();renderPlus();loadCycles();
 const count=keys.filter(valid).length;
 const last=Math.max(0,...Object.values(rows).map(r=>r[0]));
 readingStatus(count,last);
 all('[data-v]').forEach(e=>put(e,show(e.dataset.v)));
 all('[data-age]').forEach(e=>{let k=e.dataset.age;put(e,grade(k)+' · '+(valid(k)?age(k)+' s':rows[k]?t('old'):'—'))});
 const a=val('0105'),b=val('0106');
 put($('delta'),a!=null&&b!=null&&Math.abs(age('0105')-age('0106'))<=10?num(a-b)+' K':'—');
 refreshMode();
 const code=valid('0710')?rows['0710'][4].slice(0,2).toUpperCase():'';
 put($('message'),code==='AA'?tr('AA · Sbrinamento interrotto. Codice in memoria.|AA · Defrost interrupted. Stored code.'):code==='2C'?tr('2C · Origine da verificare. Nel menu generale può indicare un’interruzione del circuito della sonda di aspirazione reversibile. Negli storici frigoriferi [2] e [4] indica un differenziale di pressione insufficiente. Verificare Systeminformation e la voce sul display prima di interpretare. WO1C, pp. 93, 162, 167 e 197.|2C · Check source. Possible open reversible suction sensor circuit in the main menu or insufficient pressure differential in refrigerant logs [2] and [4]. Confirm controller and display entry first. WO1C pp. 93, 162, 167 and 197.'):tr('Per interpretare il codice servono origine, variante della regolazione e testo visualizzato.|Identify the source, controller variant and display text before interpreting this code.'));
 put($('sys'),tr('Misure recenti · |Recent readings · ')+count+' / '+keys.length+'   ·   '+tr('Ultimo dato |Last reading ')+'   '+(last?date(last):'—'));
 if($('detail').open)inspect(detail);
}
let equipmentItems=[];
async function loadInventory(){
 try{
  const response=await fetch('/equipment.json',{cache:'no-store'});
  if(!response.ok)return;
  equipmentItems=await response.json();
  buildInventory();
 }catch{ /* Keep ordinary telemetry available without an inventory. */ }
}
function showComponent(k){
 const card=$('component'),item=equipmentItems.find(entry=>entry.keys.includes(k));
 card.replaceChildren();
 card.hidden=!item;
 if(item){
  node('b',tr(item.model),card);
  for(const note of item.notes)node('p',tr(note),card);
 }
}
function buildInventory(){
 const parts=$('parts');
 parts.replaceChildren();
 for(const entry of equipmentItems){
  const button=node('button',tr(entry.label),parts);
  button.onclick=()=>{inspect(entry.keys[0]);$('details5').open=true;};
 }
 $('equipment').hidden=!parts.childElementCount;
 if($('detail').open)showComponent(detail);
}
function inspect(k){
 if(keys.includes(k))explain(k);else{$('friendly').replaceChildren();$('details5').open=true}
 if(detail!==k||!$('detail').open){
  showComponent(k);
  $('detail').scrollTop=0;
 }
 if(!keys.includes(k)){
  detail=k;$('info').replaceChildren();$('explore').hidden=true;
  if(!$('detail').open)$('detail').showModal();
  return;
 }
 detail=k;const el=$('info');el.replaceChildren();
 node('code',k+' / '+grade(k),el);node('h2',nameOf(k),el);node('strong',show(k),el);
 const r=rows[k];
 if(r){
  node('p',t('see')+'  '+date(r[0])+' · '+t('period')+'  '+periods[k]+' s',el);
  node('p',t('quality')+'  '+(valid(k)?r[3]:t('old')),el);
  if(r){node('p',t('raw'),el);node('code',r[4],el)}
 }
 node('p',t('origin'),el);
 if(['010D','6000','0490'].includes(k))node('p','Vitotronic 200 WO1C · 5817955 IT · 11/2023 · pp. 39–41',el);
 if(['0480','0484','048D','0490','0488','0489'].includes(k))node('p',tr('Lo stato indica il comando della centralina. Il funzionamento effettivo non è misurato.|The controller reports a command. Physical operation is not measured.'),el);
 if(k==='04C6')node('p',tr('Questo segnale da solo non conferma lo sbrinamento.|This signal alone does not confirm defrost.'),el);
 node('p',grade(k)==='C'?tr('Ipotesi sperimentale. Non usare come allarme.|Provisional interpretation. Do not use for alarms.'):grade(k)==='A'?tr('Confrontato con la centralina. Verificare l’ora dopo ogni interruzione.|Cross-checked with the controller. Check time after outages.'):tr('Catalogo CU401B_S. La lettura non conferma da sola lo stato fisico del componente.|CU401B_S catalogue. Reading alone does not confirm physical component state.'),el);
 if(k.startsWith('16')&&!k.startsWith('16A'))node('p',tr('Periodo dei bilanci da confermare. JAZ non equivale al COP istantaneo.|Balance period unconfirmed. JAZ is not instantaneous COP.'),el);
 $('explore').hidden=!numeric(k);if(!$('detail').open)$('detail').showModal();
}
function paint(){
 const el=$('chart');el.replaceChildren();$('series').replaceChildren();put($('summary'),'');
 const points=plots.flatMap(p=>p.points);
 $('csv').disabled=!points.length;
 if(!points.length){put(el,t('empty'));return}
 const stateKey=plots.length===1&&componentState(plots[0].key,0,en)!=='—'&&points.every(p=>p[1]>=0&&p[2]<=1)?plots[0].key:null;
 const W=Math.max(el.clientWidth-40,270),H=198,L=stateKey?(stateKey==='0494'?94:65):54,R=W-11;
 const min=Math.min(...points.map(x=>x[1])),max=Math.max(...points.map(x=>x[2]));
 const gap=Math.max(.5,(max-min)*.12),lo=stateKey?-.1:min-gap,hi=stateKey?1.1:max+gap;
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('aria-hidden','true');el.append(svg);
 function shape(tag,attrs,label=''){
  const e=document.createElementNS(svg.namespaceURI,tag);
  for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
  e.textContent=label;svg.append(e);
 }
 const label=(x,y,s,anchor)=>shape('text',{x,y,fill:'#53696a','font-size':11,'text-anchor':anchor},s);
 const y=v=>158-(v-lo)/(hi-lo)*143;
 for(let i=0;i<(stateKey?2:5);i++){
  const v=stateKey?i:lo+i*(hi-lo)/4;
  shape('path',{d:'M'+L+' '+y(v)+'H'+R,stroke:'#e2e9e5'});
  label(L-7,y(v)+4,stateKey?componentState(stateKey,v,en):num(v,hi>999?0:1),'end');
 }
 const {start,end}=plots[0];
 const x=v=>L+(R-L)*(v-start)/(end-start);
 const ticks=W<550?3:6;
 for(let i=0;i<=ticks;i++){
  const when=start+(end-start)*i/ticks;
  label(x(when),183,hours===168?date(when).slice(0,5):date(when,false),i===0?'start':i===ticks?'end':'middle');
 }
 const table=node('table','',$('series')),head=node('tr','',table);
 for(const key of [t('hour'),t('channels'),'Min','Max','Ø'])node('th',key,head);
 const messages=[];
 for(const {key} of plots){
  const zero=componentState(key,0,en);
  if(zero!=='—')messages.push(nameOf(key)+' · 0 = '+zero.toLowerCase()+' · 1 = '+componentState(key,1,en).toLowerCase());
 }
 plots.forEach(({points,step,key,uncertain},i)=>{
  let last=-Infinity,d='',bars='';
  const stroke=i?'#23668d':'#b74b26';
  for(const [at,a,b,v] of points){
   d+=(at-last>step*1.5?'M':'L')+x(at)+' '+y(v)+'h0.1';
   bars+='M'+x(at)+' '+y(a)+'V'+y(b);last=at;
   const tr=node('tr','',table);
   for(const v2 of [date(at),key,num(a,2),num(b,2),num(v,2)])node('td',v2,tr);
  }
  shape('path',{d:bars,stroke,opacity:.35,'stroke-width':2});
  shape('path',{d,stroke,fill:'none','stroke-width':2.2,'stroke-linecap':'round','stroke-linejoin':'round'});
  const u=units(key)||'';
  if(componentState(key,0,en)==='—'||!points.length)messages.push(nameOf(key)+'  '+(points.length?num(Math.min(...points.map(p=>p[1])),2)+' – '+num(Math.max(...points.map(p=>p[2])),2)+' '+u:t('empty')));
  if(uncertain&&!messages.includes(t('stamp')))messages.push(t('stamp'));
 });
 if(stateKey)messages.push(tr('I valori intermedi sono medie dei campioni nell’intervallo.|Intermediate values are sample averages within each interval.'));
 put($('summary'),messages.join('   ·   '));
}
function plotCaption(){
 const pair=[$('first').value,$('second').value].join('/');
 const help={
  '0105/1280':'Confronta la temperatura in uscita con quella richiesta dal circuito 1. Quando si scalda il bollitore, i due valori possono divergere.|Compare outlet water with the circuit 1 target. They can differ while heating tap water.',
  '0105/0106':'La mandata è l’acqua che esce dalla pompa di calore. Il ritorno è l’acqua che rientra.|Supply water leaves the heat pump. Return water flows back into it.',
  'B434/B40B':'Il surriscaldamento è una differenza di temperatura del refrigerante. Una variazione di 1 K equivale a una di 1 °C.|Superheat is a temperature difference in the refrigerant. A change of 1 K equals a change of 1 °C.'
 };
 put($('plotHelp'),tr(help[pair]||'Scegli una misura e il periodo da esaminare. Puoi aggiungere una seconda misura per confrontarle.|Choose a reading and a period. Add a second reading to compare them.'));
}
async function draw(){
 plotCaption();
 const id=++serial;
 graphTime=Date.now();
 for(const b of all('[data-hours]'))b.setAttribute('aria-pressed',String(+b.dataset.hours===hours));
 const keys=[$('first').value,$('second').value].filter(Boolean);
 $('csv').disabled=true;
 try{
  const result=await Promise.all(keys.map(async key=>{
   const r=await fetch('/history?key='+key+'&hours='+hours);
   if(!r.ok)throw Error();
   return {...await r.json(),key};
  }));
  if(id===serial){plots=result;paint()}
 }catch{
  if(id===serial){plots=[];$('chart').replaceChildren(t('error'));$('series').replaceChildren();put($('summary'),'')}
 }
}
$('csv').onclick=()=>{
 const lines=['utc,address,min,max,mean,count'];
 for(const p of plots)for(const [at,...values] of p.points)lines.push([new Date(at*1000).toISOString(),p.key,...values].join(','));
 const link=document.createElement('a');link.download='optoberry.csv';link.href=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/csv'}));link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
$('lang').onclick=()=>{en=!en;localStorage.lang=en?'en':'it';translate()};
$('tech').onclick=()=>{technical=!technical;view();if(technical)$('registers').scrollIntoView()};
$('first').onchange=()=>{choices($('first').value,'');draw()};
$('second').onchange=draw;
$('filter').oninput=e=>{for(const r of $('regs').children)r.hidden=!(r.dataset.key+' '+nameOf(r.dataset.key)).toLowerCase().includes(e.target.value.trim().toLowerCase())};
document.addEventListener('click',e=>{const el=e.target.closest('[data-key]');if(el)inspect(el.dataset.key)});
$('explore').onclick=()=>{$('detail').close();choices(detail,'');if(location.hash==='#trend')draw();else location.hash='trend';scrollTo(0,0)};
window.onhashchange=()=>{view();scrollTo(0,0)};
document.querySelector('nav').addEventListener('click',e=>{
 const a=e.target.closest('a');if(a && a.hash){e.preventDefault();history.pushState(null,'',a.hash);view();scrollTo(0,0)}
});
let resize;
window.onresize=()=>{clearTimeout(resize);resize=setTimeout(()=>{if(plots.length&&!$('trend').hidden)paint()},200)};
function connect(){
 stream?.close();
 if(document.hidden)return;
 stream=new EventSource('/events');
 stream.onmessage=e=>{
  const data=JSON.parse(e.data);
  window.updateNotices?.(data.alert);
  extra=data.wo1c||{};
  stamp=data.now;received=performance.now();$('demo').hidden=!data.demo;
  if(data.full){
   rows=data.full;periods=data.periods;previous='';
   choices($('first').value,$('second').value);
   if(plots.length&&!$('trend').hidden)paint();
  }else{
   Object.assign(rows,data.set);
   for(const [k,v] of Object.entries(data.times))rows[k][0]=v;
  }
  render();
 };
}
document.onvisibilitychange=()=>{connect();if(!document.hidden){render();if(!$('trend').hidden)draw()}};
setInterval(()=>{
 if(document.hidden)return;
 if(!connected()||technical||page==='system')render();
 if(!$('trend').hidden&&Date.now()-graphTime>Math.min(300000,hours*30000))draw();
},2000);
$('compare5').onclick=()=>$('flowPlot').click();
const guide={
'0480':['Pompa di calore|Heat pump','La modalità è dedotta dal comando del compressore, dalla posizione della valvola e dal segnale di sbrinamento. Anche a compressore spento, l’accumulo può fornire calore.|The mode is inferred from the compressor command, valve position and defrost signal. The buffer may supply heat even when the compressor is off.'],
'0101':['Temperatura esterna|Outdoor temperature','Lettura della sonda esterna.|Outdoor sensor reading.'],
'010B':['Accumulo riscaldamento|Heating buffer','Contiene acqua per il circuito di riscaldamento. È separato dal bollitore sanitario.|Stores heating water separately from domestic hot water.'],
'010D':['Acqua nel bollitore|Hot water tank','La sonda misura la temperatura nel serbatoio. Al rubinetto può essere diversa.|The tank sensor reading can differ from the temperature at the tap.'],
'048D':['Pompa del circuito 1|Circuit 1 pump','Lo stato indica il comando della centralina. La portata non viene misurata.|Pump command. Flow rate is not measured.'],
'0490':['Ricircolo acqua calda|Hot water circulation','La centralina comanda la pompa di ricircolo. Il flusso ai rubinetti non viene misurato.|Command for the pump that brings hot water closer to taps.'],
'0105':['Acqua in uscita|Outgoing water','Dalla pompa di calore verso l’impianto.|Water leaving the heat pump.'],
'0106':['Acqua di ritorno|Returning water','Acqua che rientra nella pompa di calore.|Water returning to the heat pump.'],
'16A4':['Potenza elettrica|Electrical input','Solo il compressore, esclusi gli altri consumi.|Compressor only, excluding other loads.'],
'16A0':['Potenza termica|Heat output','Calore prodotto in questo momento. Può includere l’acqua sanitaria.|Current heat output. May include domestic hot water.'],
'0484':['Pompa secondaria|Secondary pump','Fa circolare acqua sul lato impianto.|Circulates water on the heating side.'],
'0494':['Destinazione selezionata|Selected destination','La valvola indirizza l’acqua al riscaldamento o al bollitore.|The valve directs water to heating or the tank.'],
'6000':['Acqua calda impostata|Hot water target','È il valore ordinario. La fascia oraria può prevedere un secondo obiettivo.|This is the normal target. The schedule can specify a second target.'],
'1A54':['Frequenza compressore|Compressor frequency','Indica il ritmo di lavoro del compressore.|Indicates compressor speed.']};
function explain(k){
 const [title,desc]=guide[k]||[labels[k],'Dato della centralina.|Controller reading.'];
 const box=$('friendly');box.replaceChildren();node('h2',tr(title),box);node('strong',['048D','0490','0480'].includes(k)?tr({'048D':'Pompa |Pump ','0490':'Ricircolo |Circulation ','0480':'Compressore |Compressor '}[k])+componentState(k,val(k),en).toLowerCase():show(k),box);node('p',tr(desc),box);
 const time=key=>valid(key)&&(!numeric(key)||val(key)!==null)?date(rows[key][0]):tr('Dato non disponibile|Reading unavailable');
 const source=['048D','0490','0480','0484'].includes(k)?'Comando|Command':k==='6000'?'Impostazione|Setting':rows[k]?.[3]==='estimate'?'Stima|Estimate':'Lettura|Reading';
 node('small',tr(source)+' · '+time(k),box);
 if(k==='010D'||k==='6000'){
  const other=k==='010D'?'6000':'010D';
  const ref=node('div','',box);ref.className='pairedReading';
  node('span',tr(k==='010D'?'Obiettivo ordinario|Normal target':'Acqua nel bollitore|Tank reading'),ref);
  node('b',val(other)===null?'—':show(other),ref);
  node('small',time(other),ref);
  if(k==='010D')node('p',tr('Il programma può usare un secondo obiettivo.|The schedule can use a second target.'),box);
 }
 if(!$('detail').open)$('details5').open=false;
}

translate();connect();loadInventory();
