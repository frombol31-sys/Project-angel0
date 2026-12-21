// Definitive Edition офлайн: меню, «Зацепер», «Конечная» и шрифты.
// Gore Zone ставит свой service worker в gorezone/ и кэширует себя сама.
const CACHE = 'trilogy-de-v10';
const FILES = ['./', './index.html', './manifest.json', './icon-192.png', './icon-512.png', './art/zaceper.jpg', './art/gorezone.jpg', './art/konechnaya.jpg', './cutscenes/index.html',
  './zaceper/index.html', './konechnaya/index.html', './fonts/fonts.css', './gorezone/fonts/fonts.css', "./fonts/Inter-cyrillic-ext-a48c28.woff2","./fonts/Inter-cyrillic-f03262.woff2","./fonts/Inter-latin-8143a9.woff2","./fonts/Inter-latin-ext-e3f2b0.woff2","./fonts/Oswald-cyrillic-db2216.woff2","./fonts/Oswald-cyrillic-ext-6b10e1.woff2","./fonts/Oswald-latin-ed56cb.woff2","./fonts/Oswald-latin-ext-31399e.woff2","./fonts/RubikMonoOne-cyrillic-642fe5.woff2","./fonts/RubikMonoOne-latin-443c7e.woff2","./fonts/RubikMonoOne-latin-ext-6440ee.woff2", "./gorezone/fonts/Oswald-cyrillic-db2216.woff2","./gorezone/fonts/Oswald-cyrillic-ext-6b10e1.woff2","./gorezone/fonts/Oswald-latin-ed56cb.woff2","./gorezone/fonts/RubikWetPaint-cyrillic-ext-94dafe.woff2","./gorezone/fonts/RubikWetPaint-cyrillic-feed60.woff2","./gorezone/fonts/RubikWetPaint-latin-77da82.woff2","./gorezone/fonts/RussoOne-cyrillic-54efa9.woff2","./gorezone/fonts/RussoOne-latin-b8b6da.woff2"];
self.addEventListener('install', (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES.flat())).then(() => self.skipWaiting())));
self.addEventListener('activate', (e) => e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith('trilogy-de-') && k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())));
// сеть первой, чтобы обновления доходили; без сети — из кэша
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then((r) => {
    if (r.ok) { const copy = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); }
    return r;
  }).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
