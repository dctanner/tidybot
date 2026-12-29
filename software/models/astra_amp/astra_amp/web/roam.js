// This document runs only inside an opaque, network-isolated Roam frame. The
// owner view transfers one channel; it accepts read-only Studio resources only.
function attach(event) {
  if (event.source !== parent || event.data?.kind !== 'tidybot:init' || !event.ports[0]) return;
  removeEventListener('message', attach);
  const port = event.ports[0];
  let id = 0;
  const pending = new Map();
  port.onmessage = ({ data }) => {
    const done = pending.get(data.id);
    if (done) done(data);
  };
  const checks = event.data.checks;
  window.studioStorage = {
    getItem: (key) => checks[key],
    setItem(key, value) {
      checks[key] = value;
      port.postMessage({ key, value });
    },
  };
  window.studioRequest = (path, { signal = AbortSignal.timeout(15000) } = {}) =>
    new Promise((resolve, reject) => {
      const ticket = ++id;
      const cancel = () => {
        pending.delete(ticket);
        reject(Error('Studio request expired'));
      };
      if (signal.aborted) return cancel();
      signal.addEventListener('abort', cancel, { once: true });
      pending.set(ticket, ({ body }) => {
        pending.delete(ticket);
        signal.removeEventListener('abort', cancel);
        if (!body) return reject(Error('Studio service unavailable'));
        if (path.startsWith('/api/frame/') || path.startsWith('/api/depth/')) {
          const mime = path.startsWith('/api/depth/') ? 'jpeg' : 'png';
          return resolve(`data:image/${mime};base64,${body}`);
        }
        resolve(new Response(Uint8Array.from(atob(body), (c) => c.charCodeAt(0))));
      });
      port.postMessage({ id: ticket, path });
    });
  document.addEventListener('click', (event) => {
    const link = event.target.closest('a');
    const path = link?.getAttribute('href');
    if (!Object.hasOwn(downloads, path)) return;
    event.preventDefault();
    const a = document.createElement('a');
    a.href = downloads[path];
    a.download = path.slice(1);
    a.click();
  });
  import('studio:studio.js').catch(() => port.postMessage({ failed: true }));
}
addEventListener('message', attach);
parent.postMessage('tidybot:ready', '*');
