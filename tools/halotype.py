# Halo's own typeface: one stroke, superellipse curves, flat ends. Units: cap height 1, y runs down.
import math
import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.path import Path
from matplotlib.transforms import Affine2D
def E(cx, cy, rx, ry, a, b, n=2.55):
    t = np.radians(np.linspace(a, b, max(8, int(abs(b - a) / 3)))); c, s = np.cos(t), np.sin(t)
    return list(zip(cx + rx * np.sign(c) * abs(c) ** (2 / n), cy + ry * np.sign(s) * abs(s) ** (2 / n)))
def Z(*p):
    t = np.linspace(0, 1, 30)[:, None]; p = np.array(p, float); return [tuple(q) for q in (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]]
flip = lambda ps, w: [[(w - x, 1 - y) for x, y in p] for p in ps]
SIX = [E(.3, .665, .3, .335, 0, 360), Z((.49, 0), (.2, .2), (0, .4), (0, .665))]
two = E(.3, .28, .29, .28, 188, 395)
G = {
 '0': (.62, [E(.31, .5, .31, .5, 0, 360)]), '1': (.25, [[(0, .19), (.25, 0), (.25, 1)]]),
 '2': (.58, [two + Z(two[-1], (.45, .62), (.12, .78), (0, 1))[1:] + [(.58, 1)]]),
 '3': (.58, [E(.28, .25, .265, .25, 198, 450) + [(.2, .5)], [(.2, .5)] + E(.28, .75, .3, .25, 270, 523)]),
 '4': (.66, [[(.4, 0), (0, .7), (.66, .7)], [(.49, .4), (.49, 1)]]),
 '5': (.6, [[(.54, 0), (.07, 0), (.045, .47)], [(.045, .47)] + E(.28, .67, .32, .33, 232, 517)]),
 '6': (.6, SIX), '7': (.55, [[(0, 0), (.55, 0), (.18, 1)]]), '8': (.6, [E(.3, .245, .255, .245, 0, 360), E(.3, .745, .3, .255, 0, 360)]), '9': (.6, flip(SIX, .6)),
 'A': (.68, [[(0, 1), (.34, 0), (.68, 1)], [(.12, .67), (.56, .67)]]),
 'B': (.56, [[(0, .48), (0, 0), (.24, 0)] + E(.26, .24, .25, .24, 270, 450) + [(0, .48)], [(0, .48), (.24, .48)] + E(.28, .74, .28, .26, 270, 450) + [(0, 1), (0, .4)]]),
 'C': (.64, [E(.35, .5, .35, .5, 40, 320)]), 'D': (.62, [[(0, .5), (0, 0), (.2, 0)] + E(.26, .5, .36, .5, 270, 450) + [(0, 1), (0, .4)]]),
 'E': (.47, [[(.47, 0), (0, 0), (0, 1), (.47, 1)], [(0, .5), (.42, .5)]]), 'F': (.46, [[(.46, 0), (0, 0), (0, 1)], [(0, .5), (.41, .5)]]),
 'G': (.7, [E(.35, .5, .35, .5, 320, 12) + [(.7, .53), (.4, .53)]]), 'H': (.58, [[(0, 0), (0, 1)], [(.58, 0), (.58, 1)], [(0, .5), (.58, .5)]]), 'I': (0, [[(0, 0), (0, 1)]]),
 'J': (.42, [[(.42, 0)] + E(.21, .68, .21, .32, 0, 168)]), 'L': (.44, [[(0, 0), (0, 1), (.44, 1)]]), 'M': (.74, [[(0, 1), (0, 0), (.37, .74), (.74, 0), (.74, 1)]]),
 'N': (.6, [[(0, 1), (0, 0), (.6, 1), (.6, 0)]]), 'O': (.74, [E(.37, .5, .37, .5, 0, 360)]), 'P': (.55, [[(0, 1), (0, 0), (.24, 0)] + E(.26, .285, .29, .285, 270, 450) + [(0, .57)]]),
 'R': (.57, [[(0, 1), (0, 0), (.24, 0)] + E(.26, .27, .28, .27, 270, 450) + [(0, .54)], [(.28, .54), (.56, 1)]]), 'S': (.56, [E(.28, .26, .265, .26, 328, 90) + E(.28, .76, .28, .24, 270, 512)]),
 'T': (.58, [[(0, 0), (.58, 0)], [(.29, 0), (.29, 1)]]), 'U': (.6, [[(0, 0)] + E(.3, .62, .3, .38, 180, 0) + [(.6, 0)]]), 'V': (.66, [[(0, 0), (.33, 1), (.66, 0)]]),
 'W': (.98, [[(0, 0), (.25, 1), (.49, .12), (.73, 1), (.98, 0)]]), 'Y': (.64, [[(0, 0), (.32, .52), (.64, 0)], [(.32, .5), (.32, 1)]]),
 '%': (.86, [E(.17, .22, .17, .22, 0, 360), E(.69, .78, .17, .22, 0, 360), [(.68, 0), (.18, 1)]]), ',': (.07, [[(.08, .9), (0, 1.27)]]), '-': (.36, [[(0, .52), (.36, .52)]]), '~': (.2, [E(.1, .09, .115, .115, 0, 360, 2)]), ' ': (.12, [])}
TIGHT = {'17': -.05, '71': -.04, '74': -.1, '47': -.05, 'AT': -.09, 'AY': -.08, 'LY': -.1, 'AV': -.1, 'FA': -.05, 'PA': -.05, '7,': -.12}
def layout(text, h, weight, gap):
    k = h * (1 - weight); x = 0; out = []
    for i, ch in enumerate(text):
        out.append((ch, x)); x += G[ch][0] * k + h * weight + h * gap
        if text[i:i + 2] in TIGHT: x += TIGHT[text[i:i + 2]] * h
    return out, x - h * gap
def draw(text, x, base, h, weight, gap, N, S, part=None):
    if ',' in text and part is None: return np.maximum(draw(text, x, base, h, weight, gap, N, S, 0), draw(text, x, base, h, weight, gap, N, S, 1))
    # coverage mask of the whole canvas; x is the left edge of the ink
    r = RendererAgg(N, N, 72); gc = r.new_gc(); gc.set_foreground((1, 1, 1, 1)); t = h * weight; k = h - t; gc.set_linewidth(t * S); gc.set_antialiased(True)
    for ch, dx in layout(text, h, weight, gap)[0]:
        if part is not None and (ch == ',') != part: continue
        for p in G[ch][1]:
            a = np.array(p); closed = np.allclose(a[0], a[-1]); a = a[:-1] if closed else a; ox, oy = x + dx + t / 2, base - h + t / 2
            gc.set_linewidth(t * S * (.62 if ch == '~' else .8 if ch == '%' else 1)); gc.set_capstyle('butt'); gc.set_joinstyle('miter'); v = np.c_[(ox + a[:, 0] * k) * S, N - (oy + a[:, 1] * k) * S]
            if not closed:   # flat ends reach the full height of straight strokes
                for e, q in ((0, 1), (-1, -2)):
                    d = v[e] - v[q]; d /= np.hypot(*d)
                    if a[e][1] in (0, 1): v[e] = v[e] + d * t * S * (.5 if abs(d[0]) > .99 else 1.3)
            codes = [Path.MOVETO] + [Path.LINETO] * (len(v) - 1); v = np.vstack([v, v[:1]]) if closed else v; codes += [Path.CLOSEPOLY] if closed else []
            r.draw_path(gc, Path(v, codes), Affine2D(), None)
    m = np.asarray(r.buffer_rgba())[..., 3].astype(np.float32) / 255; m = m.copy(); m[:max(0, round((base - h) * S))] = 0
    if not part: m[round(base * S):] = 0
    return m
