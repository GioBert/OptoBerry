const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const sandbox={};
vm.runInNewContext(fs.readFileSync(__dirname+'/../panel/schedule.js','utf8'),sandbox);
const slots=sandbox.circulationSlots;
const exact='00c003000002000002'+'000000'.repeat(5);
assert.equal(slots(exact).join(''),'00c003');
for(const day of ['00c001'+exact.slice(6),exact.slice(0,-2)+'02','30500388b003'+'000000'.repeat(6)])assert.equal(slots(day).join(''),day);
for(const day of [null,'','0'.repeat(47),'z'.repeat(48)])assert.equal(slots(day).length,0);
