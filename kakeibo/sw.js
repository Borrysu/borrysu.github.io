const V='kk-v37.12';
const ESSENTIAL=['./','orig.html'];
const OPTIONAL=['manifest.json','apple-touch-icon.png?v=20261130b','icon-192.png?v=20261130b','icon-512.png?v=20261130b','icon-maskable-512.png?v=20261130b','favicon-32.png?v=20261130b','icon.svg?v=20261130b'];
// Keep the existing worker/cache until both entry pages download successfully.
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(async c=>{
  await Promise.all(ESSENTIAL.map(u=>c.add(new Request(new URL(u,self.registration.scope),{cache:'reload'}))));
  await Promise.all(OPTIONAL.map(u=>c.add(u).catch(()=>{})));
}).then(()=>self.skipWaiting()));});
// a new version takes over at once and drops only our own older caches (kk- prefix; never touch other panels' caches)
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('kk-')&&k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
const withTimeout=(p,ms)=>new Promise((res,rej)=>{const t=setTimeout(()=>rej(new Error('timeout')),ms);p.then(v=>{clearTimeout(t);res(v);},e=>{clearTimeout(t);rej(e);});});
self.addEventListener('fetch',e=>{
  const r=e.request,u=new URL(r.url);
  if(r.method!=='GET'||u.origin!==location.origin)return; // never touch API / websocket traffic
  const scope=new URL(self.registration.scope).pathname;
  const isOrig=u.pathname===scope+'orig.html';
  const isEntry=isOrig||u.pathname===scope||u.pathname===scope+'index.html';
  const isPage=r.mode==='navigate'||u.pathname.endsWith('/')||u.pathname.endsWith('index.html')||isOrig;
  if(isPage){ // network first (4s cap) so a new deploy shows up; each page keeps its own cached copy (index → './', 原版進化 → 'orig.html')
    const key=isOrig?'orig.html':'./';
    e.respondWith(withTimeout(fetch(r),4000).then(res=>{
      // Leave live HTTP responses unchanged (including existing Pages 404 redirects).
      // Never overwrite an offline entry with an error page.
      if(isEntry&&res.ok){const cp=res.clone();e.waitUntil(caches.open(V).then(c=>c.put(key,cp)).catch(()=>{}));}
      return res;
    }).catch(()=>caches.open(V).then(c=>c.match(key)).then(h=>h||fetch(r))));
    return;
  }
  // libraries and icons: cache first, fill on first use
  e.respondWith(caches.match(r).then(hit=>hit||fetch(r).then(res=>{if(res.ok){const cp=res.clone();caches.open(V).then(c=>c.put(r,cp));}return res;})));
});
