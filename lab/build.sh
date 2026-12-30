#!/bin/bash
# Builds the version of OS³ that runs in the browser. Usage: lab/build.sh <output folder>
# Downloads pinned copies of Pyodide and the Python libraries, checks each against its published checksum, and packs the app beside them.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); out=$(mkdir -p "$1" && cd "$1" && pwd)
[ -f "$out/py/pyodide.asm.wasm" ] || python3 "$here/fetch.py" "$out"
cp "$here"/{index.html,sw.js,worker.js,boot.py} "$out/"
mkdir -p "$out/static"; cp -r "$here"/../static/. "$out/static/"
python3 - "$here/.." "$out" <<'P'
import sys, zipfile, pathlib
root, out = map(pathlib.Path, sys.argv[1:])
with zipfile.ZipFile(out / 'os3.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for d in ('app', 'templates'):
        for f in sorted((root / d).rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                z.write(f, f.relative_to(root))
    for w in sorted((out.parent / (out.name + '-wheels')).glob('*.whl')):
        with zipfile.ZipFile(w) as src:
            for n in src.namelist():
                z.writestr(n, src.read(n))
P

du -sh "$out"
