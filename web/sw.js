/* Servicio sin conexión: guarda la "carcasa" de la app. Los datos (API) nunca se guardan en caché. */
const VERSION = "gastos-v3";
const CARCASA = ["/", "/index.html", "/styles.css", "/app.js", "/utiles.js", "/manifest.webmanifest", "/iconos/icono-192.png", "/iconos/icono-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(CARCASA)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin || !CARCASA.includes(url.pathname)) return; // API: siempre a la red
  e.respondWith(
    fetch(e.request).then((r) => { if (r.ok) { const copia = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copia)); } return r; })
      .catch(() => caches.match(e.request))
  );
});
