# Draws every picture the watch face uses, and writes their widths to watchface/size.js.
import json, math, os, shutil
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
import icons
from paint import *

OUT = 'assets/xt/'
LEVELS, CELLS = 25, 20                     # gauge and battery positions
HALF = [round(math.degrees(math.asin((wide(t, 21) / 2 + 17) / 230))) for t in ('0', '00', '000', '0,000', '00,000')]   # degrees kept free each side of six o'clock
UV = ('6BE896', 'FFD84A', 'FF9F45', 'FF7A6B', 'D59BFF')   # low to extreme
AOD, AOD2 = 'DADADE', '85858C'

def save(rgb, alpha, name, box=(0, 0, 480, 480)):   # colours and coverage at 4x, down to one watch pixel
    x0, y0, x1, y1 = (round(v * S) for v in box); a = np.clip(alpha[y0:y1, x0:x1], 0, 1); c = col(rgb) if isinstance(rgb, str) else rgb[y0:y1, x0:x1]
    p = np.dstack([np.broadcast_to(c, a.shape + (3,)) * a[..., None], a]); h, w = a.shape; p = p.reshape(h // S, S, w // S, S, 4).mean((1, 3)); k = p[..., 3:]
    im = np.dstack([np.where(k > 0, p[..., :3] / np.maximum(k, 1e-6), 0), k]); Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(OUT + name, optimize=True)
def arc(cx, cy, r, w, start, sweep, value):
    f = Halo(); f.band(cx, cy, r, w, start, sweep, value, WHITE); return f.c[..., 0]

def word(name, text, h, color, a=1, w=.15, gap=.17, pad=(6, 8), shadow=0, fade=None, cell=0, lead=None):   # one glyph or word; its side margins are half the letter gap
    ink = wide(text, h, w, gap); W = cell or round(ink + gap * h); M = round((h + pad[0] + pad[1] + 60) * S); M = max(M, (W + 60) * S); x = 20 + ((W - ink) / 2 if lead is None else lead); base = 20 + pad[0] + h
    m = T.draw(text, x, base, h, w, gap, M, S) if text.strip() else np.zeros((M, M), np.float32); rgb = np.broadcast_to(col(color or WHITE), (M, M, 3)); alpha = m * a
    if fade: t = np.clip((np.arange(M) / S - base + h) / h, 0, 1)[:, None, None]; rgb = np.broadcast_to(col(fade[0]) * (1 - t) + col(fade[1]) * t, (M, M, 3))
    if shadow:
        s = np.roll(gaussian_filter(m, 2.6 * S), round(2.2 * S), 0) * shadow; alpha = m + s * (1 - m); rgb = rgb * (m / np.maximum(alpha, 1e-6))[..., None]
    save(rgb, alpha, name, (20, 20, 20 + W, 20 + pad[0] + h + pad[1])); return W
def digits(folder, h, color, a=1, **k):   # the watch steps by the width of the first digit, so they all get the same
    k = dict(cell=round(wide('0', h, k.get('w', .15), k.get('gap', .17)) + k.get('gap', .17) * h)) | k
    for c in '0123456789': word(f'{folder}/{c}.png', c, h, color, a, **k)
CELL, LEAD, SPLIT = 100, 8, 27             # clock digits: slot width, room for the shadow, gap between hours and minutes
BOLD, THIN = dict(w=.158, gap=.122), dict(w=.092, gap=.135)
def edges(style):   # where the ink of each digit really starts and ends
    out = []
    for c in '0123456789': x = np.where((T.draw(c, 40, 160, 118, *style.values(), 200 * S, S) > .5).any(0))[0]; out.append((x[0] / S - 40, (x[-1] + 1) / S - 40))
    return out
def slots(folder, color, style, **k):   # clock digits, all starting at the same spot in their slot
    for c, (left, _) in zip('0123456789', edges(style)): word(f'{folder}/{c}.png', c, 118, color, **(dict(cell=CELL, lead=LEAD - left, pad=(6, 12)) | style | k))
def spacing(style):   # the width of each digit, and how far the second digit of every pair sits from the first
    ink = [b - a for a, b in edges(style)]; close = lambda a, b: T.TIGHT.get(a + b, 0) - .03 * (b == '4')   # the slope of a 4 leaves air on its left
    return [round(w) for w in ink], [[round(ink[int(a)] + (style['gap'] + close(a, b)) * 118) for b in '0123456789'] for a in '0123456789']

def scene(tone):
    f = Halo(); f.c = dial(tone)
    for cx in (122, 240, 358): f.band(cx, 319, 42.5, 7, 225, 270, 1, '000000', alpha=.30)
    f.band(240, 240, 177, 3.6, 169, 22, 1, '000000', alpha=.34)
    im = f.c.reshape(480, S, 480, S, 3).mean((1, 3)); top = np.array([31, 63, 31]); fine = np.random.default_rng(1).random((480, 480, 3)); fine += .5 * (fine - gaussian_filter(fine, (1.2, 1.2, 0)))
    k = np.clip(np.floor(im * top + (fine - fine.min()) / (fine.max() - fine.min())), 0, top).astype(int)   # the watch keeps 16 bit colour, so spread the rounding out here instead of letting it band
    Image.fromarray(np.stack([k[..., 0] << 3 | k[..., 0] >> 2, k[..., 1] << 2 | k[..., 1] >> 4, k[..., 2] << 3 | k[..., 2] >> 2], -1).astype(np.uint8)).save(OUT + f'dial/{tone}.png', optimize=True)
    slots(f'min/{tone}', None, THIN, shadow=.26, fade=(WHITE, DIAL[tone][4]))
def caps(tone):   # the round ends of the ring, drawn at every half pixel so they sit right on it
    for name, c in zip(('first', 'last'), DIAL[tone][3:]):
        for x in (0, 1):
            for y in (0, 1): save(c, np.clip((4.5 - np.hypot(X - 6 - x / 2, Y - 6 - y / 2)) * S + .5, 0, 1), f'cap/{tone}/{name}{x}{y}.png', (0, 0, 12, 12))
def channel(n):   # the groove the step ring runs in, open at the bottom for a step count of n digits
    run = 180 + HALF[n - 1], 360 - 2 * HALF[n - 1]; dark = arc(240, 240, 230.5, 15, *run, 1) * .30; light = arc(240, 240, 223.4, .8, *run, 1) * .13; both = dark + light * (1 - dark)
    save(np.broadcast_to((light * (1 - dark) / np.maximum(both, 1e-6))[..., None], (N, N, 3)), both, f'channel/{n}.png')
def gauge(job):
    name, tint, i = job; save(tint, arc(240, 240, 42.5, 7, 225, 270, max(.004, i / LEVELS)), f'{name}/{i}.png', (192, 192, 288, 288))
def rest():
    size = {}
    slots('hour', None, BOLD, shadow=.26, fade=(WHITE, 'EEF2F8')); slots('hour/rest', AOD, BOLD, lead=None)
    slots('min/rest', AOD, THIN, lead=None); size |= dict(HALF=HALF, RING=[[int(c, 16) for c in d[3:]] for d in DIAL.values()], CELL=CELL, LEAD=LEAD, SPLIT=SPLIT); size['HOUR'], size['HOUR_NEXT'] = spacing(BOLD); size['MINUTE'], size['MINUTE_NEXT'] = spacing(THIN)
    Image.new('RGBA', (4, 4)).save(OUT + 'blank.png')
    k = dict(gap=.26); size['DATE'] = {}
    for folder, color, a in (('date', WHITE, .72), ('date/rest', AOD2, 1)):
        for t in [*'0123456789', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN', 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']: size['DATE'][t] = word(f'{folder}/{t}.png', t, 16, color, a, **k)
    size['STEP'] = {}
    for folder, color in (('step', WHITE), ('step/rest', AOD2)):
        for c, n in [*zip('0123456789', '0123456789'), (',', 'comma')]: size['STEP'][n] = word(f'{folder}/{n}.png', c, 21, color)
    digits('value', 26, WHITE); word('value/none.png', '-', 26, WHITE, .5)
    for folder, color in (('temp', WHITE), ('temp/rest', AOD2)): digits(folder, 24, color); word(f'{folder}/degree.png', '~', 24, color); word(f'{folder}/minus.png', '-', 24, color); word(f'{folder}/none.png', '-', 24, color, .5)
    digits('uv', 22, WHITE); word('uv/none.png', '-', 22, WHITE, .5); word('uv/label.png', 'UV', 18, WHITE, .72)
    for i, c in enumerate(UV): word(f'uv/level{i + 1}.png', 'UV', 18, c)
    for folder, color, a in (('cell', WHITE, .8), ('cell/low', AMBER, .92)): digits(folder, 18, color, a, gap=.2); word(f'{folder}/percent.png', '%', 18, color, a, gap=.2)
    for i in range(1, CELLS + 1): save(AMBER if i <= 3 else WHITE, arc(240, 240, 177, 3.6, 191 - 22 * i / CELLS, 22, i / CELLS), f'battery/{i}.png', (200, 408, 280, 424))
    for name, tint in (('bed', SLEEP), ('heart', PULSE), ('bolt', CHARGE), ('drop', '7FE0FF')):
        Image.fromarray((mark(name) * 255).astype(np.uint8)).resize((40, 40), Image.LANCZOS).save(OUT + 'x.png'); a = np.asarray(Image.open(OUT + 'x.png')); rgb = np.broadcast_to((col(tint) * 255).astype(np.uint8), (40, 40, 3)); Image.fromarray(np.dstack([rgb, a]), 'RGBA').save(OUT + f'{name}.png', optimize=True)
    os.remove(OUT + 'x.png'); assert len(icons.SET) == 29
    for i, make in enumerate(icons.SET):
        ic = icons.Icon(); make(ic); a = np.asarray(ic.im)[..., 3].max(0); xs = np.where(a > 12)[0]; im = Image.new('RGBA', ic.im.size)
        if len(xs): im.paste(ic.im.crop((xs[0], 0, xs[-1] + 1, ic.im.height)), (im.width - (xs[-1] + 1 - xs[0]), 0))   # pushed right, so the gap to the temperature never changes
        im.convert('RGBa').resize((icons.W, icons.H), Image.LANCZOS).convert('RGBA').save(OUT + f'weather/{i}.png', optimize=True)
    with open('watchface/size.js', 'w', newline='\n') as f: f.write('// Written by tools/art.py: picture widths in watch pixels\n' + ''.join(f'export const {k} = {json.dumps(v)}\n' for k, v in size.items()))
def run(job): return job[0](*job[1:])
if __name__ == '__main__':
    for d in ('time', 'rest', 'ring', 'cover', 'small', 'battery', 'weather', 'fonts'): shutil.rmtree(OUT + d, ignore_errors=True)   # the first design's art
    for f in ('dot.png', 'track.png', 'space.png'): os.path.exists(OUT + f) and os.remove(OUT + f)
    for d in ('dial', 'channel', 'sleep', 'pulse', 'charge', 'hour/rest', 'min/rest', *(f'min/{t}' for t in DIAL), *(f'cap/{t}' for t in DIAL), 'date/rest', 'step/rest', 'value', 'temp/rest', 'uv', 'cell/low', 'battery', 'weather'): os.makedirs(OUT + d, exist_ok=True)
    jobs = [(rest,), *((scene, t) for t in DIAL), *((caps, t) for t in DIAL), *((channel, n) for n in range(1, 6)), *((gauge, (n, t, i)) for n, t in (('sleep', SLEEP), ('pulse', PULSE), ('charge', CHARGE)) for i in range(1, LEVELS + 1))]
    with ProcessPoolExecutor(5) as pool: list(pool.map(run, jobs))
