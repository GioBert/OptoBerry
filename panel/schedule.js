// Event 7543. Preserve the raw day for inspection and only simplify an exact match.
function circulationSlots(raw){
 if(typeof raw!=='string'||!/^[a-f0-9]{48}$/i.test(raw))return [];
 const day=raw.toLowerCase();
 if(day==='00c003000002000002'+'000000'.repeat(5))return ['00c003'];
 return day.match(/.{6}/g);
}
