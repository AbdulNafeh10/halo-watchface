# Draws what shots.mjs recorded, the way the watch would.
import functools, json, math
import numpy as np
from PIL import Image, ImageDraw
A = 'assets/xt/'; shots = json.load(open('dist/shots.json')); faces = []
picture = functools.lru_cache(None)(lambda src: Image.open(A + src).convert('RGBA'))
for s in shots:
    im = Image.new('RGBA', (480, 480), 'black'); rest = s.get('rest')
    live = {'STEP': s['steps'], 'HEART': s['heart'], 'BATTERY': s['battery'], 'WEATHER_CURRENT': s['temp'], 'UVI': s['uv'], 'BIO_CHARGE': s['charge']}
    share = {'STEP': min(1, s['steps'] / s['goal']), 'HEART': ((s['heart'] or 40) - 40) / 150, 'BATTERY': s['battery'] / 100, 'BIO_CHARGE': (s['charge'] or 0) / 100}
    def put(src, x, y):
        p = picture(src); im.alpha_composite(p, (round(x), round(y))); return p.width
    for w in s['drawn']:
        kind = w['kind']
        if not w['visible'] or w.get('show_level') and w['show_level'] != ('ONAL_AOD' if rest else 'ONLY_NORMAL'): continue
        if kind == 'IMG': put(w['src'], w['x'], w['y'])
        if kind == 'IMG_LEVEL' and live[w['type']] is not None:
            n = w['image_length']; t = w['type']
            i = s['sky'] if t == 'WEATHER_CURRENT' else [0, 0, 0, 1, 1, 1, 2, 2, 3, 3, 3, 4][min(11, s['uv'])] if t == 'UVI' else max(0, math.ceil(min(1, share[t]) * n) - 1)
            put(w['image_array'][i], w['x'], w['y'])
        if kind == 'TEXT_IMG':
            v = w['text'] if 'text' in w else live[w['type']]
            srcs = [w['invalid_image']] if v is None else [w['negative_image'] if c == '-' else w['font_array'][int(c)] for c in str(v)] + ([w['unit_en']] if 'unit_en' in w else [])
            total = sum(picture(p).width for p in srcs); assert total <= w['w'], (w, v, total)
            x = w['x'] + {'LEFT': 0, 'RIGHT': w['w'] - total, 'CENTER_H': (w['w'] - total) / 2}[w['align_h']]
            for p in srcs: x += put(p, x, w['y'])
        if kind == 'IMG_TIME':
            x = w['hour_startX']; h = s['hour'] % 12 or 12 if s.get('twelve') else s['hour']
            for c in str(h): x += put(w['hour_array'][int(c)], x, w['hour_startY'])
            x += put(w['hour_unit_en'], x, w['hour_startY'])
            for c in f"{s['minute']:02}": x += put(w['minute_array'][int(c)], x, w['hour_startY'])
    a = np.asarray(im.convert('RGB')); lit = 100 * (a.max(2) > 12).mean()
    if rest: print('always-on lit %.1f%%' % lit); assert lit < 10
    faces.append(im)
faces[0].resize((240, 240), Image.LANCZOS).save(A + 'icon.png'); faces[0].convert('RGB').save('dist/one.png')
mask = Image.new('L', (1920, 1920)); ImageDraw.Draw(mask).ellipse((0, 0, 1919, 1919), fill=255); mask = mask.resize((480, 480))
sheet = Image.new('RGB', (5 * 500 + 20, 1020), (24, 24, 27))
for i, f in enumerate(faces): sheet.paste(f.convert('RGB'), (20 + i % 5 * 500, 20 + i // 5 * 500), mask)
sheet.save('shots.png')
