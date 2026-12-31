'use strict';
document.getElementById('year5').textContent=new Date().getFullYear();
const $=id=>document.getElementById(id);
let en=localStorage.lang==='en', data, loading=false;
const tr=s=>s.split('|')[+en], locale=()=>en?'en-GB':'it-IT';
const num=(n,d=1)=>n==null?'—':n.toLocaleString(locale(),{maximumFractionDigits:d});
const temp=v=>v==null?'—':num(v)+' °C';
const duration=s=>s==null?'—':(s>=3600?Math.floor(s/3600)+' h ':'')+Math.floor(s%3600/60)+' min'+(s%60?' '+s%60+' s':'');
const energy=(wh,seconds)=>seconds?num(wh/1000,3)+' kWh':'—';
const pct=(x,y)=>y?num(100*x/y)+'%':'—';
const time=(t,day=false)=>new Date(t*1000).toLocaleString(locale(),{hour:'2-digit',minute:'2-digit',...(day?{day:'2-digit',month:'2-digit'}:{})});
function node(parent,tag,text){
 const el=document.createElement(tag);parent.append(el);if(text!=null)el.textContent=text;return el;
}
function cards(id,items){
 const box=$(id);box.replaceChildren();
 for(const [label,value] of items)node(node(box,'div',tr(label)),'strong',value);
}
function cycles(){
 const el=$('cycles');el.replaceChildren();
 for(const c of data.cycles){
  if($('filter').value==='full'&&!c.complete)continue;
  const item=node(el,'details'),head=node(item,'summary'),seconds=c.end-c.start;
  for(const v of [time(c.start,true),tr(c.complete?'Completa|Complete':'Parziale|Partial'),duration(seconds),energy(c.wh,c.measured)])node(head,'span',v);
  node(item,'p',time(c.start,true)+' → '+time(c.end,true)+' · '+temp(c.first)+' → '+temp(c.last)+' · '+tr('Minima |Minimum ')+temp(c.minimum));
  node(item,'p',tr('Picco |Peak ')+num(c.peak,0)+' W · '+tr('Potenza misurata per |Power measured for ')+duration(c.measured)+' ('+pct(c.measured,seconds)+')');
 }
 if(!el.children.length)node(el,'p',tr('Nessuna ricarica osservata con questo filtro nei dati disponibili.|No matching charge observed in the available data.'));
 $('note').textContent=tr('Tratti osservati |Segments observed ')+data.count+' · '+tr('Elenco degli ultimi 60. Apri una riga per i dettagli.|Latest 60 listed. Open a row for details.');
}
function chart(){
 const svg=$('plot'),w=svg.clientWidth;
 if(!data||!w)return;
 const pad=37,width=w-pad-12,n=Math.ceil((data.end-data.start)/data.step);
 const values=data.points.flatMap(r=>r.slice(1,4)).filter(v=>v!=null);
 const low=values.length?Math.floor(Math.min(...values))-1:0,high=values.length?Math.ceil(Math.max(...values))+1:60;
 const y=v=>158-138*(v-low)/(high-low),x=i=>pad+(i+.5)*width/n;
 const at=i=>data.start+i*data.step;
 const series=new Map(data.points.map(p=>[Math.round((p[0]-data.start)/data.step),p]));
 svg.replaceChildren();
 function add(tag,attrs,text){
  const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  if(text)el.textContent=text;svg.append(el);return el;
 }
 svg.setAttribute('aria-label',tr('Temperatura del bollitore in gradi Celsius|Tank temperature in degrees Celsius'));
 for(const [i,p] of series)if(p[4])add('rect',{x:x(i)-width/n/2,y:12,width:width/n+.2,height:152,fill:'#c4ebdb'});
 for(let i=0;i<=4;i++){
  const v=low+(high-low)*i/4;
  add('path',{d:'M'+pad+' '+y(v)+'h'+width,stroke:'#d6e0df'});
  add('text',{x:0,y:y(v)+4,fill:'#52686a'},num(v)+'°');
 }
 for(let i=0;i<=4;i++)add('text',{x:pad+width*i/4,y:190,'text-anchor':i===0?'start':i===4?'end':'middle',fill:'#52686a'},time(at(n*i/4)));
 for(const col of [3,2]){
  let path='',join=false;
  for(let i=0;i<n;i++){
   const v=series.get(i)?.[col];
   if(v==null){join=false;continue}
   path+=(join?'L':'M')+x(i)+' '+y(v)+'h0.2';join=true;
  }
  add('path',{d:path,stroke:col===2?'#006951':'#b74b26','stroke-width':col===2?2.5:1.6,'stroke-dasharray':col===2?'none':'6 4',fill:'none'});
 }
 const mark=add('path',{stroke:'#29495a','stroke-dasharray':'3 3'});
 const cursor=$('cursor');cursor.max=n-1;
 cursor.oninput=()=>{
  const i=+cursor.value,p=series.get(i);
  mark.setAttribute('d','M'+x(i)+' 10v156');
  $('detail').textContent=time(at(i),true)+' – '+time(at(i+1))+' · '+(p&&p[2]!=null?(p[1]===p[2]?'':temp(p[1])+' / ')+temp(p[2])+' · '+tr('Obiettivo |Target ')+temp(p[3])+(p[4]?tr(' · Produzione acqua calda| · Heating water'):''):tr('Dati assenti|Missing data'));
 };
 svg.onclick=e=>{cursor.value=Math.floor((e.clientX-svg.getBoundingClientRect().left-pad)*n/width);cursor.oninput()};
 cursor.oninput();
}
function accounting(b){
 const top=$('totals5');top.replaceChildren();
 function tile(title,v,note){
  const cell=node(top,'div');node(cell,'small',tr(title));node(cell,'b',v);node(cell,'small',tr(note));
 }
 const energyText=v=>Number.isFinite(v)?num(v,2)+' kWh':'—';
 tile('Consumo elettrico|Electricity used',energyText(b.electric_kwh),'Solo compressore|Compressor only');
 const known=Number.isFinite(b.heat_thermal_kwh)&&Number.isFinite(b.dhw_thermal_kwh);
 tile('Calore prodotto|Heat delivered',known?energyText(b.heat_thermal_kwh+b.dhw_thermal_kwh):'—','Casa e acqua calda|Heating and hot water');
 tile('Ricariche osservate per intero|Fully observed charges',data.totals.covered?data.complete:'—','Bollitore|Tank');
 $('scale5').replaceChildren();$('legend5').replaceChildren();
 $('covered5').textContent=tr('Stime · Dati elettrici disponibili per il |Estimates · Electrical data available for ')+num(b.coverage,1)+tr('% del periodo|% of the period');
 for(const [key,name,color] of [['heat','Casa|Heating','#007761'],['dhw','Acqua calda|Hot water','#2779ac'],['defrost','Possibile sbrinamento|Possible defrost','#9463a7'],['other','Altro|Other','#687977'],['off','Compressore spento|Compressor off','#9ba7a5']]){
  const n=b[key+'_kwh'];
  if(!(n>0))continue;
  const bar=node($('scale5'),'span');bar.style.flex=n;bar.style.background=color;
  const tag=node($('legend5'),'span',tr(name)+' · '+(n<.005?'< '+num(.01,2)+' kWh':energyText(n)));tag.style.setProperty('--c',color);
 }

 const box=$('ledger');box.replaceChildren();
 const kwh=n=>n==null?'—':num(n,3);
 for(const [key,name] of [['dhw','ACS|DHW'],['heat','Riscaldamento|Heating'],['defrost','Possibile sbrinamento|Possible defrost'],['other','Non assegnato|Unassigned'],['off','Compressore spento|Compressor off']]){
  const row=node(box,'tr');
  node(row,'th',tr(name));
  node(row,'td',duration(b[key+'_s']));
  node(row,'td',kwh(b[key+'_kwh']));
  node(row,'td',kwh(b[key+'_thermal_kwh']));
  node(row,'td',num(b[key+'_ratio'],2));
  [...row.children].forEach((el,i)=>el.dataset.label=document.querySelectorAll('#account thead th')[i].textContent);
 }
 $('sum').textContent=tr('Compressore · |Compressor · ')+kwh(b.electric_kwh)+' kWh · '+tr('Dati elettrici disponibili per il |Electrical data available for ')+num(b.coverage,2)+tr('% del periodo|% of the period');
}
function render(){
 document.documentElement.lang=en?'en':'it';
 const brandLink=document.querySelector('a.brand');
 if(brandLink){
  brandLink.title=en?'OptoBerry on GitHub (new tab)':'OptoBerry su GitHub (nuova scheda)';
  brandLink.setAttribute('aria-label',brandLink.title);
 }
$('lang').textContent=en?'IT':'EN';
 document.querySelectorAll('[data-t]').forEach(e=>e.textContent=tr(e.dataset.t));
 document.title='OptoBerry · '+tr('Energia|Energy');
 if(!data)return;
 const s=data.totals,span=data.end-data.start,temps=data.points.filter(p=>p[1]!=null);
 $('status').textContent=(data.demo?'DEMO · ':'')+time(data.start,true)+' → '+time(data.end,true)+' · '+tr('Riepilogo aggiornabile ogni 5 minuti|Summary refreshes on request every 5 minutes');
 $('coverage').textContent=tr('Copertura |Coverage ')+pct(s.covered||0,span);
 const alerts=[];
 if(data.clock)alerts.push(tr('Orari sovrapposti esclusi.|Overlapping timestamps excluded.'));
 if((s.covered||0)<span*.98)alerts.push(tr('Copertura parziale. I totali valgono solo per i tratti osservati.|Partial coverage. Totals apply only to observed periods.'));
 if((s.waterMeasured||0)<s.water||(s.heatMeasured||0)<s.heat)alerts.push(tr('Mancano alcune misure di potenza.|Some power readings are missing.'));
 $('warning').hidden=!alerts.length;$('warning').textContent=alerts.join(' ');
 cards('metrics',[
 ['Ricariche complete|Complete charges',s.covered?data.complete:'—'],
 ['Temperatura min / max|Min / max temperature',temps.length?num(Math.min(...temps.map(p=>p[1])))+' / '+temp(Math.max(...temps.map(p=>p[2]))):'—'],
 ['Tempo di produzione acqua calda|DHW runtime',s.covered?duration(s.water||0):'—'],
 ['Consumo per acqua calda · stima|DHW call · estimate',energy(s.waterWh,s.waterMeasured)]]);
 cards('heating',[
 ['Tempo in riscaldamento|Heating runtime',s.covered?duration(s.heat||0):'—'],
 ['Compressore · stima|Compressor · estimate',energy(s.heatWh,s.heatMeasured)],
 ['Mandata media|Mean supply',temp(s.flowTime?s.flow/s.flowTime:null)],
 ['Temperatura esterna media a compressore acceso|Mean outdoor while running',temp(s.outsideTime?s.outside/s.outsideTime:null)]]);
 $('aux').textContent=tr('Almeno una resistenza accesa · |Either heater active, all modes · ')+duration(s.auxKnown?s.aux||0:null)+' · '+tr('Tempo verificato |Time monitored ')+duration(s.auxKnown);
 const a=data.cooling;
 $('cooling').textContent=a?tr('Calo in 30 minuti senza ricarica · mediana |30-minute drop without charging · median ')+temp(a.typical)+' · '+tr('massimo |maximum ')+temp(a.peak[0])+' ('+time(a.peak[1],true)+') · '+a.windows+tr(' intervalli. I prelievi e il ricircolo possono influire. Un valore negativo indica un aumento.| intervals. Draws and circulation can affect results. Negative values mean warming.'):tr('Servono 30 minuti continui senza ricarica per valutare il calo.|A continuous 30 minutes without charging is needed to assess cooling.');
 accounting(data.balance);cycles();chart();
}
async function load(){
 if(loading)return;
 loading=true;data=null;$('report').hidden=true;$('reload').disabled=$('hours').disabled=true;
 $('status').textContent=tr('Analisi dello storico…|Analysing records…');
 try{
  const res=await fetch('/energy.json?hours='+$('hours').value);
  if(!res.ok)throw Error();
  data=await res.json();$('report').hidden=false;
  $('cursor').max=287;$('cursor').value=data.points.length?Math.round((data.points.at(-1)[0]-data.start)/data.step):287;
  render();
 }catch{
  data=null;$('report').hidden=true;$('status').textContent=tr('Storico non disponibile. Riprova con Aggiorna.|History unavailable. Select Refresh to retry.');
 }finally{loading=false;$('reload').disabled=$('hours').disabled=false}
}
$('lang').onclick=()=>{en=!en;localStorage.lang=en?'en':'it';render()};
$('filter').onchange=cycles;$('hours').onchange=$('reload').onclick=load;
window.addEventListener('resize',chart);
render();load();
