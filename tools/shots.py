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
            x = w['hour_startX']   # as measured on the watch: every digit moves on by the width of the first picture
            for c in str(h): put(w['hour_array'][int(c)], x, w['hour_startY']); x += picture(w['hour_array'][0]).width + w['hour_space']
            x += picture(w['hour_unit_en']).width
            for c in f"{s['minute']:02}": put(w['minute_array'][int(c)], x, w['hour_startY']); x += picture(w['minute_array'][0]).width + w['minute_space']
    a = np.asarray(im.convert('RGB')); lit = 100 * (a.max(2) > 12).mean()
    if rest: print('always-on lit %.1f%%' % lit); assert lit < 10
    faces.append(im)
faces[0].resize((240, 240), Image.LANCZOS).save(A + 'icon.png'); faces[0].convert('RGB').save('dist/one.png')
ink = {f + c: (lambda x: (int(x[0]), int(x[-1]) + 1))(np.where((np.asarray(picture(f'{f}/{c}.png'))[..., 3] > 127).any(0))[0]) for f in ('hour', 'min/day', 'hour/rest', 'min/rest') for c in '0123456789'}
cell, split = picture('hour/0.png').width, picture('space.png').width; clocks = json.load(open('dist/clocks.json')); starts = {x for *_, x in clocks}; offs, gaps, splits = [], [], []
for f in ('hour', 'min/day', 'hour/rest', 'min/rest'):
    for c in '0123456789': assert picture(f'{f}/{c}.png').width == cell, 'every slot must be the same'
for hour, minute, own in clocks:
    for x0 in starts:   # also at every place an old hour could have left the clock, as if the code never woke up
        x, spots = x0, []
        for f, text in (('hour', hour), ('min/day', minute)):
            for c in text: spots.append((x + ink[f + c][0], x + ink[f + c][1])); x += cell
            x += split
        between = [b[0] - a[1] for a, b in zip(spots, spots[1:])]; assert min(between) >= 8 and spots[0][0] >= 36 and spots[-1][1] <= 480, (hour, minute, x0, spots)
        if x0 == own: offs.append((spots[0][0] + spots[-1][1]) / 2 - 240); splits.append(between.pop(len(hour) - 1)); gaps += between; assert spots[0][0] >= 44 and spots[-1][1] <= 436
print(len(clocks), 'clocks, none can touch; off centre at most', max(map(abs, offs)), 'px; digit gaps', min(gaps), 'to', max(gaps), '; hour to minute', min(splits), 'to', max(splits))
mask = Image.new('L', (1920, 1920)); ImageDraw.Draw(mask).ellipse((0, 0, 1919, 1919), fill=255); mask = mask.resize((480, 480))
sheet = Image.new('RGB', (7 * 500 + 20, 1020), (24, 24, 27))
for i, f in enumerate(faces): sheet.paste(f.convert('RGB'), (20 + i % 7 * 500, 20 + i // 7 * 500), mask)
sheet.save('shots.png')
