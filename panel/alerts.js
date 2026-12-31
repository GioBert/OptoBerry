(() => {
 const byId=id=>document.getElementById(id);
 const box=byId('notice'), log=byId('noticeLog'), link=document.querySelector('nav a[href$="#events"]');
 const en=()=>document.documentElement.lang==='en';
 const t=(it,eng)=>en()?eng:it;
 const title=a=>en()?a.en:a.it;
 const levels={info:['Informazione','Information'],attention:['Attenzione','Attention'],
   warning:['Avvertimento','Warning'],lockout:['Blocco','Lockout'],unknown:['Verifica dati','Check data']};
 const date=ts=>new Date(ts*1000).toLocaleString(en()?'en-GB':'it-IT',
   {day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit'});
 function el(tag,text,parent){
   const item=document.createElement(tag);item.textContent=text;parent.append(item);return item;
 }
 let latest, timer, history, busy=false;
 function render(){
   const a=latest;
   if(!a){
     if(log&&location.hash==='#events')byId('activeSignals').textContent=t('Verifica delle segnalazioni…','Checking active messages…');
     return;
   }
   const expanded=log && location.hash==='#events';
   link.dataset.notices=a.active?String(a.count):a.active===null?'?':'';
   // The main dashboard has a persistent data-quality control.
   box.hidden=!expanded&&(a.active===false||(a.active===null&&!!byId('qualityBox')));
   const signature=JSON.stringify([a,en(),expanded]);
   if(expanded&&!a.active)box.hidden=true;
   if(box.dataset.current===signature)return;
   box.dataset.current=signature;
   box.replaceChildren();box.dataset.level=a.level;
   if(expanded){
     const active=byId('activeSignals');
     active.replaceChildren();
     el('h2',t('Segnalazioni attive','Active signals'),active);
     for(const a1 of a.signals||[])el('p',a1.code+' · '+title(a1)+' · '+a1.source,active);
     if(!a.signals?.length)el('p',title(a),active);
     if(a.count>20)el('p',t('Prime 20 segnalazioni','First 20 signals'),active);

   }
   const body=el('div','',box);
   el('strong',(a.active===false?'':t(...levels[a.level])+' · ')+title(a),body);
   if(a.count>1)el('div',a.count+t(' segnalazioni attive',' active signals'),body);
   if(a.active&&a.stopped)el('div',t('Compressore spento','Compressor stopped'),body);
   if(a.active)el('div',t('Controlla il display della macchina','Check the controller display'),body);
   if(!expanded)el('a',t('Vedi messaggi ›','View messages ›'),box).href='/#events';
 }
 function fold(parent,label,id){
   const d=el('details','',parent);d.dataset.fold=id;
   el('summary',label,d);return d;
 }
 function wall(s){
   if(s&&history.demo)return new Date(s+'Z').toLocaleString(en()?'en-GB':'it-IT',
     {day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
   return s?s.slice(8,10)+'/'+s.slice(5,7)+'/'+s.slice(0,4)+' · '+s.slice(11,16):'—'}
 function timeline(){
   if(!log||location.hash!=='#events')return;
   const sig=JSON.stringify([history,en()]);
   if(log.dataset.sig===sig)return;
   log.dataset.sig=sig;
   const open=new Set([...log.querySelectorAll('details[open]')].map(d=>d.dataset.fold));
   const focus=document.activeElement?.closest('[data-fold]')?.dataset.fold;
   log.replaceChildren();
   if(!history){el('p',t('Cronologia non disponibile','History unavailable'),log);return}
   const group=(it,eng)=>{const s=el('section','',log);el('h3',t(it,eng),s);return s};
   const native=group('Cronistoria della regolazione','Controller history');
   if(history.demo)el('p',t('Esempio simulato · orari della regolazione al minuto','Simulated example · controller times to the minute'),native);
   if(history.native?.length&&!history.demo)el('p',history.native.some(a=>(a.start||a.end).source==='A801')?
     t('Memoria della regolazione · solo eventi riconosciuti · precisione al minuto','Controller memory · recognized events only · minute precision'):t('Ultima trascrizione verificata dal display · precisione al minuto','Latest verified display transcription · minute precision'),native);
   if(history.native?.length===0)el('p',t('Nessun episodio interpretabile in questa acquisizione. Consulta il display.','No recognized episodes in this capture. Check the display.'),native);
   if(!history.native)el('p',t('La lista completa è disponibile sul display in Service → Cronistoria segnalazioni. Qui puoi consultare le variazioni dell’ultima registrazione letta.','For the complete list see Service → Message history on the controller. Changes to the latest stored record appear here.'),native);
   for(const a of history.native||[]){
     const row=el('div','',native);row.className='nativeRow';
     el('strong',(a.start||a.end).code,row);
     el('span',t('Comparsa ','Onset ')+wall(a.start?.wall)+t(' → cessazione ',' → clearance ')+wall(a.end?.wall),row);
     el('b',a.minutes==null?t('Durata incerta','Unknown duration'):a.minutes===0?t('Stesso minuto','Same minute'):'≈ '+a.minutes+' min',row);
     if(!history.demo)el('small',t('Posizioni ','Positions ')+(a.start?.id??'—')+' → '+(a.end?.id??'—'),row);
   }
   const stored=history.stored||[];
   if(history.memoryGap)el('small',t('Ultima lettura della memoria non disponibile.','Latest memory reading unavailable.'),native);
   if(stored.length){
     const d=fold(native,t('Ultime registrazioni lette','Latest stored readings')+' · 0710','memory');
     el('p',t('Orario indicativo della centralina. La lettura non distingue comparsa e cessazione.','Indicative controller time. This reading does not identify onset or clearance.'),d);
     if(history.storedTruncated)el('small',t('Ultime 30 variazioni','Latest 30 changes'),d);
     for(const r of stored){
       el('p',(r.code||'—')+' · '+(r.wall?wall(r.wall):t('Orario non verificato','Unverified time')),d);
       el('small',t('Letto il ','Read ')+date(r.acquired)+(r.partial?t(' · prima lettura del tratto',' · first reading in segment'):''),d);
     }
   }
   const obs=group('Osservazioni OptoBerry · 24 ore','OptoBerry observations · 24 hours');
   el('p',t('Gli orari indicano i controlli del Raspberry. Un segnale continuo può comprendere più episodi.','Times refer to Raspberry checks. One continuous signal can cover multiple episodes.'),obs);
   if(history.gaps||history.clock)el('p',history.clock?t('Orologio variato. Gli intervalli sono separati.','Clock changed. Intervals are separated.'):t('Ci sono lacune nelle letture.','Some readings are missing.'),obs).className='gapNote';
   if(history.truncated)el('p',t('Ultime 80 segnalazioni','Last 80 signals'),obs);
   if(!history.events.length)el('p',t('Nessuna segnalazione registrata','No recorded signals'),obs);
   for(const a of history.events){
     const line=el('article','',obs);line.dataset.level=a.level;
     el('strong',a.code+' · '+title(a),line);
     const state=a.state==='ended'?t('Assente al controllo','Absent at check')+' '+date(a.end):
       a.state==='gap'?t('Fine sconosciuta · letture interrotte','End unknown · readings interrupted'):t('Presente al controllo','Present at last check');
     el('div',t('Prima lettura positiva ','First positive reading ')+date(a.start),line);
     el('div',state,line);
     const duration=s=>Math.floor(s/60)+' min '+s%60+' s';
     const bounds=a.before!=null&&a.end!=null&&!(a.markers?.length>1||history.demo);
     const span=bounds?duration(a.last-a.start)+' – '+duration(a.end-a.before):t('non determinabile','unknown');
     el('small',t('Durata stimata · ','Estimated duration · ')+span,line);
     el('small',t('Ultima lettura positiva ','Last positive reading ')+date(a.last)+(a.partial?t(' · inizio incerto',' · start unknown'):''),line);
     if(a.markers?.length>1||history.demo)el('p',t('Più registrazioni nello stesso intervallo. I controlli periodici non distinguono le pause.','Multiple records in one interval. Periodic readings cannot distinguish the pauses.'),line).className='gapNote';
     if(a.restart)el('div',t('Compressore ripartito ','Compressor restarted ')+date(a.restart),line);
     el('small',t(...levels[a.level])+' · '+a.source+' · '+({'0700':t('Impianto','System'),'0704':'EEV1','0708':'VV'})[a.source],line);
     if(!a.partial){
       const key=(history.demo?'optoberry:demo:':'optoberry:seen:')+a.source+':'+a.code+':'+a.start+(history.clock?':'+a.seq:'');
       const seen=()=>t('Letto su questo dispositivo','Seen on this device');
       try{
         if(localStorage.getItem(key))el('small',seen(),line);
         else {
           const button=el('button',t('Segna come letto qui','Mark as read here'),line);
           button.onclick=()=>{
             try{localStorage.setItem(key,'1');button.replaceWith(document.createTextNode(seen()))}
             catch{button.textContent=t('Memoria locale non disponibile','Local storage unavailable')}
           };
         }
       }catch{}
     }
   }
   el('small',t('La presa visione vale solo in questo browser. Non conferma il guasto sulla regolazione.','Read status applies to this browser only. It does not acknowledge faults on the controller.'),obs);
   for(const g of history.guides||[]){
     const [label,...texts]=en()?g.en:g.it;
     const d=fold(log,t('Guida','Guide')+' · '+g.code+' · '+label,'guide'+g.code);
     el('p',t('Solo messaggi generali WO1C con questa sonda. Verifica il testo sul display. Il circuito frigorifero usa anche altri significati.','Only for general WO1C messages with this sensor. Check the display. Refrigerant logs may use a different meaning.'),d);
     for(const value of texts)el('p',value,d);
     el('small',g.references.join(' · ')+' · v'+g.version,d);
   }
   const saved=history.archive;
   if(saved?.runs.length){
     const d=fold(log,t('Archivio locale delle letture','Local reading archive'),'archive');
     el('p',t('Tratti con lo stesso valore, in ordine di acquisizione dal più recente. ','Runs with the same value, newest acquisition first. ')+(saved.truncated?t('Ultimi 80.','Latest 80.'):'') ,d);
     for(const r of saved.runs){
       el('p',r.source+' · '+date(r.start)+' → '+date(r.last),d);
       const origin={initial:t('Prima lettura','First reading'),clock:t('Orologio variato','Clock changed'),gap:t('Dopo una lacuna','After gap'),change:t('Variazione','Change')};
       el('small',origin[r.boundary]+' · '+(!r.valid?t('Dato non valido','Invalid reading'):
         r.codes.length?r.codes.join(', '):t('Nessun codice','No code'))+(r.wall?' · '+wall(r.wall):''),d);
     }
   }
   el('small',t('Aggiornato alle ','Updated ')+date(history.now),log);
   for(const d of log.querySelectorAll('details')){
     d.open=open.has(d.dataset.fold);
     if(d.dataset.fold===focus)d.firstChild.focus({preventScroll:true});
   }
 }
 async function refresh(){
   if(document.hidden)return;
   render();
   if(!log||location.hash!=='#events'||busy)return;
   busy=true;
   try{
     const r=await fetch('/history?key=alerts&hours=24',{signal:AbortSignal.timeout(15000)});
     if(!r.ok)throw Error();
     history=await r.json();
   }catch{history=null}
   finally{busy=false;timeline()}
 }
 function lost(){
   latest={active:null,level:'unknown',it:'Dati avvisi assenti',en:'Alert data unavailable'};render();
 }
 window.updateNotices=a=>{
   clearTimeout(timer);
   if(!a)return lost();
   latest=a;render();timer=setTimeout(lost,16000);
 };
 timer=setTimeout(lost,16000);
 if(!log){
   let stream;
   function connect(){
     stream?.close();
     if(document.hidden)return;
     stream=new EventSource('/events');
     stream.onmessage=e=>{
       if(e.target!==stream)return;
       const data=JSON.parse(e.data);
       window.updateNotices(data.alert);
       window.vitotronicLive?.(data);
     };
   }
   document.addEventListener('visibilitychange',connect);
   connect();
 }
 new MutationObserver(()=>{render();timeline()}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
 window.addEventListener('hashchange',refresh);
 document.querySelector('nav').addEventListener('click',()=>queueMicrotask(refresh));
 document.addEventListener('visibilitychange',refresh);
 if(log){setInterval(refresh,30000);refresh()}
})();
