// Hands every request under run/<copy>/ to the copy of OS³ in the page that owns it. Nothing in the lab reaches a server.
const base = new URL('./', self.location).pathname;
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  const m = u.origin === self.location.origin && u.pathname.startsWith(base + 'run/') && u.pathname.slice(base.length + 4).match(/^(\w+)(\/.*)?$/);
  if (!m) return;
  const [, copy, path = '/'] = m;
  if (path.startsWith('/static/')) return e.respondWith(fetch(base + path.slice(1)));
  e.respondWith(ask(e.request, copy, path, u.search.slice(1)));
});

async function ask(request, copy, path, query) {
  const body = request.method === 'GET' || request.method === 'HEAD' ? new ArrayBuffer(0) : await request.arrayBuffer();
  const pages = (await self.clients.matchAll({ type: 'window' })).filter((c) => [base, base + 'index.html'].includes(new URL(c.url).pathname));
  const answer = await new Promise((done) => {
    const none = setTimeout(() => done(null), 4000);
    if (!pages.length) { clearTimeout(none); done(null); }
    for (const page of pages) {
      const { port1, port2 } = new MessageChannel();
      port1.onmessage = ({ data }) => (data.mine ? clearTimeout(none) : done(data));
      page.postMessage({ copy, method: request.method, path, query, root: `${base}run/${copy}`, headers: Object.fromEntries(request.headers), body }, [port2]);
    }
  });
  if (!answer) return Response.redirect(base, 302); // that copy has been closed
  const { status, headers } = answer;
  if (status >= 300 && status < 400 && headers.Location) return Response.redirect(new URL(headers.Location, new URL(`${base}run/${copy}${path}`, self.location)), status);
  return new Response([204, 304].includes(status) ? null : answer.body, { status, headers });
}
