"""Fetches the pinned pieces for the browser lab and checks each against its published checksum."""
import json,urllib.request,hashlib,base64,tarfile,io,os,sys
out=sys.argv[1]; os.makedirs(out+'/py',exist_ok=True); pure=out.rstrip('/')+'-wheels'; os.makedirs(pure,exist_ok=True)
g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'build'}),timeout=120).read()
V='0.29.0'
m=json.loads(g(f'https://registry.npmjs.org/pyodide/{V}')); b=g(m['dist']['tarball'])
alg,want=m['dist']['integrity'].split('-',1); assert base64.b64encode(hashlib.new(alg,b).digest()).decode()==want
t=tarfile.open(fileobj=io.BytesIO(b))
for n in ('pyodide.js','pyodide.mjs','pyodide.asm.js','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json'):
    open(f'{out}/py/{n}','wb').write(t.extractfile('package/'+n).read())
lock=json.load(open(f'{out}/py/pyodide-lock.json')); P=lock['packages']; todo=['jinja2','markupsafe','bleach','pyyaml','bcrypt','cryptography','hashlib','sqlite3','click']; seen=set()
while todo:
    n=todo.pop()
    if n in seen: continue
    seen.add(n); p=P[n]; todo+=p['depends']; d=g(f'https://cdn.jsdelivr.net/pyodide/v{V}/full/'+p['file_name']); assert hashlib.sha256(d).hexdigest()==p['sha256'],n
    open(f'{out}/py/{p["file_name"]}','wb').write(d); print(n,p['version'],len(d)//1024,'KB')
for n,v in (('flask','2.3.3'),('werkzeug','2.3.7'),('itsdangerous','2.2.0'),('blinker','1.9.0')):
    u=next(x for x in json.loads(g(f'https://pypi.org/pypi/{n}/{v}/json'))['urls'] if x['packagetype']=='bdist_wheel'); d=g(u['url']); assert hashlib.sha256(d).hexdigest()==u['digests']['sha256']
    open(f'{pure}/{u["filename"]}','wb').write(d); print(n,v,len(d)//1024,'KB')
