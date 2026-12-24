"""模擬手繪草圖：37 種樣板、隨機筆觸與配置，讓「手畫找圖」認得真人的畫法。每種樣板對應看圖標註的版型碼（data/layout-labels.json），
訓練目標是該版型真實圖片的平均影像向量。輸出 cache/x/sketch.npz（特徵 F、樣板序號 T）。畫布大小與 assets/lab/check.js 的手繪板相同。"""
import json, sys, time, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from lens import feat, letter
R = Path(__file__).resolve().parent.parent; W, H = 640, 440; cv2.setNumThreads(1)
class Pen:
    def __init__(s, r): s.r = r; s.im = np.full((H, W), 255, np.uint8); s.t = int(r.integers(3, 8)); s.w = r.uniform(0, 3.2)
    def path(s, p, close=False):
        q = []; p = [tuple(map(float, x)) for x in p] + ([tuple(map(float, p[0]))] if close else [])
        for (a, b), (c, d) in zip(p, p[1:]): n = max(2, int(np.hypot(c - a, d - b) / 38)); q += [(a + (c - a) * i / n + s.r.normal(0, s.w), b + (d - b) * i / n + s.r.normal(0, s.w)) for i in range(n)]
        q.append(p[-1]); cv2.polylines(s.im, [np.array(q, np.int32)], False, 20, s.t, cv2.LINE_AA)
    def curve(s, f, x0, x1, n=28): s.path([(x, f((x - x0) / (x1 - x0))) for x in np.linspace(x0, x1, n)])
    def box(s, x, y, w, h, fill=None):
        k = s.r.integers(3) if fill is None else fill
        if k == 1: cv2.rectangle(s.im, (int(x), int(y)), (int(x + w), int(y + h)), 20, -1)
        else:
            s.path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True)
            if k == 2:
                for u in np.arange(12, w + h, s.r.uniform(13, 26)): s.path([(x + min(u, w), y + max(0, u - w)), (x + max(0, u - h), y + min(u, h))])
    def dot(s, x, y, r=None): r = r or s.r.uniform(4, 11); cv2.circle(s.im, (int(x), int(y)), int(r), 20, -1 if s.r.random() < .75 else s.t, cv2.LINE_AA)
    def oval(s, x, y, a, b): t = np.linspace(0, 6.4, 26); s.path(np.c_[x + a * np.cos(t), y + b * np.sin(t)])
    def arrow(s, a, b): s.path([a, b]); t = np.arctan2(b[1] - a[1], b[0] - a[0]); k = s.r.uniform(11, 22); s.path([(b[0] - k * np.cos(t - .5), b[1] - k * np.sin(t - .5)), b, (b[0] - k * np.cos(t + .5), b[1] - k * np.sin(t + .5))])
    def word(s, x, y, w=None): w = w or s.r.uniform(24, 70); s.curve(lambda t: y + 5 * np.sin(t * w / 3.2), x, x + w, max(4, int(w / 3)))
def frame(p):
    r = p.r; x0, x1, y0, y1 = r.uniform(30, 110), r.uniform(520, 620), r.uniform(20, 70), r.uniform(340, 410); k = r.random()
    if k < .62: p.path([(x0, y0), (x0, y1), (x1, y1)])
    elif k < .74: p.path([(x0, y0), (x0, y1)]); p.path([(x0, y1), (x1, y1)])
    elif k < .86: p.path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True)
    elif k < .93: p.path([(x0, y1), (x1, y1)])
    if r.random() < .3: [p.word(x0 + (x1 - x0) * q, y1 + 16, 30) for q in np.linspace(.1, .85, r.integers(2, 6))]
    if r.random() < .25: [p.word(max(2, x0 - 32), y, 24) for y in np.linspace(y0 + 15, y1 - 20, r.integers(2, 5))]
    if r.random() < .15: [p.path([(x0, y), (x1, y)]) for y in np.linspace(y0, y1, 5)[1:-1]]
    return x0, x1, y0, y1
def line(p, x0, x1, y0, y1, a=None, b=None, c=None): r = p.r; a = r.uniform(.1, .9) if a is None else a; b = r.uniform(.1, .9) if b is None else b; c = r.uniform(0, .13) if c is None else c; f, h = r.uniform(2, 9), r.uniform(0, 6); return lambda t: y0 + (y1 - y0) * np.clip(a + (b - a) * t + c * np.sin(f * t + h), .02, .98)
def bars(p, k=1, f=None):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(r.integers(2, 9 if k == 1 else 5)); g = (x1 - x0) / n; w = g * r.uniform(.4, .82) / k; e = r.random() < .3; s = [r.integers(3) for _ in range(k)]
    for i in range(n):
        for j in range(k):
            h = (y1 - y0) * r.uniform(.12, .92); x = x0 + g * (i + .5) + (j - k / 2) * w; p.box(x, y1 - h, w * .94, h, s[j])
            if e: p.path([(x + w / 2, y1 - h - 22), (x + w / 2, y1 - h + 18)])
def hbars(p):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(r.integers(3, 9)); g = (y1 - y0) / n; s = r.integers(3); L = np.sort(r.uniform(.12, .95, n))[::-1] if r.random() < .5 else r.uniform(.12, .95, n)
    for i in range(n): p.box(x0, y0 + g * i + g * .18, (x1 - x0) * L[i], g * .62, s)
def coefh(p, k=1):
    r = p.r; x0, x1, y0, y1 = r.uniform(60, 190), r.uniform(530, 620), r.uniform(20, 60), r.uniform(350, 410); n = int(r.integers(3, 11 if k == 1 else 7)); m = r.uniform(.25, .7); g = (y1 - y0) / n
    if r.random() < .8: p.path([(x0 + (x1 - x0) * m, y0), (x0 + (x1 - x0) * m, y1)])
    if r.random() < .7: p.path([(x0, y1), (x1, y1)])
    if r.random() < .4: p.path([(x0, y0), (x0, y1)])
    for i in range(n):
        if r.random() < .6: p.word(max(4, x0 - 60), y0 + g * (i + .5), 45)
        for j in range(k): c, e, y = x0 + (x1 - x0) * np.clip(r.normal(m + .05, .2), .15, .85), r.uniform(20, 85), y0 + g * (i + .5 + (j - (k - 1) / 2) * .34); p.path([(c - e, y), (c + e, y)]); p.dot(c, y, r.uniform(5, 11)); (r.random() < .2) and [p.path([(q, y - 7), (q, y + 7)]) for q in (c - e, c + e)]
def coefv(p, n=None, ev=False):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(n or r.integers(3, 8)); m = r.uniform(.4, .75); z = y0 + (y1 - y0) * m
    if ev or r.random() < .6: p.path([(x0, z), (x1, z)])
    k = int(n * r.uniform(.3, .6)); Y = []; up = r.choice([-1, 1], p=[.7, .3])
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .6) / n; y = z + r.normal(0, 8) + (up * (i - k + 1) * r.uniform(.3, 1) * 130 / (n - k) if ev and i >= k else 0) if ev else y0 + (y1 - y0) * r.uniform(.2, .8); y = np.clip(y, y0 + 20, y1 - 20); e = r.uniform(18, 55); p.path([(x, y - e), (x, y + e)]); p.dot(x, y, r.uniform(4, 10)); Y.append((x, y)); (i == 0) and None
    if ev and r.random() < .85: x = x0 + (x1 - x0) * (k + .1) / n; p.path([(x, y0), (x, y1)])
    if (ev and r.random() < .4) or (not ev and n is None): p.path(Y)
    return Y
def lines(p, k): x0, x1, y0, y1 = frame(p); [p.curve(line(p, x0, x1, y0, y1), x0, x1 - p.r.uniform(0, 50)) for _ in range(k)]
def zig(p, k):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(r.integers(4, 12))
    for _ in range(k): f = line(p, x0, x1, y0, y1); q = [(x0 + (x1 - x0) * t, f(t) + r.normal(0, 14)) for t in np.linspace(.02, .96, n)]; p.path(q); (r.random() < .4) and [p.dot(*z, 5) for z in q]
def band(p, k=1):
    x0, x1, y0, y1 = frame(p); r = p.r; (r.random() < .35) and p.path([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)])
    for _ in range(k):
        f = line(p, x0, x1, y0, y1, r.uniform(.25, .75), r.uniform(.25, .75), r.uniform(0, .06)); a, b = r.uniform(18, 50), r.uniform(20, 75); up, lo = (lambda t: f(t) - a - (b - a) * abs(t - .4)), (lambda t: f(t) + a + (b - a) * abs(t - .4)); p.curve(f, x0, x1); p.curve(up, x0, x1); p.curve(lo, x0, x1)
        if r.random() < .4: [p.path([(x0 + (x1 - x0) * t, up(t)), (x0 + (x1 - x0) * t, lo(t))]) for t in np.arange(.04, 1, r.uniform(.035, .08))]
def cross(p):
    x0, x1, y0, y1 = frame(p); r = p.r; a, b = r.uniform(.15, .45), r.uniform(.55, .85); E = [(a, b), (b if r.random() < .6 else a + .1, a if r.random() < .6 else b - .25)]
    for u, v in E: q = [(x0 + (x1 - x0) * .08, y0 + (y1 - y0) * u), (x1 - 30, y0 + (y1 - y0) * v)]; p.path(q); (r.random() < .5) and [p.dot(*z) for z in q]
def scat(p, fit):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(r.integers(14, 70)); b = r.choice([-1, 1]) * r.uniform(.3, .8); s = r.uniform(3, 8)
    for _ in range(n): t = r.uniform(.04, .96); p.dot(x0 + (x1 - x0) * t, y0 + (y1 - y0) * np.clip(.5 - b * (t - .5) + r.normal(0, .13), .03, .97), s)
    if fit: p.curve(lambda t: y0 + (y1 - y0) * np.clip(.5 - b * (t - .5), .03, .97), x0 + 10, x1 - 10, 6)
def hist(p):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(r.integers(6, 18)); m, s = r.uniform(.2, .8), r.uniform(.12, .3); g = (x1 - x0) / n; k = r.integers(3)
    for i in range(n): h = (y1 - y0) * (.9 * np.exp(-((i + .5) / n - m) ** 2 / 2 / s / s) * r.uniform(.8, 1.05) + .02); p.box(x0 + g * i, y1 - h, g * (.97 if r.random() < .9 else .85), h, k)
def dens(p):
    x0, x1, y0, y1 = frame(p); r = p.r
    for _ in range(int(r.integers(1, 4))): m, s, a = r.uniform(.25, .75), r.uniform(.08, .2), r.uniform(.5, .92); p.curve(lambda t: y1 - (y1 - y0) * a * np.exp(-(t - m) ** 2 / 2 / s / s), x0, x1, 40)
def boxes(p):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(r.integers(2, 7)); g = (x1 - x0) / n
    for i in range(n): c, h, w, a, b = y0 + (y1 - y0) * r.uniform(.3, .7), r.uniform(30, 90), g * r.uniform(.35, .65), r.uniform(20, 60), r.uniform(20, 60); x = x0 + g * (i + .5); p.box(x - w / 2, c - h / 2, w, h, r.choice([0, 0, 2])); y = c + r.uniform(-.25, .25) * h; p.path([(x - w / 2, y), (x + w / 2, y)]); p.path([(x, c - h / 2), (x, c - h / 2 - a)]); p.path([(x, c + h / 2), (x, c + h / 2 + b)])
def ridge(p):
    r = p.r; n = int(r.integers(3, 8)); g = 370 / n
    for i in range(n): y = 45 + g * (i + .9); m, s = r.uniform(.3, .7), r.uniform(.06, .16); p.curve(lambda t: y - g * 1.05 * np.exp(-(t - m) ** 2 / 2 / s / s), 90, 610, 40); (r.random() < .5) and p.word(20, y - 6, 45)
def stackh(p):
    r = p.r; n = int(r.integers(2, 7)); k = int(r.integers(3, 6)); g = 370 / n; x0 = r.uniform(40, 150); S = [r.integers(3) for _ in range(k)]
    for i in range(n):
        q = np.r_[0, np.cumsum(r.dirichlet(np.ones(k) * 4))]; [p.box(x0 + (610 - x0) * a, 35 + g * i, (610 - x0) * (b - a), g * .68, S[j]) for j, (a, b) in enumerate(zip(q, q[1:]))]; (r.random() < .5) and p.word(8, 35 + g * (i + .35), min(60, x0 - 16))
def stackv(p):
    x0, x1, y0, y1 = frame(p); r = p.r; n = int(r.integers(2, 8)); k = int(r.integers(2, 6)); g = (x1 - x0) / n; S = [r.integers(3) for _ in range(k)]; full = r.random() < .6
    for i in range(n): h = (y1 - y0) * (.95 if full else r.uniform(.4, .95)); q = np.r_[0, np.cumsum(r.dirichlet(np.ones(k) * 4))]; [p.box(x0 + g * i + g * .15, y1 - h * b, g * .68, h * (b - a), S[j]) for j, (a, b) in enumerate(zip(q, q[1:]))]
def pie(p):
    r = p.r; x, y, a = r.uniform(230, 400), r.uniform(200, 240), r.uniform(110, 185); p.oval(x, y, a, a); [p.path([(x, y), (x + a * np.cos(t), y + a * np.sin(t))]) for t in np.cumsum(r.dirichlet(np.ones(int(r.integers(2, 7))) * 3)) * 6.283]; (r.random() < .4) and p.oval(x, y, a * .5, a * .5)
def area(p):
    x0, x1, y0, y1 = frame(p); r = p.r; k = int(r.integers(2, 5)); b = np.sort(r.uniform(.1, .9, k))
    for q in b: p.curve(line(p, x0, x1, y0, y1, q, np.clip(q + r.normal(0, .1), .05, .95), .04), x0, x1)
def grid(p):
    r = p.r; n, m = int(r.integers(3, 9)), int(r.integers(3, 8)); x0, y0 = r.uniform(40, 130), r.uniform(25, 70); a, b = (610 - x0) / n, (410 - y0) / m; [p.path([(x0 + a * i, y0), (x0 + a * i, y0 + b * m)]) for i in range(n + 1)]; [p.path([(x0, y0 + b * j), (x0 + a * n, y0 + b * j)]) for j in range(m + 1)]; q = r.uniform(.15, .7)
    for i in range(n):
        for j in range(m): (r.random() < q) and p.box(x0 + a * i + 3, y0 + b * j + 3, a - 6, b - 6, r.integers(1, 3))
def net(p, n, dens_):
    r = p.r; P = np.c_[r.uniform(40, 600, n), r.uniform(35, 405, n)]; hub = r.choice(n, 2)
    for i in range(n):
        for j in range(i): (r.random() < dens_ or (i in hub and r.random() < dens_ * 3)) and np.hypot(*(P[i] - P[j])) < 420 and p.path([P[i], P[j]])
    for q in P: p.dot(*q, r.uniform(6, 20))
def flow(p, k):
    r = p.r; w, h = r.uniform(95, 165), r.uniform(45, 80); O = {0: [(110, 100), (110, 330), (320, 215), (530, 215)], 1: [(110, 215), (320, 100), (320, 330), (530, 215)], 2: [(120, 215), (320, 215), (520, 215)], 3: [(110, 90), (110, 215), (110, 340), (500, 215)]}[int(r.integers(4))]; O = [(x + r.normal(0, 10), y + r.normal(0, 10)) for x, y in O]; rd = r.random() < .3
    for x, y in O: (p.oval(x, y, w / 2, h / 2) if rd else p.box(x - w / 2, y - h / 2, w, h, 0)); (r.random() < .7) and p.word(x - w / 3, y, w * .62)
    for i, a in enumerate(O):
        for b in O[i + 1:]: (b[0] > a[0] + 100) and r.random() < .85 and p.arrow((a[0] + w / 2 + 3, a[1]), (b[0] - w / 2 - 4, b[1]))
def tree(p):
    r = p.r; w, h = r.uniform(90, 150), r.uniform(38, 60); n = int(r.integers(2, 5)); L = [[(320, 45)], [(640 * (i + .5) / n, 200) for i in range(n)]] + ([[(640 * (i + .5) / n, 350) for i in range(n)]] if r.random() < .6 else []); w = min(w, 600 / n - 14)
    for i, l in enumerate(L):
        for x, y in l: p.box(x - w / 2, y - h / 2, w, h, 0); (r.random() < .6) and p.word(x - w / 3, y, w * .6)
        for a in l:
            for b in (L[i + 1] if i + 1 < len(L) else []): (i == 0 or a[0] == b[0]) and p.arrow((a[0], a[1] + h / 2), (b[0], b[1] - h / 2 - 3))
def chart(p):
    r = p.r; n = int(r.integers(3, 6)); g = 410 / n; w, h = r.uniform(170, 280), g * .55; x = r.uniform(200, 340)
    for i in range(n): y = 18 + g * i; p.box(x - w / 2, y, w, h, 0); (r.random() < .7) and p.word(x - w / 3, y + h / 2, w * .6); i < n - 1 and p.arrow((x, y + h), (x, y + g - 3)); r.random() < .4 and (p.box(x + w / 2 + 50, y, 120, h, 0), p.arrow((x + w / 2, y + h / 2), (x + w / 2 + 47, y + h / 2)))
def time_(p):
    r = p.r; y = r.uniform(170, 270); p.arrow((30, y), (612, y)); n = int(r.integers(3, 8))
    for i in range(n): x = 60 + 520 * (i + r.uniform(.2, .8)) / n; p.path([(x, y - 14), (x, y + 14)]); s = -1 if i % 2 or r.random() < .3 else 1; p.word(x - 28, y + s * r.uniform(35, 90), 55)
def typo(p):
    r = p.r; x0, y0, x1, y1 = 90, 40, 590, 400; k = r.random(); (p.path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True) if k < .7 else None); p.path([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)]); p.path([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)]); [p.word(x, y, r.uniform(60, 120)) for x in (150, 400) for y in (130, 310) if r.random() < .8]
def venn(p): r = p.r; n = int(r.integers(2, 4)); a = r.uniform(95, 140); [p.oval(320 + (a * .72 * np.cos(t) if n == 3 else (i * 2 - 1) * a * .62), 220 + (a * .6 * np.sin(t) if n == 3 else 0), a, a) for i, t in enumerate(np.arange(n) * 2.094 - 1.57)]
def cycle(p):
    r = p.r; n = int(r.integers(3, 7)); P = [(320 + 200 * np.cos(t), 220 + 145 * np.sin(t)) for t in np.arange(n) * 6.283 / n - 1.57]; [p.oval(x, y, 50, 32) for x, y in P]
    for a, b in zip(P, P[1:] + P[:1]): d = np.subtract(b, a); u = d / np.hypot(*d); p.arrow(np.add(a, u * 58), np.subtract(b, u * 60))
def econ(p):
    x0, x1, y0, y1 = frame(p); r = p.r; k = r.integers(3)
    if k == 0: [p.curve(line(p, x0, x1, y0, y1, a, b, .02), x0 + 25, x1 - 25) for a, b in ((.1, .9), (.9, .1))]
    elif k == 1: [p.curve(lambda t, c=c: y1 - (y1 - y0) * c / (1 + 5 * t), x0 + 15, x1 - 20) for c in r.uniform(.5, 1, 2)]
    else: p.curve(lambda t: y1 - (y1 - y0) * .85 * (1 - (2 * t - 1) ** 2), x0 + 10, x1 - 10); p.path([(x0, y1 - 20), (x1 - 40, y0 + 60)])
    r.random() < .5 and p.path([((x0 + x1) / 2, (y0 + y1) / 2), ((x0 + x1) / 2, y1)])
def mapa(p):
    r = p.r; t = np.linspace(0, 6.283, 42)[:-1]; q = 1 + sum(r.uniform(0, .16) * np.sin(k * t + r.uniform(0, 6)) for k in range(2, 9)); P = np.c_[320 + 235 * q * np.cos(t), 218 + 165 * q * np.sin(t)]; p.path(P, True); c = [(320 + r.normal(0, 70), 218 + r.normal(0, 50)) for _ in range(int(r.integers(1, 4)))]
    for u, v in zip(c, c[1:]): p.path([u, v])
    for i in r.choice(41, int(r.integers(4, 9)), replace=False): a = c[int(r.integers(len(c)))]; m = (np.add(a, P[i]) / 2) + r.normal(0, 16, 2); p.path([a, m, P[i]])
def multi(p):
    r = p.r; n, m = [(2, 1), (2, 2), (3, 1), (3, 2)][int(r.integers(4))]; k = r.integers(4)
    for i in range(n):
        for j in range(m):
            a, b = 610 / n, 410 / m; q = Pen(r); q.t = p.t; q.w = p.w; [lambda: lines(q, 2), lambda: bars(q), lambda: coefh(q), lambda: scat(q, 1)][k if r.random() < .75 else r.integers(4)](); s = cv2.resize(q.im, (int(a * .94), int(b * .92)), interpolation=cv2.INTER_AREA); y, x = int(14 + b * j), int(14 + a * i); p.im[y:y + s.shape[0], x:x + s.shape[1]] = np.minimum(p.im[y:y + s.shape[0], x:x + s.shape[1]], s)
def dumb(p): r = p.r; n = int(r.integers(3, 9)); g = 360 / n; r.random() < .6 and p.path([(90, 400), (610, 400)]); [(lambda a, b, y: (p.path([(a, y), (b, y)]), p.dot(a, y, 9), p.dot(b, y, 9)))(r.uniform(130, 320), r.uniform(360, 600), 35 + g * (i + .5)) for i in range(n)]
def mirror(p): r = p.r; n = int(r.integers(5, 12)); g = 380 / n; c = r.uniform(290, 350); s = r.integers(3); p.path([(c, 20), (c, 415)]); [(p.box(c - a, 25 + g * i, a, g * .8, s), p.box(c, 25 + g * i, b, g * .8, s if r.random() < .5 else 0)) for i, (a, b) in enumerate(zip(r.uniform(40, 250, n), r.uniform(40, 250, n)))]
# 樣板：(圖型, 對應版型碼, 畫法)
SK = [("compare", "B", lambda p: bars(p)), ("compare", "G", lambda p: bars(p, int(p.r.integers(2, 4)))), ("compare", "H", hbars), ("coef", "HG", lambda p: coefh(p)), ("coef", "G", lambda p: coefh(p, 2)), ("coef", "V", lambda p: coefv(p)), ("trend", "event", lambda p: coefv(p, p.r.integers(6, 15), True)), ("trend", "L", lambda p: zig(p, int(p.r.integers(2, 6)))), ("trend", "L", lambda p: lines(p, int(p.r.integers(2, 6)))), ("trend", "S", lambda p: zig(p, 1)), ("trend", "S", lambda p: lines(p, 1)), ("margins", "RH", lambda p: band(p)), ("margins", "M", lambda p: band(p, 2)), ("margins", "I", cross), ("margins", "E", lambda p: p.path(coefv(p, p.r.integers(3, 8)))), ("scatter", "F", lambda p: scat(p, 1)), ("scatter", "P", lambda p: scat(p, 0)), ("dist", "H", hist), ("dist", "D", dens), ("dist", "B", boxes), ("dist", "R", ridge), ("share", "H", stackh), ("share", "V", stackv), ("share", "P", pie), ("share", "A", area), ("matrix", "H", grid), ("network", "S", lambda p: net(p, int(p.r.integers(5, 13)), .22)), ("network", "D", lambda p: net(p, int(p.r.integers(28, 60)), .05)), ("framework", "P", lambda p: flow(p, 0)), ("framework", "H", tree), ("framework", "T", typo), ("framework", "V", venn), ("framework", "C", cycle), ("design", "F", chart), ("design", "T", time_), ("formal", "C", econ), ("map", "C", mapa), ("multi", ".", multi), ("compare", "D", dumb), ("compare", "N", mirror)]
def draw(i, seed): p = Pen(np.random.default_rng(seed)); SK[i][2](p); return p.im
def one(a):
    f, ar = letter(np.repeat(draw(*a)[..., None], 3, 2).astype(np.float32)); return feat(f, ar)
if __name__ == "__main__":
    t = time.time(); n = int(sys.argv[1]) if len(sys.argv) > 1 else 420; J = [(i, 1000 * i + s) for i in range(len(SK)) for s in range(n)]
    if n < 20: cv2.imwrite(str(R / "cache/x/sketches.png"), np.vstack([np.hstack([cv2.resize(draw(i * 5 + j // 2, j * 77 + i), (190, 130), interpolation=cv2.INTER_AREA) if i * 5 + j // 2 < len(SK) else np.full((130, 190), 255, np.uint8) for j in range(10)]) for i in range(-(-len(SK) // 5))])); sys.exit()
    with ProcessPoolExecutor(8) as ex: F = np.array(list(ex.map(one, J, chunksize=64)))
    np.savez(R / "cache/x/sketch.npz", F=np.nan_to_num(F), T=np.array([i for i, _ in J])); print(F.shape, round(time.time() - t), "s")
