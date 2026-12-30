"""树：用真实叶片照片拼叶簇贴图，程序生长枝干。输出 leafs.png、bark_*.jpg 和 game/data/trees.bin/json。
用法: python -X utf8 tools/map/trees.py"""
import json
import math
import os
import random
import sys
import zlib
import numpy as np
from PIL import Image, ImageFilter
from tex import src, OUT, ROOT, MAT, tile_noise, tone
import zipfile
import io


def leafs(n, cols, rows):
    """把一张叶片图切成单片，返回带透明的小图"""
    z = zipfile.ZipFile(MAT + n + '/' + n + '_1K-JPG.zip')
    g = lambda k: Image.open(io.BytesIO(z.read([x for x in z.namelist() if x.endswith('_' + k + '.jpg')][0])))
    c = np.dstack([np.asarray(g('Color').convert('RGB')), np.asarray(g('Opacity').convert('L'))])
    h, w = c.shape[:2]
    out = []
    for j in range(rows):
        for i in range(cols):
            q = c[j * h // rows:(j + 1) * h // rows, i * w // cols:(i + 1) * w // cols]
            m = q[..., 3] > 90
            if m.sum() < 400:
                continue
            ys, xs = np.where(m)
            out.append(Image.fromarray(q[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 'RGBA'))
    return out


def cluster(lv, seed, n, size, tint, droop=0.0, spread=1.0, N=768, var=.16):
    """一簇枝叶：先画枝，再从里到外叠叶子，里层暗"""
    rnd = random.Random(seed)
    cv = np.zeros((N, N, 4), np.float32)
    from PIL import ImageDraw
    im = Image.new('RGBA', (N, N), (70, 56, 40, 0))
    d = ImageDraw.Draw(im)
    tips = []
    for k in range(9):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(.22, .40) * N * spread
        x, y = N / 2, N / 2
        for s in range(5):
            nx, ny = x + math.cos(a) * r / 5, y + math.sin(a) * r / 5
            d.line((x, y, nx, ny), fill=(84, 68, 48, 255), width=max(2, 7 - s))
            x, y = nx, ny
            tips.append((x, y, a))
            a += rnd.uniform(-.3, .3)
    for k in range(n):
        f = k / n
        x, y, a = rnd.choice(tips)
        x += rnd.gauss(0, N * .055)
        y += rnd.gauss(0, N * .055)
        rr = math.hypot(x - N / 2, y - N / 2) / (N / 2)
        if rr > .90:
            continue
        q = rnd.choice(lv)
        s = size * rnd.uniform(.72, 1.15) * N / max(q.size)
        q = q.resize((max(4, int(q.size[0] * s * rnd.uniform(.6, 1))), max(4, int(q.size[1] * s))), Image.LANCZOS)
        ang = -math.degrees(a) - 90 + rnd.uniform(-70, 70)
        q = q.rotate(ang, expand=True, resample=Image.BICUBIC)
        v = np.asarray(q, np.float32).copy()
        g = (.42 + .62 * f) * rnd.uniform(1 - var, 1 + var)
        t = np.array(tint) * np.array([rnd.uniform(.92, 1.1), rnd.uniform(.96, 1.05), rnd.uniform(.85, 1.1)])
        v[..., :3] = np.clip(v[..., :3] * g * t, 0, 255)
        q = Image.fromarray(v.astype(np.uint8), 'RGBA')
        im.alpha_composite(q, (max(0, min(N - q.size[0], int(x - q.size[0] / 2))), max(0, min(N - q.size[1], int(y - q.size[1] / 2)))))
    return im


def sprites(kind, seed):
    """自己画的小图：樱花花球、水杉羽叶、雪松针叶"""
    from PIL import ImageDraw
    rnd = random.Random(seed)
    out = []
    for _ in range(6):
        n = 160
        im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if kind == 'bloom':
            for i in range(46):
                a, r = rnd.uniform(0, 6.283), 52 * math.sqrt(rnd.random()) * (1 - i / 80)
                x, y, w = n / 2 + math.cos(a) * r, n / 2 + math.sin(a) * r, rnd.uniform(11, 19)
                k = .86 + .20 * i / 46 + rnd.uniform(-.05, .05)
                c = (242, rnd.randint(158, 196), rnd.randint(188, 212))
                d.ellipse((x - w, y - w * .8, x + w, y + w * .8), fill=tuple(int(min(255, q * k)) for q in c) + (255,))
        else:
            c0 = (112, 140, 58) if kind == 'meta' else (58, 88, 70)
            d.line((n / 2, 4, n / 2, n - 4), fill=(92, 74, 48, 255), width=3)
            for i in range(22 if kind == "meta" else 36):
                f = (i // 2 + .5) / (11 if kind == "meta" else 18)
                sg = 1 if i % 2 else -1
                ln = (62 if kind == 'meta' else 34) * (math.sin(math.pi * (f * .85 + .12)) ** .6)
                y = 6 + f * (n - 14)
                k = rnd.uniform(.75, 1.2)
                d.line((n / 2, y, n / 2 + sg * ln, y - ln * (.35 if kind == 'meta' else .8)), fill=tuple(int(q * k) for q in c0) + (255,), width=5 if kind == "meta" else 4)
        out.append(im.filter(ImageFilter.GaussianBlur(.6)))
    return out


def atlas():
    plane = leafs('LeafSet010', 2, 2)
    oval = leafs('LeafSet022', 3, 2)
    sprig = leafs('LeafSet002', 3, 2)
    N = 768
    print('叶片', len(plane), len(oval), len(sprig))
    cells = [cluster(plane, 1, 150, .175, (.72, .80, .62)), cluster(plane, 2, 130, .19, (.86, .80, .50)), cluster(oval, 3, 330, .105, (.62, .74, .60)), cluster(oval, 4, 300, .11, (.74, .82, .58)),
             cluster(sprig, 5, 210, .20, (.66, .78, .62)), cluster(sprig, 6, 190, .21, (.80, .84, .60)), cluster(plane, 7, 210, .12, (.98, 1.06, .34)), cluster(oval, 8, 260, .10, (.90, .78, .46)),
             cluster(sprites('bloom', 1), 9, 230, .115, (1.04, 1.02, 1.03), var=.06), cluster(sprites('bloom', 2) + oval[:1], 10, 150, .115, (1.0, .95, .96), var=.12),
             cluster(sprites('meta', 3), 11, 95, .20, (1, 1, 1)), cluster(sprites('cedar', 4), 12, 130, .17, (1.1, 1.08, .92))]
    im = Image.new('RGBA', (N * 4, N * 3))
    for i, c in enumerate(cells):
        im.paste(c, ((i % 4) * N, (i // 4) * N))
    im = im.resize((2048, 1536), Image.LANCZOS)
    a = np.asarray(im).copy()
    m = a[..., 3] < 8
    col = a[..., :3].astype(np.float32)
    w = (a[..., 3] > 60).astype(np.float32)
    from scipy.ndimage import gaussian_filter
    ww = gaussian_filter(w, 14) + 1e-3
    bl = np.stack([gaussian_filter(col[..., k] * w, 14) / ww for k in range(3)], -1)
    a[m, :3] = np.clip(bl[m], 0, 255)
    # 透明度按目标覆盖率加固，远处不至于变稀
    a[..., 3] = np.clip((a[..., 3].astype(np.float32) - 40) * 1.35, 0, 255)
    Image.fromarray(a).save(OUT + 'leafs.png')
    # 树皮：香樟用照片，法桐自己拼斑块
    b = tone(src('Bark014', 'Color', 512), .55, 1, 104, 1.05, .5)
    Image.fromarray(b.astype(np.uint8)).save(OUT + 'bark_c.jpg', quality=90)
    src('Bark014', 'NormalGL', 512).save(OUT + 'bark_n.jpg', quality=90)
    rng = np.random.default_rng(3)
    n1, n2 = tile_noise(512, 5, rng, 5), tile_noise(512, 7, rng, 5)
    p = np.full((512, 512, 3), (150, 146, 122), np.float32)
    p[n1 > .54] = (116, 122, 92)
    p[n2 > .57] = (190, 184, 158)
    p[(n1 < .40)] = (104, 94, 74)
    p = np.stack([gaussian_filter(p[..., k], .8) for k in range(3)], -1) * (.86 + .3 * tile_noise(512, 24, rng, 3))[..., None]
    Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)).save(OUT + 'barkp_c.jpg', quality=90)


class M:
    def __init__(s):
        s.v = {}

    def b(s, m):
        return s.v.setdefault(m, dict(p=[], n=[], uv=[], uv2=[], c=[], i=[]))

    def tube(s, m, pts, rad, sides, paint=0.0, vs=1.0):
        q = s.b(m)
        b0 = len(q['p'])
        pts = [np.array(p, float) for p in pts]
        L = 0.0
        up = np.array([.13, .02, .99])
        for k, p in enumerate(pts):
            d = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
            d /= np.linalg.norm(d)
            x = np.cross(up, d)
            x /= np.linalg.norm(x)
            y = np.cross(d, x)
            if k:
                L += np.linalg.norm(p - pts[k - 1])
            for a in range(sides + 1):
                t = 2 * math.pi * a / sides
                n = x * math.cos(t) + y * math.sin(t)
                q['p'].append(p + n * rad[k])
                q['n'].append(n)
                q['uv'].append((a / sides * max(1, round(rad[0] * 6.3 / .8)), L / 1.1 * vs))
                q['uv2'].append((1, min(1, p[1] / 9)))
                sh = .62 if p[1] > 5 else .9
                q['c'].append((sh, sh, sh, 1.0 if paint and p[1] < paint else 0.0))
        for k in range(len(pts) - 1):
            for a in range(sides):
                i, j = b0 + k * (sides + 1) + a, b0 + (k + 1) * (sides + 1) + a
                q['i'] += [i, i + 1, j, i + 1, j + 1, j]

    def card(s, c, size, nrm, roll, cell, shade, ctr, stretch=1.0, m='leaf'):
        q = s.b(m)
        nrm = np.array(nrm, float)
        nrm /= np.linalg.norm(nrm)
        t = np.cross((0, 1, 0), nrm) if abs(nrm[1]) < .95 else np.array([1., 0, 0])
        t /= np.linalg.norm(t)
        b = np.cross(nrm, t)
        cr, sr = math.cos(roll), math.sin(roll)
        t, b = t * cr + b * sr, b * cr - t * sr
        u0, v0 = (cell % 4) / 4, (cell // 4) / 3
        b0 = len(q['p'])
        for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            p = np.array(c) + t * sx * size / 2 * stretch + b * sy * size / 2
            q['p'].append(p)
            n = p - np.array(ctr)
            n = n / max(np.linalg.norm(n), 1e-6) + np.array([0, .25, 0])
            q['n'].append(n / np.linalg.norm(n))
            q['uv'].append((u0 + (.5 + sx * .485) / 4, v0 + (.5 - sy * .485) / 3))
            q['uv2'].append((shade, 1))
            q['c'].append((1, 1, 1, 1))
        q['i'] += [b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3]


def conifer(kind, seed, lod):
    """水杉：细高的尖塔；雪松：下大上小、一层层平伸"""
    rnd = random.Random(seed * 31 + len(kind))
    m = M()
    P = dict(meta=dict(H=14.5, clear=2.0, R=2.15, tr=.19, cell=10, num=130, cs=1.75, pw=.75), cedar=dict(H=9.6, clear=.5, R=3.1, tr=.20, cell=11, num=135, cs=1.85, pw=.95))[kind]
    H, clear, R = P['H'], P['clear'], P['R']
    m.tube('bark', [(0, -.25, 0), (0, .15, 0), (0, 1.12, 0), (0, 1.13, 0), (0, H * .5, 0), (0, H - .3, 0)], [P['tr'] * 1.6, P['tr'] * 1.25, P['tr'], P['tr'], P['tr'] * .6, .02], (8, 5, 3)[lod], paint=1.125)
    if lod == 0:
        for i in range(26):
            f = (i + .5) / 26
            y, a, r = clear + (H - clear) * f * .92, i * 2.4, R * (1 - f) ** P['pw'] * .85
            up = .30 if kind == 'meta' else -.05
            m.tube('bark', [(0, y, 0), (math.cos(a) * r, y + r * up, math.sin(a) * r)], [P['tr'] * .22, .012], 3)
    n = (P['num'], int(P['num'] * .36), 15)[lod]
    for i in range(n):
        f = ((i + .5) / n) ** 1.25
        y = clear + (H - clear) * f
        a = i * 2.39996 + rnd.uniform(-.3, .3)
        r = R * max(.05, 1 - f) ** P['pw'] * rnd.choice((1, .95, .8, .5))
        nr = np.array([math.cos(a), .35 if kind == 'meta' else 1.15, math.sin(a)]) + np.array([rnd.uniform(-.4, .4) for _ in range(3)])
        sz = P['cs'] * (1 - .55 * f) * (1, 1.6, 2.5)[lod] * rnd.uniform(.85, 1.15)
        m.card((math.cos(a) * r, y, math.sin(a) * r), sz, nr, rnd.uniform(-math.pi, math.pi), P['cell'], (.62 + .38 * f) * rnd.uniform(.85, 1.1), (0, y - .5, 0))
    return m


def tree(kind, seed, lod):
    if kind in ('meta', 'cedar'):
        return conifer(kind, seed, lod)
    rnd = random.Random(seed * 97 + {'plane': 1, 'camphor': 2, 'osm': 3, 'ginkgo': 4, 'cherry': 5}[kind])
    m = M()
    P = dict(plane=dict(h=11.5, clear=3.3, r=4.7, n=5, cells=(0, 0, 0, 1), bark='bark_p', tr=.21, cs=2.1, num=150, flat=.92, up=.85),
             camphor=dict(h=8.8, clear=2.5, r=3.9, n=5, cells=(2, 2, 3), bark='bark', tr=.17, cs=1.75, num=150, flat=.80, up=.8),
             osm=dict(h=3.4, clear=.5, r=1.55, n=5, cells=(4, 4, 5), bark='bark', tr=.06, cs=.95, num=80, flat=1.0, up=.7),
             cherry=dict(h=4.9, clear=1.35, r=2.9, n=6, cells=(8, 8, 8, 9), bark='bark', tr=.13, cs=1.35, num=135, flat=.8, up=.75),
             ginkgo=dict(h=9.0, clear=2.6, r=2.5, n=7, cells=(6,), bark='bark', tr=.12, cs=1.5, num=105, flat=1.35, up=1.3))[kind]
    H, R, clear = P['h'], P['r'], P['clear']
    cy = clear + (H - clear) * .52
    ry = (H - clear) * .5
    ctr = np.array([0, cy - .4, 0])
    sides = (8, 5, 3)[lod]
    # 主干和一级枝
    lean = (rnd.uniform(-.25, .25), rnd.uniform(-.25, .25))
    top = np.array([lean[0], clear, lean[1]])
    pts = [(0, -.25, 0), (0, .15, 0), (lean[0] * .4, 1.12, lean[1] * .4), (lean[0] * .41, 1.13, lean[1] * .41), (lean[0] * .7, clear * .6, lean[1] * .7), tuple(top)]
    rad = [P['tr'] * 1.45, P['tr'] * 1.15, P['tr'], P['tr'], P['tr'] * .92, P['tr'] * .85]
    m.tube(P['bark'], pts, rad, sides, paint=1.125 if kind in ('plane', 'camphor', 'ginkgo', 'cherry') else 0)
    ends = []
    nb = P['n'] if lod < 2 else 3
    for i in range(nb):
        a = 2 * math.pi * (i + rnd.uniform(-.25, .25)) / nb
        el = rnd.uniform(.45, .95) * P['up']
        ln = R * rnd.uniform(.72, .95)
        p = top.copy()
        q = [p.copy()]
        d = np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)])
        k = 4 if lod == 0 else 2
        for s in range(k):
            p = p + d * ln / k * 1.15
            d = d + np.array([rnd.uniform(-.14, .14), rnd.uniform(.02, .16), rnd.uniform(-.14, .14)])
            d /= np.linalg.norm(d)
            q.append(p.copy())
        m.tube(P['bark'], q, np.linspace(P['tr'] * .52, .025, len(q)), max(3, sides - 3))
        ends += q[1:]
        if lod == 0:
            for s in range(1, len(q)):
                for _ in range(2):
                    b = rnd.uniform(0, 6.28)
                    e = q[s] + np.array([math.cos(b), rnd.uniform(.1, .7), math.sin(b)]) * R * rnd.uniform(.25, .42)
                    m.tube(P['bark'], [q[s], (q[s] + e) / 2 + np.array([0, .12, 0]), e], [P['tr'] * .2, P['tr'] * .13, .012], 3)
    if lod == 0:
        t2 = top + np.array([lean[0], (H - clear) * .62, lean[1]])
        m.tube(P['bark'], [top, (top + t2) / 2 + rnd.uniform(-.2, .2), t2], [P['tr'] * .6, P['tr'] * .34, .03], 5)
    # 叶簇：椭球壳层为主，里面稀一点，底部留空
    num = {0: P['num'], 1: int(P['num'] * .36), 2: 13}[lod]
    cs = P['cs'] * {0: 1.0, 1: 1.62, 2: 2.75}[lod]
    if kind == 'osm':
        cs = P['cs'] * {0: 1.0, 1: 1.5, 2: 2.2}[lod]
    # 几个鼓包，轮廓不那么圆
    lobes = [(rnd.uniform(0, 6.28), rnd.uniform(-.3, .8), rnd.uniform(.10, .26)) for _ in range(7)]
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(num):
        f = (i + .5) / num
        y = 1 - 1.72 * f
        th = ga * i + rnd.uniform(-.35, .35)
        rr = math.sqrt(max(0, 1 - y * y))
        k = 1.0
        for a, e, g in lobes:
            c = math.cos(th - a) * rr * math.cos(e) + y * math.sin(e)
            k += g * max(0, c - .55) * 1.6 - .05
        s = rnd.choice((1, 1, .94, .80, .62)) if lod < 2 else .78
        p = np.array([math.cos(th) * rr * R * k * s, cy + y * ry * min(1.12, k) * s, math.sin(th) * rr * R * k * s]) + np.array([lean[0], 0, lean[1]]) * .8
        out = p - ctr
        o = out / np.linalg.norm(out)
        nrm = o * .8 + np.array([rnd.uniform(-1, 1), rnd.uniform(-.5, .9), rnd.uniform(-1, 1)]) * .75
        # 下部和里层更暗
        sh = (.60 + .40 * np.clip((y + .8) / 1.5, 0, 1)) * (.62 + .38 * s) * rnd.uniform(.88, 1.1)
        m.card(p, cs * rnd.uniform(.8, 1.18), nrm, rnd.uniform(-math.pi, math.pi), rnd.choice(P['cells']), sh, ctr)
    return m


def hedge(lod):
    """1 米长 1 米高 1 米宽的绿篱，摆放时再拉伸"""
    rnd = random.Random(5)
    m = M()
    q = m.b('leafbox')
    ctr = np.array([0, .3, 0])
    n = {0: 34, 1: 12}[lod]
    for i in range(n):
        f = rnd.random()
        side = rnd.random()
        if side < .4:
            p = (rnd.uniform(-.5, .5), .93, rnd.uniform(-.36, .36))
            nr = (rnd.uniform(-.4, .4), 1, rnd.uniform(-.4, .4))
        else:
            sg = rnd.choice((-1, 1))
            p = (rnd.uniform(-.5, .5), rnd.uniform(.15, .85), sg * .40)
            nr = (rnd.uniform(-.4, .4), .3, sg)
        m.card(p, (.62, .95)[lod], nr, rnd.uniform(-3, 3), rnd.choice((4, 4, 5)), .62 + .42 * p[1], ctr, m='leafh')
    for sg in (-1, 1):                                             # 两头也有叶子
        for i in range((5, 2)[lod]):
            p = (sg * .5, rnd.uniform(.2, .8), rnd.uniform(-.25, .25))
            m.card(p, (.55, .8)[lod], (sg, .3, rnd.uniform(-.4, .4)), rnd.uniform(-3, 3), rnd.choice((4, 4, 5)), .62 + .42 * p[1], ctr, m='leafh')
    # 里面一个暗色实心块，挡住对面
    b = m.b('hcore')
    for nn, r, u in (((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (1, 0, 0), (0, 0, -1)), ((1, 0, 0), (0, 0, -1), (0, 1, 0)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0))):
        nn, r, u = (np.array(v, float) for v in (nn, r, u))
        e = np.array([.47, .42, .36])
        c = np.array([0, .42, 0]) + nn * e
        b0 = len(b['p'])
        for a, w in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            p = c + r * a * abs(r @ e) + u * w * abs(u @ e)
            b['p'].append(p)
            b['n'].append(nn)
            b['uv'].append((0, 0))
            b['uv2'].append((.95, 0))
            b['c'].append((.05, .075, .035, 1) if w < 0 else (.09, .13, .05, 1))
        b['i'] += [b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3]
    m.v.pop('leafbox')
    return m


def bush(lod):
    """一团灌木：直径 1 米、高 1 米，圆形的暗心外面插满叶片"""
    rnd = random.Random(9)
    m = M()
    ctr = np.array([0, .32, 0])
    n = (40, 13)[lod]
    for i in range(n):
        y = 1 - 1.15 * (i + .5) / n                                  # 上半球为主，均匀撒点
        a = i * 2.39996
        r = math.sqrt(max(0, 1 - y * y))
        nr = np.array([r * math.cos(a), y, r * math.sin(a)])
        p = np.array([0, .40, 0]) + nr * np.array([.38, .46, .38]) * rnd.uniform(.86, 1.08)
        m.card(p, (.46, .80)[lod] * rnd.uniform(.85, 1.15), nr + np.array([rnd.uniform(-.35, .35), .15, rnd.uniform(-.35, .35)]), rnd.uniform(-3, 3), rnd.choice((4, 4, 5)), .55 + .45 * p[1], ctr, m='leafh')
    b = m.b('hcore')
    k = (8, 6)[lod]
    rows = ((.22, 0), (.33, .32), (.24, .66), (.02, .80))
    b0 = len(b['p'])
    for r, y in rows:
        for i in range(k):
            a = math.tau * i / k
            b['p'].append(np.array([r * math.cos(a), y, r * math.sin(a)]))
            v = np.array([math.cos(a), (y - .3) * 1.6, math.sin(a)])
            b['n'].append(v / np.linalg.norm(v))
            b['uv'].append((0, 0))
            b['uv2'].append((.95, 0))
            b['c'].append((.045 + y * .05, .07 + y * .07, .03 + y * .02, 1))
    for j in range(len(rows) - 1):
        for i in range(k):
            p, q = b0 + j * k + i, b0 + j * k + (i + 1) % k
            b['i'] += [p, q, p + k, q, q + k, p + k]
    return m


def ivy(lod):
    """2 米见方的一片爬墙藤，贴在墙上，朝 +z"""
    rnd = random.Random(12)
    m = M()
    ctr = np.array([0, 0, -2.5])
    for i in range((46, 13)[lod]):
        p = (rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(.03, .22))
        m.card(p, (.52, .95)[lod] * rnd.uniform(.8, 1.2), (rnd.uniform(-.45, .45), rnd.uniform(0, .5), 1), rnd.uniform(-3, 3), rnd.choice((4, 4, 5)), .55 + p[2] * 1.8, ctr, m='leafh')
    return m


def main():
    atlas()
    blob = bytearray()
    idx = {}

    def put(a, t):
        a = np.ascontiguousarray(a, t)
        o = len(blob)
        blob.extend(a.tobytes())
        return [o, a.nbytes]
    for kind, sd in (('plane', 2), ('camphor', 2), ('osm', 1), ('ginkgo', 1), ('cherry', 2), ('meta', 1), ('cedar', 1)):
        for v in range(sd):
            for lod in range(3):
                m = tree(kind, v, lod)
                idx['t_%s%d_%d' % (kind, v, lod)] = [dict(m=k, p=put(q['p'], '<f4'), n=put(q['n'], '<f4'), uv=put(q['uv'], '<f4'), uv2=put(q['uv2'], '<f4'), c=put(q['c'], '<f4'), i=put(q['i'], '<i4')) for k, q in m.v.items()]
                print(kind, v, lod, {k: len(q['i']) // 3 for k, q in m.v.items()})
    for lod, (nm, fn) in ((l, q) for l in range(2) for q in (('hedge', hedge), ('bush', bush), ('ivy', ivy))):
        m = fn(lod)
        idx['%s_%d' % (nm, lod)] = [dict(m=k, p=put(q['p'], '<f4'), n=put(q['n'], '<f4'), uv=put(q['uv'], '<f4'), uv2=put(q['uv2'], '<f4'), c=put(q['c'], '<f4'), i=put(q['i'], '<i4')) for k, q in m.v.items()]
    open(ROOT + '/game/data/trees.bin', 'wb').write(zlib.compress(bytes(blob), 8))
    json.dump(dict(raw=len(blob), idx=idx), open(ROOT + '/game/data/trees.json', 'w'))
    print(len(blob))


if __name__ == '__main__':
    main()
