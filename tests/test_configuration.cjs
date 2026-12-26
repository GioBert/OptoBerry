const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const js=fs.readFileSync(__dirname+'/../panel/configuration.js','utf8');
const sandbox={};
vm.runInNewContext(js.slice(js.indexOf('function value('),js.indexOf('function fmt('))+
 js.slice(js.indexOf('function decodePeriods('),js.indexOf('function timetable(')),sandbox);
assert.equal(sandbox.value({size:2,scale:10},[0,'0cfe']),-50);
assert.equal(sandbox.value({size:2,scale:100},[0,'0401']),2.6);
assert.equal(sandbox.value({size:1,scale:1},[0,'00']),0);
assert.equal(sandbox.value({size:2,scale:10},null),null);
assert.equal(sandbox.value({size:2},[0,'0209']),'0x0209');
const decode=sandbox.decodePeriods;
assert.equal(decode('38a002'.padEnd(48,'0'))[0],'07:00–20:00 [2]');
assert.equal(decode('00c001'.padEnd(48,'0'))[0],'00:00–24:00 [1]');
for(const s of ['000000','010601','c00100','ff0001','a04001','a0a001'])assert.equal(decode(s.padEnd(48,'0')),null);
assert.equal(decode('abc'),null);
console.log('Schedule and value checks passed');
