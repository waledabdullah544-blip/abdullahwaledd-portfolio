#!/usr/bin/env python3
"""Make every project image fast. Run from the repo root after adding/editing projects:

    python3 tools/optimize.py

For each cover / image in the site-data JSON of index.html it:
  - moves inline base64 images out to images/<id>-NN.webp
  - caps oversized dimensions (covers 1080px, images 1280px) at optimal WebP quality
  - creates a small variant in images/s/ (covers 480px, images 640px) -> fields m / mw
  - stores the average colour (field c) used as the placeholder while loading
  - removes unused orphaned image files from images/
Needs: pip install pillow
"""
import base64, io, json, os, re
from PIL import Image

HTML = 'index.html'
s = open(HTML, encoding='utf8').read()
m = re.search(r'(id="site-data">)(.*?)(</script>)', s, re.S)
data = json.loads(m.group(2))
os.makedirs('images/s', exist_ok=True)
made = 0

def enc_webp(im, q):
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=q, method=6)
    return buf.getvalue()

def process(o, name, main_w, main_q, var_w, var_q):
    global made
    if o['src'].startswith('data:'):
        raw = base64.b64decode(o['src'].split(',', 1)[1])
        o['src'] = 'images/%s.webp' % name
        open(o['src'], 'wb').write(raw)
        made += 1
    orig_size = os.path.getsize(o['src'])
    im = Image.open(o['src']).convert('RGB')
    if im.width > main_w * 1.08:
        im = im.resize((main_w, round(im.height * main_w / im.width)), Image.LANCZOS)
        raw = enc_webp(im, main_q)
        if len(raw) < orig_size:
            open(o['src'], 'wb').write(raw)
            made += 1
        else:
            im = Image.open(o['src']).convert('RGB')
    else:
        raw = enc_webp(im, main_q)
        if len(raw) < orig_size * 0.96:
            open(o['src'], 'wb').write(raw)
            made += 1
    o['w'], o['h'] = im.size
    t = im.resize((1, 1), Image.BOX).getpixel((0, 0))
    o['c'] = '#%02x%02x%02x' % t

    out = 'images/s/' + os.path.basename(o['src'])
    if im.width > var_w * 1.1:
        sim = im.resize((var_w, round(im.height * var_w / im.width)), Image.LANCZOS)
        sraw = enc_webp(sim, var_q)
        if not os.path.exists(out) or len(sraw) < os.path.getsize(out) * 0.96 or Image.open(out).width != var_w:
            open(out, 'wb').write(sraw)
            made += 1
        o['m'], o['mw'] = out, var_w
    elif o.get('m'):
        del o['m']
        o.pop('mw', None)

for p in data['projects']:
    process(p['cover'], p['id'] + '-cover', 1080, 74, 480, 64)
    for i, im in enumerate(p['images'], 1):
        process(im, '%s-%02d' % (p['id'], i), 1280, 72, 640, 62)

# Clean orphaned image files
referenced = set()
for p in data['projects']:
    for o in [p['cover']] + p['images']:
        referenced.add(o['src'])
        if o.get('m'):
            referenced.add(o['m'])
removed = 0
for root, _, files in os.walk('images'):
    for f in files:
        path = os.path.join(root, f)
        if path not in referenced:
            os.remove(path)
            removed += 1

j = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
open(HTML, 'w', encoding='utf8').write(s[:m.start(2)] + j + s[m.end(2):])
print('done, %d optimized, %d unused removed' % (made, removed))
