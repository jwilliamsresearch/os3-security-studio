// Python, and the whole of OS³, running in a background thread of the visitor's browser.
importScripts('./py/pyodide.js');
const say = (step, text) => postMessage({ step, text });
let handle;
const ready = (async () => {
  say(1, 'Loading Python');
  const py = await loadPyodide({ indexURL: './py/' });
  say(2, 'Loading libraries');
  await py.loadPackage(['jinja2', 'bleach', 'pyyaml', 'bcrypt', 'cryptography', 'hashlib', 'sqlite3', 'click'], { messageCallback: () => {} });
  say(3, 'Setting up your lab');
  const [zip, boot] = await Promise.all([get('./os3.zip').then((r) => r.arrayBuffer()), get('./boot.py').then((r) => r.text())]);
  py.FS.mkdirTree('/lab');
  py.unpackArchive(zip, 'zip', { extractDir: '/lab' });
  py.runPython("import sys; sys.path.insert(0, '/lab')");
  await py.runPythonAsync(boot);
  handle = py.globals.get('handle');
  say(4, 'Ready');
})().catch((e) => postMessage({ failed: String((e && e.message) || e).slice(-400) }));

async function get(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r;
}

onmessage = async ({ data }) => {
  await ready;
  try {
    const out = handle(data.root, data.method, data.path, data.query, JSON.stringify(data.headers), new Uint8Array(data.body));
    const [status, headers, body] = out.toJs();
    out.destroy();
    postMessage({ id: data.id, status, headers: JSON.parse(headers), body }, [body.buffer]);
  } catch (e) {
    postMessage({ id: data.id, status: 500, headers: { 'Content-Type': 'text/plain' }, body: new TextEncoder().encode(String(e.message || e)) });
  }
};
