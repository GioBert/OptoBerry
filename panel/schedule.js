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
