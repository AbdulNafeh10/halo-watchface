# The weather set, heart, battery and droplet. Drawn on a 48 x 40 grid at 16x, one weight throughout.
import math, os
from PIL import Image, ImageChops, ImageDraw

OUT = 'assets/xt/'
K = 16
W, H = 48, 40
SUN, MOON, CLOUD, BACK = (255, 184, 46), (222, 214, 190), (214, 217, 224), (138, 142, 152)
RAIN, SNOW, BOLT, SAND, MIST = (110, 174, 230), (236, 242, 250), (255, 196, 64), (205, 170, 120), (168, 172, 182)
ROSE, GREY, DIM, LOW = (196, 112, 106), (174, 174, 178), (72, 72, 76), (178, 102, 92)

class Icon:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (w * K, h * K))
    def mask(self, draw):
        m = Image.new('L', self.im.size); draw(ImageDraw.Draw(m)); return m
    def paint(self, m, color):
        layer = Image.new('RGBA', self.im.size, color + (0,)); layer.putalpha(m)
        self.im = Image.alpha_composite(self.im, layer)
    def cut(self, m):
        self.im.putalpha(ImageChops.subtract(self.im.getchannel('A'), m))
    def save(self, name):
        self.im.convert('RGBa').resize((self.w, self.h), Image.LANCZOS).convert('RGBA').save(OUT + name, optimize=True)

def circle(d, x, y, r, fill=255): d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=fill)
def stroke(d, x0, y0, x1, y1, w):
    d.line([x0 * K, y0 * K, x1 * K, y1 * K], fill=255, width=round(w * K)); circle(d, x0, y0, w / 2); circle(d, x1, y1, w / 2)

def cloud(ic, x=0, y=0, s=1.0, color=CLOUD, gap=1.8):
    def shape(g):
        def f(d):
            for cx, cy, r in ((14.5, 24, 7.5), (23, 17.5, 10), (34, 23.2, 8.3)): circle(d, x + cx * s, y + cy * s, r * s + g)
            d.rectangle([(x + 14.5 * s) * K, (y + 22 * s) * K, (x + 34 * s) * K, (y + 31.5 * s + g) * K], fill=255)
        return f
    ic.cut(ic.mask(shape(gap))); ic.paint(ic.mask(shape(0)), color)
def sun(ic, x, y, r, rays=8):
    def f(d):
        circle(d, x, y, r)
        for i in range(rays):
            a = math.tau * i / rays; c, s = math.cos(a), math.sin(a)
            stroke(d, x + c * r * 1.5, y + s * r * 1.5, x + c * r * 1.9, y + s * r * 1.9, r * .3)
    ic.paint(ic.mask(f), SUN)
def moon(ic, x, y, r, side=1):
    m = ic.mask(lambda d: circle(d, x, y, r))
    ic.paint(ImageChops.subtract(m, ic.mask(lambda d: circle(d, x + side * r * .55, y - r * .38, r * .86))), MOON)
def rain(ic, xs, length, w=2.2):
    ic.paint(ic.mask(lambda d: [stroke(d, x + length * .18, 29.5, x - length * .18, 29.5 + length, w) for x in xs]), RAIN)
def flake(ic, x, y, r=3.1):
    def f(d):
        for i in range(3):
            a = math.pi * i / 3 + math.pi / 6; c, s = math.cos(a) * r, math.sin(a) * r; stroke(d, x - c, y - s, x + c, y + s, 1.2)
    ic.paint(ic.mask(f), SNOW)
def balls(ic, spots, r=1.9): ic.paint(ic.mask(lambda d: [circle(d, x, y, r) for x, y in spots]), SNOW)
def bolt(ic, x=24, y=25):
    pts = [(2.5, 0), (-4.5, 8), (-.6, 8), (-2.6, 14.5), (5, 5.8), (1, 5.8), (4, 0)]
    grow = ic.mask(lambda d: (d.polygon([((x + a) * K, (y + b) * K) for a, b in pts], fill=255), d.line([((x + a) * K, (y + b) * K) for a, b in pts + pts[:1]], fill=255, width=3 * K, joint='curve')))
    ic.cut(grow); ic.paint(ic.mask(lambda d: d.polygon([((x + a) * K, (y + b) * K) for a, b in pts], fill=255)), BOLT)
def bars(ic, rows, color, w=2.6): ic.paint(ic.mask(lambda d: [stroke(d, a, y, b, y, w) for a, b, y in rows]), color)
def wind(ic, rows, color, w=2.4):
    def f(d):
        for x0, x1, y, r, up in rows:
            stroke(d, x0, y, x1, y, w); cy = y - r if up else y + r
            a0, a1 = (-160, 90) if up else (-90, 160)
            R = r + w / 2; d.arc([(x1 - R) * K, (cy - R) * K, (x1 + R) * K, (cy + R) * K], a0, a1, fill=255, width=round(w * K))
            e = math.radians(a0 if up else a1); circle(d, x1 + r * math.cos(e), cy + r * math.sin(e), w / 2)
    ic.paint(ic.mask(f), color)

UP = dict(x=2.4, y=-4.5, s=.9)
ASIDE = dict(x=-1, y=-.6, s=.82)   # leaves room for the sun or moon
def wet(*parts, color=CLOUD, before=None):
    def f(ic):
        if before: before(ic)
        cloud(ic, color=color, **(ASIDE if before else UP))
        for p in parts: p(ic)
    return f
drops = lambda n, length: (lambda ic: rain(ic, {1: [24], 2: [19, 29], 3: [15, 24, 33], 4: [12.5, 20.2, 27.9, 35.6]}[n], length))
snow = lambda n: (lambda ic: [flake(ic, x, y) for x, y in {1: [(24, 34)], 2: [(18, 34), (30, 34)], 3: [(14, 33.5), (24, 35), (34, 33.5)]}[n]])
peek_sun, peek_moon = lambda ic: sun(ic, 32.5, 11.2, 5.6), lambda ic: moon(ic, 32.5, 10.5, 8.2, -1)
left_drops = lambda ic: rain(ic, [15, 24], 5.5)
left_snow = lambda ic: [flake(ic, x, 34) for x in (14, 25)]

SET = [
    lambda ic: (sun(ic, 32.5, 13.5, 6.4), cloud(ic, -1.5, 5, .92)),                                # cloudy
    wet(left_drops, before=peek_sun),                                                           # showers
    wet(left_snow, before=peek_sun),                                                                 # snow showers
    lambda ic: sun(ic, 24, 20, 8.6),                                                               # sunny
    lambda ic: (cloud(ic, 13, -1, .74, BACK), cloud(ic, -1.5, 5.5, .92)),                          # overcast
    wet(drops(2, 4.5)), wet(snow(1)), wet(drops(3, 6)), wet(snow(2)), wet(snow(3)),                # light rain, light snow, rain, snow, heavy snow
    wet(drops(4, 7)),                                                                              # heavy rain
    lambda ic: wind(ic, [(8, 31, 14, 4, True), (12, 38, 21, 4, False), (6, 24, 28, 3.4, False)], SAND),   # sandstorm
    wet(lambda ic: rain(ic, [17], 6), lambda ic: flake(ic, 30, 34)),                               # rain and snow
    lambda ic: (cloud(ic, **UP), bars(ic, [(10, 38, 30.5), (15, 33, 35.8)], MIST, 2.4)),           # fog
    lambda ic: (sun(ic, 24, 13.5, 6.2), ic.cut(ic.mask(lambda d: d.rectangle([0, 19 * K, W * K, H * K], fill=255))), bars(ic, [(9, 39, 22), (13, 35, 28), (18, 30, 34)], MIST)),   # hazy
    wet(bolt, color=BACK),                                                                         # thunder
    lambda ic: (cloud(ic, **UP), [flake(ic, x, y) for x, y in ((12, 32.5), (20, 36), (28, 32.5), (36, 36))]),   # snowstorm
    lambda ic: ic.paint(ic.mask(lambda d: [circle(d, x, y, r) for x, y, r in ((13, 14, 2.4), (24, 12, 2.4), (35, 14, 2.4), (18.5, 21, 2.4), (29.5, 21, 2.4), (13, 28, 2.4), (24, 30, 2.4), (35, 28, 2.4))]), SAND),   # floating dust
    wet(drops(4, 8.5), color=BACK),                                                                # very heavy rainstorm
    wet(lambda ic: rain(ic, [16, 32], 6), lambda ic: balls(ic, [(24, 33.5)], 2.2)),                # rain and hail
    wet(bolt, lambda ic: balls(ic, [(13.5, 33), (34.5, 33)], 2.1), color=BACK),                    # thunder and hail
    wet(drops(4, 7.8), color=BACK),                                                                # heavy rainstorm
    lambda ic: wind(ic, [(9, 32, 17, 4, True), (13, 36, 25, 3.8, False)], SAND),                   # dust
    lambda ic: (wind(ic, [(8, 31, 12, 4, True), (12, 38, 18.5, 4, False), (6, 24, 25, 3.4, False)], SAND), bars(ic, [(29, 36, 32)], SAND, 2.4)),   # heavy sandstorm
    wet(drops(4, 6.4), color=BACK),                                                                # rainstorm
    lambda ic: None,                                                                               # unknown
    lambda ic: (moon(ic, 33, 12, 9, -1), cloud(ic, -1.5, 5, .92)),                                 # cloudy night
    wet(left_drops, before=peek_moon),                                                          # showers night
    lambda ic: moon(ic, 23, 21, 12),                                                               # clear night
]
