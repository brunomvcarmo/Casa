// Lista de compras — service worker: a app abre mais depressa e abre mesmo sem rede.
// Tudo do próprio site vai primeiro à rede (memória só sem rede). versao.txt e o Firebase nunca passam por aqui.
const CACHE = 'compras-1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const req = e.request, u = new URL(req.url);
  if (req.method !== 'GET' || u.origin !== location.origin || u.pathname.endsWith('/versao.txt') || u.pathname.endsWith('/sw.js')) return;
  const chave = req.mode === 'navigate' ? new URL('./', self.registration.scope).href : req;   // a página guarda-se sempre com o mesmo nome
  e.respondWith(fetch(req).then(r => {
    if (r.ok && r.type === 'basic') { const cp = r.clone(); caches.open(CACHE).then(c => c.put(chave, cp)); }
    return r;
  }).catch(async () => (await caches.match(chave)) || Response.error()));
});
