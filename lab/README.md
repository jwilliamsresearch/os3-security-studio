# OS³ in the browser

`lab/build.sh <folder>` builds the version at https://jwilliamsresearch.github.io/os3-security-studio/lab/ (the `lab` folder of the `gh-pages` branch).

- `index.html` is the page around the lab, and owns one private copy of OS³.
- `worker.js` runs Python and the Flask app in a background thread, using [Pyodide](https://pyodide.org) (MPL 2.0).
- `sw.js` hands each request from the lab to that copy, so none reach a server.
- `boot.py` starts the app and gives the SSRF lab a pretend network.
- `fetch.py` downloads the pinned libraries and checks them against their published checksums.
