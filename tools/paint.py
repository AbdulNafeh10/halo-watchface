# The brush: colours, the sunray dial, and shapes drawn at 4x on a 480 px canvas.
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
import halotype as T
import icons
S = 4; N = 480 * S; Q = 12
Y, X = (np.mgrid[0:N, 0:N].astype(np.float32) + .5) / S
WHITE = 'FFFFFF'
col = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
SLEEP, PULSE, CHARGE, AMBER = 'B3B8FF', 'FF7F86', '56E8D0', 'F2B96B'
# sheen, body, shade, then the ring from start to tip: the whole face follows the time of day
DIAL = dict(morning=('3E9E9C', '10474F', '031318', '34C9AC', 'D6FFEC'), day=('4A8FD2', '123A6B', '040D1D', '3AA2FF', 'CDEFFF'),
            dusk=('B9647A', '532343', '150817', 'FF7C80', 'FFDDB4'), night=('5C5CA2', '1F2049', '060717', '8580FF', 'E6DDFF'))
RAD, TH = np.hypot(X - 240, Y - 240), np.arctan2(Y - 240, X - 240)
def noise(n, width, seed):
    k = np.exp(-.5 * (np.arange(-4 * width, 4 * width + 1) / width) ** 2); a = np.random.default_rng(seed).normal(size=n); a = np.convolve(np.r_[a[-4 * width:], a, a[:4 * width]], k, 'valid'); return a / a.std()
def dial(c):
    a, b, d = map(col, DIAL[c][:3]); r = RAD / 240; n = 4096; g = noise(n, 5, 3) * .55 + noise(n, 16, 4) * .45
    grain = np.interp((TH + math.pi) / math.tau * n, np.arange(n + 1), np.r_[g, g[0]]); w = np.cos(TH - math.radians(-58))
    sheen = np.abs(w) ** 6 * np.where(w > 0, 1, .62) + .16 * np.abs(np.sin(TH - math.radians(-58))) ** 10; out = np.clip(r * 1.35, 0, 1) ** .8
    v = np.clip(sheen * .78 * out + .08 + grain * (.012 + .036 * sheen) * np.clip(r * 2.4, 0, 1), 0, 1)[..., None]; f = np.clip((r - .45) / .55, 0, 1)[..., None] ** 2 * .78
    return ((b * (1 - v) + a * v) * (1 - f) + d * f).astype(np.float32)
class Halo:
    def __init__(s): s.c = np.zeros((N, N, 3), np.float32)
    def put(s, a, x, y, color, q=Q):   # a mask or RGBA picture with its top left at x, y
        rgba = a.ndim == 3; h, w = a.shape[:2]; W, H = round(w * S / q), round(h * S / q); x0, y0 = round(x * S), round(y * S)
        im = Image.fromarray((a * 255).astype(np.uint8)); im = im.convert('RGBa').resize((W, H), Image.LANCZOS).convert('RGBA') if rgba else im.resize((W, H), Image.LANCZOS)
        p = np.asarray(im, np.float32) / 255; m = p[..., 3:] if rgba else p[..., None]; t = p[..., :3] if rgba else (col(color) if isinstance(color, str) else color)
        part = s.c[y0:y0 + H, x0:x0 + W]; part[:] = part * (1 - m) + m * t
    def over(f, m, color, box=None):   # box: where the mask sits; colour may be a picture of the same size
        y, x = box or (0, 0); part = f.c[y:y + m.shape[0], x:x + m.shape[1]]; m = m[..., None]; part[:] = part * (1 - m) + m * (col(color) if isinstance(color, str) else color)
    def spot(f, m, color, a=1, shadow=0, fade=None):   # paint only the part of the canvas the mask touches
        ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
        if not len(ys): return
        p = 40; y0, y1, x0, x1 = max(0, ys[0] - p), min(N, ys[-1] + p), max(0, xs[0] - p), min(N, xs[-1] + p); c = m[y0:y1, x0:x1]
        if shadow: f.over(np.roll(gaussian_filter(c, 2.6 * S), round(2.2 * S), 0) * shadow, '000000', (y0, x0))
        if fade: t = np.clip((np.arange(y0, y1) - ys[0]) / (ys[-1] - ys[0]), 0, 1)[:, None, None]; color = col(fade[0]) * (1 - t) + col(fade[1]) * t
        f.over(c * a, color, (y0, x0))
    def type(f, t, x, base, h, color=WHITE, a=1, w=.15, gap=.17, anchor=.5, **k): f.spot(T.draw(t, x - wide(t, h, w, gap) * anchor, base, h, w, gap, N, S), color, a, **k)
    def band(f, cx, cy, r, w, start, sweep, value, a, b=None, alpha=1, tip=None, shadow=0):   # an arc with round ends, running from colour a to b
        R = r + w; y0, y1, x0, x1 = (max(0, int((v) * S)) for v in (cy - R, cy + R, cx - R, cx + R)); s = np.s_[y0:min(N, y1), x0:min(N, x1)]; dx, dy = X[s] - cx, Y[s] - cy
        sw = max(.01, sweep * min(1, max(0, value))); ang = (np.degrees(np.arctan2(dx, -dy)) - start) % 360; m = np.clip(.5 - (np.abs(np.hypot(dx, dy) - r) - w / 2) * S, 0, 1) * (ang <= sw)
        end = lambda e, q: np.clip(.5 - (np.hypot(dx - r * math.sin(math.radians(start + e)), dy + r * math.cos(math.radians(start + e))) - q) * S, 0, 1)
        m = np.maximum(m, np.maximum(end(0, w / 2), end(sw, w / 2))); t = np.where(ang <= sw + (360 - sw) / 2, np.minimum(ang / sw, 1), 0)[..., None]
        if shadow: f.over(gaussian_filter(m, 2 * S) * shadow, '000000', (y0, x0))
        f.over(m * alpha, col(a) * (1 - t) + col(b or a) * t, (y0, x0))
        if tip: f.over(end(sw, w * .23), tip, (y0, x0))
wide = lambda t, h, w=.15, gap=.17: T.layout(t, h, w, gap)[1]
def mark(kind, v=1, sz=40):
    im = Image.new('L', (sz * Q, sz * Q)); d = ImageDraw.Draw(im); P = lambda *p: [(sz / 2 + k) * Q for k in p]
    if kind == 'heart':
        pts = []
        for i in range(300):
            t = math.tau * i / 300; pts += P(16 * math.sin(t) ** 3 * .6, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * .6 - .8)
        d.polygon(pts, fill=255)
    if kind == 'bolt': d.polygon(P(2.6, -11, -7, 2, -.8, 2, -2.6, 11, 7, -2.4, 1, -2.4), fill=255)
    if kind == 'bed':
        d.rounded_rectangle(P(-12, -8, -9.4, 8.4), 1.3 * Q, fill=255); d.rounded_rectangle(P(-12, 1.4, 12, 5.4), 1.2 * Q, fill=255); d.rounded_rectangle(P(9.4, .4, 12, 8.4), 1.3 * Q, fill=255)
        d.ellipse(P(-8, -5, -2.4, .4), fill=255); d.rounded_rectangle(P(-1.2, -4.4, 12, 3), 3.2 * Q, fill=255)
    if kind == 'steps':
        for sx, sy, tilt in ((-5, 2.6, -9), (5, -2.6, 9)):
            foot = Image.new('L', im.size); f = ImageDraw.Draw(foot); f.ellipse(P(sx - 3.9, sy - 9, sx + 3.9, sy + 2.6), fill=255); f.rounded_rectangle(P(sx - 2.9, sy + 4, sx + 2.9, sy + 9), 2.7 * Q, fill=255)
            im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(foot.rotate(-tilt, Image.BICUBIC, center=P(sx, sy)))))
    if kind == 'cell':
        d.rounded_rectangle(P(-14, -7.6, 11, 7.6), 4.6 * Q, fill=110); d.rounded_rectangle(P(-12, -5.6, 9, 5.6), 2.8 * Q, fill=0)
        d.rounded_rectangle(P(-10.6, -4.2, -10.6 + max(3, 18.2 * v), 4.2), 1.7 * Q, fill=255); d.rounded_rectangle(P(12.4, -2.7, 14.4, 2.7), .95 * Q, fill=110)
    if kind == 'drop': d.ellipse(P(-6, -2.4, 6, 9.6), fill=255); d.polygon(P(0, -10.5, 5.35, .9, -5.35, .9), fill=255)
    return np.asarray(im, np.float32) / 255
icons.SUN, icons.MOON, icons.CLOUD, icons.BACK, icons.RAIN, icons.BOLT = (255, 214, 0), (235, 230, 210), (255, 255, 255), (178, 184, 196), (110, 215, 254), (255, 214, 0)
icons.wet.__defaults__ = (icons.CLOUD, None); icons.cloud.__defaults__ = (0, 0, 1.0, icons.CLOUD, 1.8)
