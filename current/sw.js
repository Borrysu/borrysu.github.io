// 只快取同網域的畫面檔，讓離線時還打得開。API 請求在別的網域，這裡完全不碰。
// 規則：先連網路，連不上才用快取，所以改版後不會卡在舊版。
const CACHE = 'opp-shell-v262-20261204';
const SHELL = ['./', 'index.html', 'css/app.css?v262', 'js/app.js?v262', 'js/adapter.js?v262', 'js/mock.js?v262', 'js/demo.js?v262', 'js/bot_face.js?v262', 'js/bot_voice.js?v262', 'css/next.css?v262', 'css/pix_final.css?v262', 'js/next_ux.js?v262', 'css/v245_feel.css?v262', 'js/v245_feel.js?v262', 'css/tide_fusion.css?v262', 'js/tide_fusion.js?v262', 'css/spec_v1.css?v262', 'css/zl_top.css?v262', 'js/zl_top.js?v262', 'manifest.webmanifest', 'icons/icon.svg?v=20261124d', 'icons/icon-192.png?v=20261124d'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('opp-shell-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin) return;
  const key = u.origin + u.pathname + (u.searchParams.has('k') ? '' : u.search);   // 金鑰 ?k= 不存進快取；?v23 這種版本號保留
  e.respondWith(fetch(r, { cache: 'no-cache' }).then(res => { if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(key, copy)); } return res; })   // no-cache：每次向伺服器確認新版
    .catch(() => caches.match(key, { ignoreSearch: true }).then(m => m || (r.mode === 'navigate' ? caches.match('index.html') : Response.error()))));
});

// Browser handoff is best effort: a same-scope URL, never an arbitrary redirect.
// Existing notification subscriptions are not created or changed by this worker.
function cardDestination(data) {
  if (!data || data.kind !== 'current-card' || typeof data.item !== 'string') return null;
  if (!/^(?:(?:dec|opp|proj|todo|hjob|ltodo|rout):)?[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/.test(data.item)) return null;
  const target = new URL('./', self.registration.scope);
  target.searchParams.set('item', data.item);
  return target;
}
self.addEventListener('push', e => {
  let data;
  try { data = e.data?.json(); } catch (_) { return; }
  if (!cardDestination(data)) return;
  e.waitUntil(self.registration.showNotification('逐流有一張卡', {
    body: '點一下看原卡', data: {kind: 'current-card', item: data.item},
  }));
});
self.addEventListener('notificationclick', e => {
  const target = cardDestination(e.notification.data);
  if (!target) return;
  e.notification.close();
  // An SPA can still carry the old address while showing another card.
  // Request the exact URL rather than focusing a possibly unrelated card or draft.
  if (self.clients.openWindow) e.waitUntil(self.clients.openWindow(target.href));
});
