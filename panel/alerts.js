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
   if(!a)return;
   const expanded=log && location.hash==='#events';
   link.dataset.notices=a.active?String(a.count):a.active===null?'?':'';
   // The main dashboard has a persistent data-quality control.
   box.hidden=!expanded&&(a.active===false||(a.active===null&&!!byId('qualityBox')));
   const signature=JSON.stringify([a,en(),expanded]);
   if(box.dataset.current===signature)return;
   box.dataset.current=signature;
   box.replaceChildren();box.dataset.level=a.level;
   const body=el('div','',box);
   el('strong',(a.active===false?'':t(...levels[a.level])+' · ')+title(a),body);
   if(a.count>1)el('div',a.count+t(' segnalazioni attive',' active signals'),body);
   if(a.active&&a.stopped)el('div',t('Compressore spento','Compressor stopped'),body);
   if(a.active)el('div',t('Controlla il display della macchina','Check the controller display'),body);
   if(!expanded)el('a',t('Vedi messaggi ›','View messages ›'),box).href='/#events';
 }
 function timeline(){
   if(!log)return;
   const sig=JSON.stringify([history,en()]);
   if(log.dataset.sig===sig)return;
   log.dataset.sig=sig;
   log.replaceChildren();
   el('h3',t('Ultime 24 ore','Last 24 hours'),log);
   if(!history){el('p',t('Cronologia non disponibile','History unavailable'),log);return}
   if(history.gaps)el('p',t('Registrazione incompleta','Incomplete coverage'),log);
   if(history.truncated)el('p',t('Ultime 80 segnalazioni','Last 80 signals'),log);
   if(!history.events.length)el('p',t('Nessuna segnalazione registrata','No recorded signals'),log);
   for(const a of history.events){
     const line=el('div','',log);line.dataset.level=a.level;
     el('strong',title(a)+' · '+a.code,line);
     const state=a.state==='ended'?t('Segnale cessato','Signal ended')+' '+date(a.end):
       a.state==='gap'?t('Dati interrotti','Data interrupted'):t('Presente al controllo','Present at last check');
     const seconds=Math.max(0,(a.end||a.last)-a.start);
     el('div',date(a.start)+' · '+state+' · '+(a.partial||!a.end?'≥ ':'')+
       Math.floor(seconds/60)+' min '+seconds%60+' s',line);
     if(a.restart)el('div',t('Compressore ripartito ','Compressor restarted ')+date(a.restart),line);
     if(!a.partial){
       const key='optoberry:seen:'+a.source+':'+a.code+':'+a.start;
       const seen=()=>t('Letto su questo dispositivo','Seen on this device');
       if(localStorage.getItem(key))el('small',seen(),line);
       else {
         const button=el('button',t('Segna come letto','Mark as read'),line);
         button.onclick=()=>{
           localStorage.setItem(key,'1');
           button.replaceWith(document.createTextNode(seen()));
         };
       }
     }
     el('small',t(...levels[a.level])+' · '+({'0700':t('Impianto','System'),'0704':t('Compressore 1','Compressor 1'),'0708':t('Compressore','Compressor')})[a.source],line);
   }
   el('p',t('Aggiornato alle ','Updated ')+date(history.now),log);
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
