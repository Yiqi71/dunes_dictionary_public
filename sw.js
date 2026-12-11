// Keep this URL so existing PSA installations can replace the offline worker.
self.addEventListener('install', (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    await caches.delete('dunes-v13');
    await self.registration.unregister();
  })());
});
