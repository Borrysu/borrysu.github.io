import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
const handlers=new Map(),opened=[],shown=[],focused=[];
let active=[];
const self={
 registration:{scope:'https://example.test/current/',showNotification:async(...args)=>shown.push(args)},
 clients:{matchAll:async()=>active,openWindow:async s=>opened.push(s)},
 addEventListener:(name,fn)=>handlers.set(name,fn),
};
runInNewContext(readFileSync(new URL('../sw.js',import.meta.url),'utf8'),{self,URL});
async function emit(name,fields={}) {
 let pending;handlers.get(name)({...fields,waitUntil:p=>{pending=p;}});await pending;return !!pending;
}
const data={kind:'current-card',item:'ltodo:fixture-1'};
assert.equal(await emit('push',{data:{json:()=>data}}),true);
assert.equal(shown[0][0],'逐流有一張卡');
assert.equal(shown[0][1].data.item,'ltodo:fixture-1');
assert.equal(await emit('push',{data:{json:()=>({kind:'unknown',item:'fixture'})}}),false);
let closed=0;
const tap=d=>emit('notificationclick',{notification:{data:d,close(){closed++}}});
await tap(data);
assert.deepEqual(opened,['https://example.test/current/?item=ltodo%3Afixture-1']);
active=[{url:opened[0],focus:async()=>focused.push(1)}];await tap(data);
assert.equal(focused.length,0);
assert.equal(opened.length,2);
active=[{url:'https://example.test/current/?item=ltodo%3Afixture-2',focus:async()=>focused.push(99)}];await tap(data);
assert.equal(focused.length,0);assert.equal(opened.length,3);
await tap({kind:'current-card',item:'https://example.test/unrelated'});
assert.equal(opened.length,3);assert.equal(closed,3);
console.log('PASS worker: known card only, correct URL, no focus on possibly stale windows');
