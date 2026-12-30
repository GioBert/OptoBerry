// Event 7543. Preserve the raw day for inspection and only simplify an exact match.
function circulationSlots(raw){
 if(typeof raw!=='string'||!/^[a-f0-9]{48}$/i.test(raw))return [];
 const day=raw.toLowerCase();
 if(day==='00c003000002000002'+'000000'.repeat(5))return ['00c003'];
 return day.match(/.{6}/g);
}

// Shared by the plant, settings and controller views. Only decoded states.
function componentState(key,value,english,compact=false){
 if(value!==0&&value!==1)return '—';
 if(key==='0494')return value?(english?'DHW':'ACS'):(english?'Heating':compact?'Riscald.':'Riscaldamento');
 let pair;
 switch(key){
  case '0480':pair=['Spento','Acceso'];break;
  case '0484':case '048D':case '0488':case '0489':pair=['Spenta','Accesa'];break;
  case '0490':case '04C6':pair=['Inattivo','Attivo'];break;
  default:return '—';
 }
 return english?(value?'On':'Off'):pair[value];
}

// Preserve complete source days. Unknown or invalid days never coalesce.
function scheduleDay(raw,service){
 if(Array.isArray(raw))return raw.length?{slots:raw}:null;
 if(typeof raw!=='string'||!/^[a-f0-9]{48}$/i.test(raw))return null;
 const slots=[],blocks=service==='loop'?circulationSlots(raw):raw.match(/.{6}/g);
 const minutes=x=>(x>>3)*60+(x&7)*10;
 for(const block of blocks){
  if(block==='000000')continue;
  const [a,b,n]=block.match(/../g).map(x=>parseInt(x,16));
  if(a>=b||b>192||(a&7)>5||(b&7)>5)return {raw,invalid:true};
  slots.push([minutes(a),minutes(b),n]);
 }
 return {raw,slots};
}
function scheduleGroups(days,summary){
 const groups=[];
 days.forEach((day,i)=>{
  const last=groups[groups.length-1];
  if(summary&&last&&day?.slots&&JSON.stringify(day)===JSON.stringify(last.day))last.end=i;
  else groups.push({day,start:i,end:i});
 });
 return groups;
}
function schedulePeriods(slots,service){
 const edges=[...new Set([0,1440,...slots.flatMap(s=>s.slice(0,2))])].sort((a,b)=>a-b);
 return edges.slice(1).map((b,j)=>{
  const a=edges[j];
  const modes=[...new Set(slots.filter(([x,y])=>x<=a&&a<y).map(s=>s[2]))];
  // Only the verified DHW pair has a known precedence.
  const mode=modes.length<2?modes[0]:service==='dhw'&&modes.length===2&&modes.includes(1)&&modes.includes(2)?2:null;
  return {a,b,mode};
 });
}
const scheduleView=(()=>{
 const key='optoberry.scheduleView',overrides=new Map();
 function saved(){
  try{return localStorage.getItem(key)==='summary'}catch{return false}
 }
 let summary=saved();
 function apply(value){
  summary=value;overrides.clear();
  const select=document.getElementById('scheduleDefault');
  if(select)select.value=value?'summary':'week';
  document.querySelectorAll('.ob-calendar').forEach(el=>el.refreshSchedule());
 }
 function setup(){
  const english=document.documentElement.lang==='en';
  const select=document.getElementById('scheduleDefault');
  if(select){
   select.value=summary?'summary':'week';
   select.onchange=()=>{
    const hint=document.getElementById('scheduleSaved');
    try{
     localStorage.setItem(key,select.value);
     hint.textContent=english?'Saved in this browser.':'Preferenza salvata nel browser.';
    }catch{
     hint.textContent=english?'Only available on this page.':'Salvataggio non disponibile. La scelta vale solo per questa pagina.';
    }
    apply(select.value==='summary');
   };
  }
  window.addEventListener('storage',e=>{if(e.key===key||e.key===null){apply(saved());if(select)document.getElementById('scheduleSaved').textContent=''}});
  window.addEventListener('pageshow',e=>{if(e.persisted)apply(saved())});
 }
 function render(parent,service,source,english,targets={}){
  const tr=s=>s.split('|')[+english],names=tr('Lun Mar Mer Gio Ven Sab Dom|Mon Tue Wed Thu Fri Sat Sun').split(' ');
  const days=Array.from({length:7},(_,i)=>scheduleDay(source[i],service));
  const heating=['hc','hc2','hc3'].includes(service);
  const labels={
   hc:{1:'Ridotto|Reduced',2:'Normale|Normal'},dhw:{1:'Sopra|Top',2:'Normale|Normal'},
   loop:{3:'Consentito|Allowed'},buffer:{1:'Parte alta|Upper section'},
   quiet:{1:'Riduzione lieve|Low noise reduction'},electric:{1:'Potenza minima|Lowest output'}
  }[heating?'hc':service]||{};
  function label(n){
   if(n===undefined)return tr('Senza fascia|No period');
   if(n===null)return tr('Priorità incerta|Priority unclear');
   if(!labels[n])return tr('Da verificare · codice |Unverified code ')+n;
   return tr(labels[n])+(targets[n]&&targets[n]!=='—'?' · '+targets[n]:'');
  }
  const tone=n=>n===undefined?'gap':!labels[n]?'unknown':n===1?'low':'high';
  const clock=m=>[Math.floor(m/60),m%60].map(v=>String(v).padStart(2,'0')).join(':');
  const range=(a,b)=>clock(a)+'–'+clock(b);
  function add(p,tag,cls,text=''){
   const el=document.createElement(tag);el.className=cls;el.textContent=text;p.append(el);return el;
  }
  const root=add(parent,'div','ob-calendar');
  root.dataset.service=service;
  const controls=add(root,'div','ob-switch');
  const buttons=['Settimana|Week','Sintesi|Summary'].map((s,i)=>{
   const b=add(controls,'button','',tr(s));b.type='button';
   b.onclick=()=>{
    overrides.set(service,!!i);
    document.querySelectorAll('.ob-calendar').forEach(el=>{if(el.dataset.service===service)el.refreshSchedule()});
   };
   return b;
  });
  const body=add(root,'div','ob-timeline');
  const now=new Date();
  const first=Math.max(0,days.findIndex(d=>d?.slots));
  let day=first,minute=Math.floor((now.getHours()*60+now.getMinutes())/10)*10;
  root.refreshSchedule=()=>{
   const compact=overrides.get(service)??summary;
   root.classList.toggle('compact',compact);
   buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(compact===!!i)));
   body.replaceChildren();
   const all=scheduleGroups(days,compact);
   const missing=all.filter(g=>!g.day);
   const groups=compact&&missing.length<7?all.filter(g=>g.day):all;
   if(compact&&missing.length===7){
    add(body,'div','ob-inspect',tr('Settimana non disponibile|Week unavailable'));
    return;
   }
   if(compact&&!days[day])day=first;
   const title=g=>g.end===g.start?names[g.start]:g.end-g.start===6?tr('Tutti i giorni|Every day'):names[g.start]+'–'+names[g.end];
   const used=new Set();
   for(const g of groups){
    g.parts=g.day?.slots?schedulePeriods(g.day.slots,service):[];
    for(const part of g.parts)used.add(part.mode);
   }
   if(compact&&missing.length){
    add(body,'div','ob-missing',tr('Giorni senza lettura · |No readings · ')+missing.map(g=>names[g.start]).join(', '));
   }
   const legend=add(body,'div','ob-legend');
   for(const n of used){
    const item=add(legend,'span','');
    add(item,'i',tone(n));item.append(label(n));
   }
   const axis=add(body,'div','ob-axis');
   for(const h of ['00','06','12','18','24'])add(axis,'span','',h);
   for(const g of groups){
    const row=g.row=add(body,'button','ob-day');
    row.type='button';
    add(row,'strong','',title(g));
    const track=g.track=add(row,'span','ob-track');
    const slots=g.day?.slots;
    if(!slots)track.textContent=g.day?.invalid?tr('Dati da verificare|Check data'):tr('Lettura assente|No reading');
    else if(!slots.length)track.textContent=tr('Nessuna fascia|No periods');
    else for(const {a,b,mode} of g.parts){
     const bar=add(track,'span',tone(mode));
     bar.style.width=(b-a)/14.4+'%';
     bar.title=range(a,b)+' · '+label(mode);
     if(b-a>=300&&heating&&targets[mode]&&targets[mode]!=='—')add(bar,'b','',targets[mode]);
    }
    const desc=slots?.length?g.parts.map(p=>range(p.a,p.b)+' '+label(p.mode)).join(' · '):track.textContent;
    row.setAttribute('aria-label',title(g)+' · '+desc);
    if(compact&&slots?.length){
     const highlight=heating||service==='dhw'?2:service==='loop'?3:1;
     const normal=g.parts.filter(p=>p.mode===highlight);
     const gaps=g.parts.filter(p=>p.mode===undefined);
     const simple=g.parts.every(p=>p.mode===undefined||labels[p.mode])&&normal.length;
     const lines=simple?[label(highlight)+' · '+normal.map(p=>range(p.a,p.b)).join(', ')]:[desc];
     if(simple&&gaps.length&&(heating||service==='dhw'))
      lines.push(label(undefined)+' · '+gaps.map(p=>range(p.a,p.b)).join(', '));
     for(const line of lines)add(row,'span','ob-desc',line.replaceAll(' °C','\u00a0°C'));
    }
    row.onclick=e=>{
     day=g.start;
     if(e.detail&&track.contains(e.target)){
      const rect=track.getBoundingClientRect();
      minute=10*Math.max(0,Math.min(143,Math.floor(144*(e.clientX-rect.left)/rect.width)));
     }
     update();
    };
   }
   const inspect=add(body,'div','ob-inspect');
   const output=add(inspect,'strong','');
   output.setAttribute('aria-live','polite');
   const slider=add(inspect,'input','');
   slider.type='range';slider.min=0;slider.max=1430;slider.step=10;
   slider.setAttribute('aria-label',tr('Ora da consultare|Time to inspect'));
   slider.oninput=()=>{minute=+slider.value;update()};
   const info=add(body,'details','ob-source');
   add(info,'summary','',tr('Fasce originali|Original periods'));
   const original=add(info,'div','');
   const marker=document.createElement('i');marker.className='ob-marker';
   function update(){
    const selected=groups.find(g=>g.start<=day&&day<=g.end);
    for(const g of groups)g.row.setAttribute('aria-pressed',String(g===selected));
    const {parts,track,day:data}=selected;
    const active=parts.find(p=>p.a<=minute&&minute<p.b);
    marker.remove();
    slider.hidden=!data?.slots?.length;
    slider.value=minute;slider.setAttribute('aria-valuetext',clock(minute));
    let text=title(selected)+' · ';
    if(!slider.hidden){
     track.append(marker);marker.style.left=minute/14.4+'%';
     for(const b of body.querySelectorAll('.ob-track b'))b.hidden=false;
     const textNode=track.querySelectorAll('span')[parts.indexOf(active)]?.querySelector('b');
     if(textNode&&Math.abs((active.a+active.b)/2-minute)*track.clientWidth/1440<32)textNode.hidden=true;
     text+=clock(minute)+' · '+label(active.mode)+' ('+range(active.a,active.b)+')';
    }else text+=track.textContent;
    output.textContent=text;
    original.replaceChildren();
    for(const [a,b,n] of data?.slots||[])add(original,'div','',range(a,b)+' · '+label(n)+' ['+n+']');
    if(slider.hidden)add(original,'div','',track.textContent);
    if(data?.raw)add(original,'code','',data.raw.match(/.{6}/g).join(' '));
   }
   update();
  };
  root.refreshSchedule();
 }
 return {setup,render};
})();
