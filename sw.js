// Casa — service worker: a app abre mais depressa e abre mesmo sem rede, e mostra as notificações dos pedidos.
// Tudo do próprio site vai primeiro à rede (memória só sem rede). versao.txt e o Firebase nunca passam por aqui.
const CACHE = 'compras-2';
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

// notificações (scripts/push.py manda {titulo, texto, url, tag})
self.addEventListener('push', e => {
  let d = {}; try { d = e.data ? e.data.json() : {}; } catch (x) { d = {texto: e.data && e.data.text()}; }
  e.waitUntil(self.registration.showNotification(d.titulo || 'Casa', {body: d.texto || '', icon: 'icones/icone-192.png', badge: 'icones/icone-192.png', tag: d.tag || undefined, renotify: !!d.tag, data: {url: d.url || './'}}));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const alvo = new URL(e.notification.data?.url || './', self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({type: 'window', includeUncontrolled: true}).then(cs => {
    const c = cs.find(x => x.url.startsWith(self.registration.scope));
    if (c) return c.navigate(alvo).then(w => (w || c).focus()).catch(() => c.focus().catch(() => self.clients.openWindow(alvo)));
    return self.clients.openWindow(alvo);
  }));
});
