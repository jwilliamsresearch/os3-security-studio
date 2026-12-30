"""Runs OS³ inside the visitor's browser. Loaded by worker.js; nothing here is used when OS³ runs on your own computer."""
import io, json, os, sys, time, types
from urllib.parse import urlparse

os.makedirs('/lab/uploads', exist_ok=True)
os.chdir('/lab')

# ---- A pretend network. The SSRF lab really makes its requests, but this is all they can reach.
PRETEND = {
    ('httpbin.org', 80): (200, {'Content-Type': 'application/json'}, '{\n  "origin": "203.0.113.7"\n}'),
    ('jsonplaceholder.typicode.com', 80): (200, {'Content-Type': 'application/json'}, '{\n  "id": 1,\n  "title": "A pretend to-do",\n  "completed": false\n}'),
    ('api.github.com', 80): (200, {'Content-Type': 'application/json'}, '{\n  "login": "octocat",\n  "type": "User"\n}'),
    ('example.com', 80): (200, {'Content-Type': 'text/html'}, '<!doctype html><title>Example Domain</title><h1>Example Domain</h1>'),
    ('127.0.0.1', 5000): (200, {'Content-Type': 'text/html', 'Server': 'Werkzeug'}, '<h1>OS3 internal status</h1>\nDebug: on\nDatabase: /srv/os3/cyber_lab.db\nThis page is only meant to be seen from the server itself.'),
    ('127.0.0.1', 80): (200, {'Content-Type': 'text/html', 'Server': 'nginx'}, '<h1>Welcome to nginx</h1>'),
    ('internal-admin', 8080): (200, {'Content-Type': 'text/html'}, '<h1>Internal admin panel</h1>\nNo login needed: this network is trusted.'),
    ('10.0.0.1', 80): (200, {'Content-Type': 'text/html', 'Server': 'router-httpd'}, '<h1>Office router</h1>\nModel: LAB-1\nConnected devices: 14'),
}
METADATA = {
    '/': 'latest', '/latest': 'dynamic\nmeta-data\nuser-data', '/latest/meta-data': 'hostname\niam/\ninstance-id\nlocal-ipv4',
    '/latest/meta-data/hostname': 'lab-server.example', '/latest/meta-data/instance-id': 'i-0pretend0lab0', '/latest/meta-data/local-ipv4': '10.0.0.15',
    '/latest/meta-data/iam': 'security-credentials/', '/latest/meta-data/iam/security-credentials': 'lab-role',
    '/latest/meta-data/iam/security-credentials/lab-role': '{\n  "AccessKeyId": "PRETEND-KEY-FOR-TEACHING",\n  "SecretAccessKey": "pretend-secret-not-real"\n}',
}


class Response:
    def __init__(self, status, headers, text):
        self.status_code, self.headers, self.text = status, {**headers, 'X-Pretend-Network': 'yes'}, text


class RequestException(IOError):
    pass


def fetch(url, **_):
    u = urlparse(url)
    if u.scheme not in ('http', 'https'):
        raise RequestException(f"No connection adapters were found for '{url}'")
    try:
        port = u.port or 80
    except ValueError:
        raise RequestException('Bad port in the address')
    host = {'localhost': '127.0.0.1', '0.0.0.0': '127.0.0.1', 'www.example.com': 'example.com'}.get(u.hostname, u.hostname)
    if host == '169.254.169.254':
        text = METADATA.get(u.path.rstrip('/') or '/')
        return Response(200 if text else 404, {'Content-Type': 'text/plain'}, text or 'Not Found')
    if (host, port) == ('127.0.0.1', 22):
        raise RequestException("Bad reply from port 22: 'SSH-2.0-OpenSSH_8.0'. An SSH server is listening there.")
    if (host, port) in PRETEND:
        return Response(*PRETEND[host, port])
    raise RequestException(f'Could not connect to {host}:{port}. This copy of OS3 only has a pretend network: try httpbin.org, localhost, 10.0.0.1 or 169.254.169.254.')


requests = types.ModuleType('requests')
requests.get, requests.RequestException = fetch, RequestException
sys.modules['requests'] = requests

import socket  # noqa: E402
socket.gethostbyname = lambda host: host if host.replace('.', '').isdigit() else '10.0.0.8' if host == 'internal-admin' else '203.0.113.80'

_sleep = time.sleep
time.sleep = lambda s: _sleep(s / 4)  # the simulated scans don't need to be slow here

# ---- The app itself, one private copy with its own database and cookies.
from app import create_app  # noqa: E402

flask_app = create_app()
client = flask_app.test_client()


def handle(root, method, path, query, headers, body):
    """Answer one request from the page. `root` is where the lab lives on the website."""
    keep = {k: v for k, v in json.loads(headers).items() if k.lower() in ('content-type', 'user-agent', 'accept', 'x-requested-with')}
    r = client.open(path or '/', base_url='http://localhost' + root, query_string=query, method=method, headers=keep, data=bytes(body), environ_base={'REMOTE_ADDR': '192.0.2.25'})
    h = {k: v for k, v in r.headers.items() if k.lower() not in ('set-cookie', 'content-length', 'strict-transport-security')}
    if 'X-Frame-Options' in h:
        h['X-Frame-Options'] = 'SAMEORIGIN'  # the lab is shown inside its own page
    return r.status_code, json.dumps(h), r.get_data()
