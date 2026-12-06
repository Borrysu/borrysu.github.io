import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const location=new URL('../',import.meta.url);
const file=p=>new URL(p,location);
const read=p=>readFileSync(file(p),'utf8');
const write=(p,s)=>writeFileSync(file(p),s);
let html=read('index.html'),sw=read('sw.js');
const tag=sw.match(/const RELEASE = '([^']+)'/)[1];
assert(sw.includes("const CACHE = 'opp-shell-"+tag+"';"),'worker cache version must agree with script URLs and version polling');
const files=['js/app.js','js/bot_voice.js'];
const signatures=Object.fromEntries(files.map(p=>[p,'sha384-'+createHash('sha384').update(readFileSync(file(p))).digest('base64')]));
const beforeHTML=html,beforeSW=sw;
for(const p of files){
  const escaped=p.replace(/[.]/g,'\\.');
  const re=new RegExp('(<script defer src="'+escaped+'\\?'+tag+'")((?: integrity="[^"]+")?)([^>]*>)','g');
  assert.equal(Array.from(html.matchAll(re)).length,1,p+' must be loaded exactly once with the shell version');
  html=html.replace(re,(_,a,old,c)=>a+' integrity="'+signatures[p]+'"'+c);
}
const wire='const INTEGRITY_BASE = '+JSON.stringify(signatures)+';';
assert.equal((sw.match(/^const INTEGRITY_BASE = .*;$/gm)||[]).length,1);
sw=sw.replace(/^const INTEGRITY_BASE = .*;$/gm,wire);
const app=read('js/app.js');
const stable=app.match(/import\('\.\/adapter\.js\?([^']+)'\)/)[1];
assert(sw.includes("'js/adapter.js?"+stable+"'"));
const mock=read('js/adapter.js').match(/import\('\.\/mock\.js\?([^']+)'\)/)[1];
assert(sw.includes("'js/mock.js?"+mock+"'"));
if(process.argv.includes('--write')){
  write('index.html',html);
  write('sw.js',sw);
}else{
  assert.equal(beforeHTML,html,'shell integrity mismatch: update HTML and worker together for the exact release tree');
  assert.equal(beforeSW,sw,'worker integrity mismatch: update HTML and worker together for the exact release tree');
}
console.log(tag+' HTML/worker integrity matches app.js and bot_voice.js');
