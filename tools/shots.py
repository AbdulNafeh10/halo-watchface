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
    def sweep(w):   # an arc with flat ends, as the watch draws them
        a, b = w['start_angle'], w['end_angle']; b = a + (b - a) * share[w['type']] if 'type' in w else b; y, x = np.mgrid[0:480, 0:480] - 239.5; at = (np.degrees(np.arctan2(x, -y)) - a) % 360; r = w['radius']; d = abs(np.hypot(x, y) - r)
        long = np.minimum(np.where(at > 180 + (b - a) / 2, at - 360, at), b - a - np.where(at > 180 + (b - a) / 2, at - 360, at)) * r * math.pi / 180; k = np.clip(w['line_width'] / 2 + .5 - d, 0, 1) * np.clip(long + .5, 0, 1); c = np.zeros((480, 480, 4), np.uint8); c[..., :3] = [w['color'] >> 16, w['color'] >> 8 & 255, w['color'] & 255]; c[..., 3] = k * 255; im.alpha_composite(Image.fromarray(c, 'RGBA'))
    for w in s['drawn']:
        kind = w['kind']
        if not w['visible'] or w.get('show_level') and w['show_level'] != ('ONAL_AOD' if rest else 'ONLY_NORMAL'): continue
        if kind == 'ARC_PROGRESS': assert w['end_angle'] - w['start_angle'] <= 360 and w['end_angle'] <= 360 and all(isinstance(w[k], int) for k in ('start_angle', 'end_angle', 'color')), w; sweep(w)
        if kind == 'IMG': put(w['src'], w['x'], w['y'])
        if kind == 'IMG_LEVEL' and live[w['type']] is not None:
            n = w['image_length']; t = w['type']
            i = s['sky'] if t == 'WEATHER_CURRENT' else [0, 0, 0, 1, 1, 1, 2, 2, 3, 3, 3, 4][min(11, s['uv'])] if t == 'UVI' else max(0, math.ceil(min(1, share[t]) * n) - 1)
            put(w['image_array'][i], w['x'], w['y'])
        if kind == 'TEXT_IMG':
            v = w['text'] if 'text' in w else live[w['type']]
            srcs = [w['invalid_image']] if v is None else [w['negative_image'] if c == '-' else w['font_array'][int(c)] for c in str(v)] + ([w['unit_en']] if 'unit_en' in w else [])
            step = lambda p: picture(w['font_array'][0] if p in w['font_array'] else p).width   # seen on the watch: all digits move on by the width of the first
            total = sum(map(step, srcs)); assert total <= w['w'], (w, v, total)
            x = w['x'] + {'LEFT': 0, 'RIGHT': w['w'] - total, 'CENTER_H': (w['w'] - total) / 2}[w['align_h']]
            for p in srcs: put(p, x, w['y']); x += step(p)
        if kind == 'IMG_TIME':
            h = s['hour'] % 12 or 12 if s.get('twelve') else s['hour']
            for part, text in (('hour', str(h)), ('minute', f"{s['minute']:02}")):
                for i, c in enumerate(text): put(w[part + '_array'][int(c)], w[part + '_startX'] + i * (picture(w[part + '_array'][0]).width + w[part + '_space']), w[part + '_startY'])
    a = np.asarray(im.convert('RGB')); lit = 100 * (a.max(2) > 12).mean()
    if rest: print('always-on lit %.1f%%' % lit); assert lit < 10
    faces.append(im)
faces[0].resize((240, 240), Image.LANCZOS).save(A + 'icon.png'); faces[0].convert('RGB').save('dist/one.png')
ink = {f + c: (lambda x: (int(x[0]), int(x[-1]) + 1))(np.where((np.asarray(picture(f'{f}/{c}.png'))[..., 3] > 127).any(0))[0]) for f in ('hour', 'min/day', 'hour/rest', 'min/rest') for c in '0123456789'}
seen = set(); splits = set(); offs = []; calm = []
def spots(hour, minute, folders, hx, hs, mx, ms): return [tuple(x + i * (picture(f + '/0.png').width + space) + e for e in ink[f + c]) for f, text, x, space in ((folders[0], hour, hx, hs), (folders[1], minute, mx, ms)) for i, c in enumerate(text)]
for hour, minute, *at in json.load(open('dist/clocks.json')):
    p = spots(hour, minute, ('hour', 'min/day'), *at[:4]); gaps = [b[0] - a[1] for a, b in zip(p, p[1:])]; split = gaps.pop(len(hour) - 1); seen.update(gaps)
    off = (p[0][0] + p[-1][1]) / 2 - 240; offs.append(off); splits.add(split)
    assert abs(off) <= 1 and 26 <= split <= 28 and all(3 <= g <= 18 for g in gaps) and p[-1][1] - p[0][0] <= 402, (hour, minute, p)
    q = spots(hour, minute, ('hour/rest', 'min/rest'), *at[4:]); calm += [b[0] - a[1] for a, b in zip(q, q[1:])]; assert min(calm) >= 8 and q[0][0] >= 39 and q[-1][1] <= 441, (hour, minute, q)
print('always-on digits are never closer than', min(calm), 'px')
print('2880 clocks: off centre at most', max(map(abs, offs)), 'px, digit gaps', sorted(seen), 'hour to minute', sorted(splits))
mask = Image.new('L', (1920, 1920)); ImageDraw.Draw(mask).ellipse((0, 0, 1919, 1919), fill=255); mask = mask.resize((480, 480))
sheet = Image.new('RGB', (7 * 500 + 20, 1020), (24, 24, 27))
for i, f in enumerate(faces): sheet.paste(f.convert('RGB'), (20 + i % 7 * 500, 20 + i // 7 * 500), mask)
sheet.save('shots.png')
