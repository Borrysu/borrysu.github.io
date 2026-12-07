// Cache one exact release within this worker's scope. API and third-party requests go untouched.
const RELEASE = 'v263';
const CACHE = 'opp-shell-v263';
const SCOPE = self.registration.scope;
const INDEX = new URL('index.html', SCOPE).href;
const ASSETS = [
  'css/app.css', 'js/app.js', 'js/demo.js', 'js/bot_face.js',
  'js/bot_voice.js', 'css/next.css', 'css/pix_final.css', 'js/next_ux.js', 'css/v245_feel.css',
  'js/v245_feel.js', 'css/tide_fusion.css', 'js/tide_fusion.js', 'css/spec_v1.css', 'css/zl_top.css', 'js/zl_top.js'
].map(p => new URL(p + '?' + RELEASE, SCOPE).href);
// These stable module URLs are unchanged by this patch. They are still pinned within this release's own cache.
const ADDITIONAL = ['js/adapter.js?v262','js/mock.js?v262','manifest.webmanifest','icons/icon.svg?v=20261124d','icons/icon-192.png?v=20261124d'].map(p=>new URL(p,SCOPE).href);
const SHELL = [INDEX, ...ASSETS, ...ADDITIONAL];
const EXPECT = new Set(SHELL);
const INTEGRITY_BASE = {"js/app.js":"sha384-qyXVv7eUbTtp33u5/yvxdDB322A7GWgXa8KvnnT+sJJ3epfSqoeMttz1vXQu+UsY","js/bot_voice.js":"sha384-dxJnu7Wgh5S5idNiu8eeFwFBQLPh7j7m4w0kRbooIOkHPtXr5jvhJwrpHE1pTkzr"};
const INTEGRITY = new Map(Object.entries(INTEGRITY_BASE).map(([name,hash])=>[new URL(name+'?'+RELEASE,SCOPE).href,hash]));
const req = (url,cache)=>new Request(url,{cache,integrity:INTEGRITY.get(url)||''});
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL.map(url=>req(url,'reload')))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('opp-shell-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r=e.request, u=new URL(r.url);
  if(r.method!=='GET'||u.origin!==location.origin)return;
  const scope=new URL(SCOPE);
  if(r.mode==='navigate'&&(u.pathname===scope.pathname||u.pathname===scope.pathname+'index.html')){
    // Never write a navigation response or its query (which can contain sensitive values) into the shell cache.
    e.respondWith(fetch(r,{cache:'no-cache'}).catch(async()=> (await (await caches.open(CACHE)).match(INDEX)) || Response.error()));
    return;
  }
  if(!EXPECT.has(u.href)||u.href===INDEX)return;
  // Only a version-exact match in this worker's own cache is eligible. Missing assets fail closed.
  e.respondWith((async()=>{
    const cache=await caches.open(CACHE), copy=await cache.match(u.href);
    if(copy)return copy;
    return fetch(req(u.href,'no-cache')).catch(()=>Response.error());
  })());
});
