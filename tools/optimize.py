#!/usr/bin/env python3
"""Make every project image fast. Run from the repo root after adding/editing projects:

    python3 tools/optimize.py

For each cover / image in the site-data JSON of index.html it:
  - moves inline base64 images out to images/<id>-NN.webp
  - creates a small variant in images/s/ (covers 480px, images 800px) -> fields m / mw
  - stores the average colour (field c) used as the placeholder while loading
Existing variants are kept, so running it again is safe. Needs: pip install pillow
"""
import base64, json, os, re, sys
from PIL import Image

HTML = 'index.html'
s = open(HTML, encoding='utf8').read()
m = re.search(r'(id="site-data">)(.*?)(</script>)', s, re.S)
data = json.loads(m.group(2))
os.makedirs('images/s', exist_ok=True)
made = 0

def webp(im, path, q):
    im.save(path, 'WEBP', quality=q, method=6)

def process(o, name, main_w, var_w, var_q):
    global made
    if o['src'].startswith('data:'):
        raw = base64.b64decode(o['src'].split(',', 1)[1])
        o['src'] = 'images/%s.webp' % name
        open(o['src'], 'wb').write(raw)
        made += 1
    im = Image.open(o['src'])
    o['w'], o['h'] = im.size
    if im.width > main_w * 1.1:                       # oversized original: shrink it
        im = im.resize((main_w, round(im.height * main_w / im.width)), Image.LANCZOS)
        webp(im, o['src'], 82); o['w'], o['h'] = im.size; made += 1
    if 'c' not in o:
        t = im.convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))
        o['c'] = '#%02x%02x%02x' % t; made += 1
    if im.width > var_w * 1.15 and not (o.get('m') and os.path.exists(o['m'])):
        out = 'images/s/' + os.path.basename(o['src'])
        webp(im.resize((var_w, round(im.height * var_w / im.width)), Image.LANCZOS), out, var_q)
        o['m'], o['mw'] = out, var_w; made += 1

for p in data['projects']:
    process(p['cover'], p['id'] + '-cover', 1200, 480, 70)
    for i, im in enumerate(p['images'], 1):
        process(im, '%s-%02d' % (p['id'], i), 1600, 800, 74)

j = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
open(HTML, 'w', encoding='utf8').write(s[:m.start(2)] + j + s[m.end(2):])
print('done, %d changes' % made)
