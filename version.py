"""Run after any change to the offline guide. No external dependencies."""
import base64
import hashlib
import json
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parent
page = root / 'index.html'
worker = root / 'sw.js'
image = root / 'bangkok-27.png'
tag = b'<meta name="guide-version" content="">'
manifest = b'const release = {};'

def normalized(path, pattern, placeholder):
    result, count = re.subn(pattern, placeholder, path.read_bytes())
    if count != 1:
        raise SystemExit(f'Expected one release marker in {path.name}')
    return result

html = normalized(page, br'<meta name="guide-version" content="[0-9a-f]*">', tag)
script = normalized(worker, br'(?m)^const release = .*?;$', manifest)
png = image.read_bytes()
digest = lambda data: hashlib.sha256(data).digest()
version = digest(digest(html) + digest(png) + digest(script)).hex()[:24]
html = html.replace(tag, tag.replace(b'""', b'"' + version.encode() + b'"'))
files = {name: 'sha256-' + base64.b64encode(digest(data)).decode()
         for name, data in [(page.name, html), (image.name, png)]}
meta = json.dumps(dict(version=version, files=files), separators=(',', ':')).encode()
script = script.replace(manifest, b'const release = ' + meta + b';')
for path, data in [(page, html), (worker, script)]:
    if path.read_bytes() == data:
        continue
    if '--check' in sys.argv:
        raise SystemExit('Offline version out of date. Run python3 version.py')
    path.write_bytes(data)
print('Bangkok offline', version)
