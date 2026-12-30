"""0.26.0 西校区照实景重做的外形：学生活动中心、三教门洞、电学楼力学楼门厅、特种实验楼、科技实验楼、阶梯步道、
严济慈广场、气膜馆里的冰场、核院（同步辐射实验室）校内大门、合作化路上关着的后勤门。
依据见 docs/west_review_0.26.md：学校三维地图的实拍全景（2021-10-13，真实较旧）、2026-03-13 卫星图、
科大新闻网 2026-01-16（冰场）、2020-09 与 2021-07-20 的实拍照片。照片只看不用，尺寸按比例估，看不到的面是推断。"""
import math
import random
import numpy as np
import geo as G
import layout as L
from build import fq, roof, parapet, BLANK, WIN, TEACH, CURTAIN, TILE, BRICK, CONC, PAINT, GRANITE, METAL
from builds import base, ring, band, occ, wk
from east import seg, Fr
from east_ext import Ed, eds, stairs, glassbox
from hero import column, sign, wallk, K
from monument import tube, fig, BRONZE

GTAN = (.62, .55, .49)                               # 活动中心：灰褐色竖砌窄条砖
WT = (.90, .90, .88, .6)
SILV = (.72, .74, .76, .35)
DK = (.06, .08, .10, .12)
STN = (.72, .70, .66)
Y1 = lambda o, x, z: o.g.y1(x, z) + K


def bld(name, near=None):
    q = [b for b in L.BLD if b['name'] == name]
    return min(q, key=lambda b: math.dist(np.mean(b['p'], 0), near)) if near else q[0]


def edge(p, at, d=5.0):
    """离 at 最近的一面墙"""
    return min(eds(G.pos(p), lambda e: e.d > d), key=lambda e: abs((at[0] - e.a[0]) * e.nn[0] + (at[1] - e.a[1]) * e.nn[1]) + max(0, -e.u(*at)) + max(0, e.u(*at) - e.d))


def flat(o, q, y, C, layer=GRANITE, up=1):
    v, t = G.triangulate(G.pos(q))
    t = np.asarray(t).reshape(-1, 3)
    o.s.add('facade', [(x, y, z) for x, z in v], (0, up, 0), v, t.tolist() if up > 0 else [w[::-1] for w in t.tolist()], C=C, **wk(layer))


def slab(o, q, y, th=.3):
    """能站人的板：上下两面碰撞"""
    v, t = G.triangulate(G.pos(q))
    for w in np.asarray(t).reshape(-1, 3):
        P = [(v[i][0], y, v[i][1]) for i in w]
        o.col.append(np.array(P, float))
        o.col.append(np.array([(x, y - th, z) for x, _, z in P[::-1]], float))


# ---------- 学生活动中心 ----------
ACT_N = [(-957, -70), (-917, -70), (-917, -36), (-957, -36)]
ACT_S = [(-929, -15), (-912, -15), (-901, -3), (-950, 39.5), (-957, 30.5), (-926, 4)]
ACT_W = [(-957, -14), (-934, -14), (-934, -2), (-945, 7), (-957, 7)]
ACT_B = [(-929, -36), (-917.4, -36), (-917.4, -15), (-929, -15)]


def act(o, b):
    """三大块三层楼，窄条砖加白横带，稀疏的蓝框窗；中间三层高处一道长桥架在白圆柱上，底下露天大台阶上二层平台"""
    p, y, lo = base(o, b)
    y = max(y, 8.35)
    k = b['part']
    n = 2 if k == 'W' else 3
    yt = y + 4.4 + 3.9 * (n - 1)
    b['y0'], b['ytop'] = y, yt + 1.0
    ring(o, p, lo, y, BLANK, 3, 3, (.55, .53, .50), GRANITE)
    ring(o, p, y, y + 4.4, WIN, 4.6, 4.4, GTAN, TILE, 1)
    ring(o, p, y + 4.4, yt, WIN, 4.6, 3.9, GTAN, TILE, n - 1, .6)
    ring(o, p, yt, yt + 1.0, BLANK, 3, 3, GTAN, TILE)
    for i in range(n):
        h = y + 4.4 + 3.9 * i
        band(o, p, h - .32, h + .16, .14, WT)
    band(o, p, yt + .85, yt + 1.05, .10, WT)
    occ(o, p, y, yt)
    roof(o, p, yt, (.66, .65, .63))
    parapet(o, p, yt, 1.0, tint=GTAN, layer=TILE)
    rng = random.Random(len(k) + ord(k))
    x0, x1 = min(q[0] for q in p), max(q[0] for q in p)
    z0, z1 = min(q[1] for q in p), max(q[1] for q in p)
    m = G.Mask(G.grow([p], -2.2))
    for _ in range({'N': 26, 'S': 16, 'W': 8}[k]):                    # 屋顶上一堆机组和风管（卫星图）
        q = (rng.uniform(x0, x1), rng.uniform(z0, z1))
        if m([q])[0]:
            s = (rng.uniform(1.2, 3.2), rng.uniform(.7, 1.6), rng.uniform(1.0, 2.2))
            o.s.box('flat', (q[0], yt + s[1] / 2, q[1]), s, 0, C=(.74, .75, .75, .6))
    if k == 'S':                                                     # 朝路口的尖角：深色玻璃门、白雨棚、挂字
        e = edge(p, (-906.5, -9), 8)
        g = Y1(o, *e.P(e.d / 2, 2))
        e.box(o, 2.0, e.d - 2.0, g, y + 3.3, .10, DK, off=.03)
        for i in range(5):
            u = 2.0 + (e.d - 4.0) * i / 4
            e.box(o, u - .05, u + .05, g, y + 3.3, .16, SILV, off=.03)
        e.box(o, 1.0, e.d - 1.0, y + 3.35, y + 3.75, 2.9, WT, bottom=True)
        for u in (1.6, e.d - 1.6):
            column(o, *e.P(u, 2.4), g, y + 3.4, .17, WT)
        o.signs.append(dict(k='b_w_hd', c=(e.P(e.d / 2, .16)[0], y + 6.6, e.P(e.d / 2, .16)[1]), n=e.nn, h=1.35, max=e.d - 3, back=False))
        e = edge(p, (-925, 18), 30)                                  # 东南长墙：底层一排蓝膜大窗
        u = 6.0
        while u < e.d - 6:
            e.box(o, u, u + 3.0, y + .7, y + 3.0, .06, (.20, .36, .52, .15), off=.02)
            e.box(o, u - .1, u + 3.1, y + .55, y + .7, .16, WT)
            u += 5.2
    if k == 'N':                                                     # 东头：弧形挑台三层，白栏板，底层蓝膜玻璃
        e = edge(p, (-917, -52), 20)
        for i in (1, 2):
            h = y + 4.4 + 3.9 * (i - 1)
            r = 7.6 - 1.8 * i
            c = e.P(e.d * .45, 0)
            q = [e.P(e.d * .45 - 10, 0)] + [(c[0] + e.t[0] * 10 * math.cos(a) * -1 + e.nn[0] * r * math.sin(a), c[1] - e.t[1] * 10 * math.cos(a) + e.nn[1] * r * math.sin(a)) for a in np.linspace(.12, math.pi - .12, 13)] + [e.P(e.d * .45 + 10, 0)]
            flat(o, q, h, (.70, .69, .66), CONC)
            flat(o, q, h - .28, WT[:3], PAINT, -1)
            slab(o, q, h)
            for a, c_ in zip(q, q[1:]):
                d = math.dist(a, c_)
                yaw = math.atan2(c_[1] - a[1], c_[0] - a[0])
                mm = ((a[0] + c_[0]) / 2, (a[1] + c_[1]) / 2)
                o.s.box('flat', (mm[0], h - .04, mm[1]), (d + .06, .5, .16), yaw, bottom=True, C=WT)
                for hh in (.45, .75, 1.05):
                    o.s.box('flat', (mm[0], h + hh, mm[1]), (d, .05, .05), yaw, bottom=True, C=SILV)
                o.s.box('flat', (a[0], h + .55, a[1]), (.06, 1.1, .06), yaw, C=SILV)
                o.solid((mm[0], h + .5, mm[1]), (d, 1.1, .1), yaw)
            g = Y1(o, *c)
            for a in (.7, 1.57, 2.44):
                x, z = c[0] - e.t[0] * 9 * math.cos(a) + e.nn[0] * (r - .8) * math.sin(a), c[1] - e.t[1] * 9 * math.cos(a) + e.nn[1] * (r - .8) * math.sin(a)
                if i == 2:
                    column(o, x, z, g, h - .1, .22, WT)
        e.box(o, e.d * .45 - 8, e.d * .45 + 8, y + .3, y + 3.3, .08, (.16, .32, .50, .12), off=.02)


def act_bridge(o):
    """三层高处的过街桥、二层混凝土平台、露天大台阶、广场上的石球和花箱"""
    s = bld('西区学生活动中心')
    y = s['y0']
    x0, z0, x1, z1 = -929, -36, -917.4, -15
    h0, h1 = y + 8.0, y + 12.4
    p = R(x0, z0, x1, z1)
    for e in eds(p):
        if abs(e.nn[0]) > .5:
            fq(o, e.P(0), e.P(e.d), h0, h1, BLANK, 3, 4.4, .4, (.80, .79, .76), PAINT, 0, h0, 0, e.nn)
            e.pan(o, 1.0, e.d - 1.0, h0 + 1.3, h0 + 3.3, CURTAIN, 1.4, 2.0, (.30, .44, .56), METAL, 1)
            o._wall(e.P(0), e.P(e.d), h0, h1)
            e.box(o, 0, e.d, h1 - .1, h1 + .3, .12, WT)
    flat(o, p, h1, (.66, .65, .63), CONC)
    flat(o, p, h0, WT[:3], PAINT, -1)
    slab(o, p, h0 + .3)
    slab(o, p, h1)
    for x in (x0 + 1.6, x1 - 1.6):
        for z in (z0 + 4.0, z0 + 10.5, z0 + 17.0):
            column(o, x, z, Y1(o, x, z), h0, .34, WT)
    # 二层平台（北半边）和大台阶
    hd = y + 4.4
    q = R(x0, z0, x1, z0 + 9.0)
    flat(o, q, hd, (.60, .58, .55), GRANITE)
    flat(o, q, hd - .35, (.80, .79, .76), PAINT, -1)
    slab(o, q, hd, .35)
    o.s.box('flat', ((x0 + x1) / 2, hd - .17, z0 + 9.0), (x1 - x0, .36, .14), 0, bottom=True, C=WT)
    o.s.box('glass', ((x0 + x1) / 2, hd + .6, z0 + 9.0), (x1 - x0, 1.0, .05), 0)
    o.solid(((x0 + x1) / 2, hd + .55, z0 + 9.0), (x1 - x0, 1.1, .1))
    o.s.box('glass', (x0, hd + .6, z0 + 4.5), (.05, 1.0, 9.0), 0)
    o.solid((x0, hd + .55, z0 + 4.5), (.1, 1.1, 9.0))
    gx = x1 + 7.6                                                    # 台阶从广场往西上到平台
    g = Y1(o, gx, z0 + 5)
    n = math.ceil((hd - g) / .155)
    for i in range(n):
        h = hd - (hd - g) * (i + .5) / n
        x = x1 + (gx - x1) * (i + .5) / n
        o.s.box('facade', (x, h - .17, z0 + 4.6), ((gx - x1) / n + .01, .34, 7.6), 0, C=(.66, .62, .57), **wk(GRANITE))
    A = [(x1, hd, z0 + .8), (gx, g, z0 + .8), (gx, g, z0 + 8.4), (x1, hd, z0 + 8.4)]
    o.col.append(np.array([A[0], A[2], A[1], A[0], A[3], A[2]], float))
    for z in (z0 + .7, z0 + 8.5):
        for i in range(6):
            f = (i + .5) / 6
            h = hd - (hd - g) * f
            t_ = h + .7 + (hd - g) / 12
            o.s.box('flat', (x1 + (gx - x1) * f, (t_ + g - .3) / 2, z), ((gx - x1) / 6 + .02, t_ - g + .3, .22), 0, C=WT)
        o.solid(((x1 + gx) / 2, (hd + g) / 2, z), (gx - x1, hd - g + 1.6, .22))
    o.s.box('facade', (x1 + .1, (hd + g) / 2 - .3, z0 + 4.6), (.2, hd - g - .2, 7.6), 0, C=(.80, .79, .76), **wk(CONC))      # 台阶背面封墙
    o.solid((x1 + .1, (hd + g) / 2 - .3, z0 + 4.6), (.2, hd - g - .2, 7.6))
    rng = random.Random(9)
    line = [(-895.5, -41), (-877, -18.5), (-896, -2.5)]              # 广场边：石球、锈色花箱
    pts = G.resample(line, 2.2)                                      # 学校实景地图机位 14（2021-10-13）：约两米一个，车钻不过去
    for i, q in enumerate(pts):
        h = Y1(o, *q)
        tube(o, (q[0], h + .28, q[1]), (q[0], h + .29, q[1]), .30, .30, (.58, .58, .57, .8), m=10)
        o.post.append((q[0], h - .1, q[1], .30, .68))               # 石头的，实打实挡住
    for q in ((-905, -30), (-905, -25), (-899, -20), (-903, -14)):
        h = Y1(o, *q)
        o.s.box('flat', (q[0], h + .35, q[1]), (2.4, .7, 1.1), .8, C=(.42, .24, .16, .8))
        o.solid((q[0], h + .35, q[1]), (2.4, .7, 1.1), .8)
        for j in range(3):
            o.put('bush', q[0] + (j - 1) * .5, h + .62, q[1] + (j - 1) * .5, rng.uniform(0, 3), (.9, .7, .9), (.7, .85, .5))


R = G.rect


# ---------- 门厅 ----------
def portal(o, e, u, w, h, dep, key=None, C=SILV, text_h=.7, glass=(.12, .20, .26, .1), side=None):
    """板框玻璃门厅：两边板柱、一道厚檐，里面深色玻璃门"""
    g = Y1(o, *e.P(u, dep + 1))
    e.box(o, u - w / 2, u + w / 2, g + h - 1.1, g + h, dep, C, bottom=True)
    e.solid(o, u - w / 2, u + w / 2, g + h - 1.1, g + h, dep)
    for s in (-1, 1):
        a, b = sorted((u + s * w / 2, u + s * (w / 2 - .8)))
        e.box(o, a, b, g - .2, g + h - 1.1, dep, C)
        e.solid(o, a, b, g - .2, g + h - 1.1, dep)
    e.box(o, u - w / 2 + .8, u + w / 2 - .8, g + .1, g + h - 1.1, .10, glass, off=.04)
    f = min(max(Y1(o, *e.P(u + s * (w / 2 - .8), d)) for s in (-1, 0, 1) for d in (.2, dep)), g + .14) + .025
    e.st(o, u - w / 2 + .8, u + w / 2 - .8, f - .4, f, dep, (.62, .60, .57), GRANITE)      # 门厅地面
    n = max(3, round((w - 1.6) / 1.5))
    for i in range(n + 1):
        q = u - w / 2 + .8 + (w - 1.6) * i / n
        e.box(o, q - .04, q + .04, g + .1, g + h - 1.1, .16, SILV, off=.04)
    e.box(o, u - w / 2 + .8, u + w / 2 - .8, g + 2.5, g + 2.62, .16, SILV, off=.04)
    if key:
        c = e.P(u, dep + .03)
        sign(o, key, (c[0], g + h - .55, c[1]), e.nn, text_h, w - .8)
    if side:
        c = e.P(u + side[1] * (w / 2 - .4), dep + .03)
        sign(o, side[0], (c[0], g + h * .42, c[1]), e.nn, 2.4)
    return g


def tread(o, e, u0, u1, d0, d1, n=3):
    """门前几级宽台阶，每级 0.09 米：走得过去也不挡车"""
    for i in range(n):
        a = d0 + (d1 - d0) * i / n
        q = e.P((u0 + u1) / 2, a)
        e.st(o, u0, u1, Y1(o, *q) - .3, Y1(o, *q) + .09 * (n - i) / n, (d1 - d0) / n, (.70, .66, .62), GRANITE, a)


def halls(o):
    b = bld('电一楼')                                                 # 计算机学院、网安学院（全景 west_0058）
    e = Ed((-682.5, 166.3), (-694.5, 166.3), (-1.0, 0.0), (0.0, -1.0), 12.0)
    portal(o, e, 6, 11.4, 6.2, 5.2, 'w26_cs', (.46, .48, .50, .35), side=('w26_wa', 1))
    tread(o, e, -1.5, 13.5, 5.3, 8.3, 4)
    b = bld('电四楼')                                                 # 计算机实验教学中心（west_0050）
    e = edge(b['p'], (-784, 179.5), 20)
    u = e.u(-774.5, 191.5)
    u = min(max(u, 5), e.d - 5)
    g = portal(o, e, u, 7.4, 4.4, 3.0, None, (.56, .48, .40, .7))
    e.box(o, u - 4.6, u + 4.6, g + 4.4, g + 4.55, 3.8, (.34, .56, .50, .15), bottom=True)
    c = e.P(u, .06)
    e.box(o, u - 1.1, u + 1.1, g + 5.4, g + 14.4, .05, (*L.WW.WB.MOSAIC, .8))
    c = e.P(u, .14)
    sign(o, 'w26_js', (c[0], g + 9.8, c[1]), e.nn, 8.0)
    tread(o, e, u - 5, u + 5, 3.1, 6.1, 5)
    # 力一楼（west_0060）：两层高的玻璃雨篷体块
    b = bld('力一楼')
    e = edge(b['p'], (-611.5, 97), 9)                                # 门厅在两翼拐角的突出体块上（学校实景地图机位 62）
    u = e.d * .5
    g = portal(o, e, u, 10.5, 8.6, 4.6, 'w26_l1', (.40, .35, .30, .7), .8)
    glassbox(o, e, u - 3.6, u + 3.6, g + 8.6, g + 12.2, 3.0, fh=3.6)
    tread(o, e, u - 6, u + 6, 4.7, 6.8, 3)
    for nm, key, at in (('力二楼', 'w26_l2', (-573.4, 122.5)), ('力四楼', 'w26_l4', (-573.4, 169))):      # 挑出一间玻璃房，下面门厅
        b = bld(nm)
        e = edge(b['p'], at, 5)
        u, w = e.d / 2, min(e.d - .4, 7.6)
        g = portal(o, e, u, w, 4.6, 3.4, key, (.40, .35, .30, .7), .6)
        glassbox(o, e, u - w / 2 + .5, u + w / 2 - .5, g + 4.6, g + 8.4, 2.6)


def teach3(o):
    """三教 A 楼南面中段：四层高的门洞，方柱顶着一道浮雕横梁；每层窗下白挑板放外机（west_0049）"""
    b = bld('第三教学楼A、B楼')
    y, C = b['y0'], L.WW.WB.MOSAIC
    e = edge(b['p'], (-745, 89), 25)
    us = [e.u(x, 89) for x in (-764.6, -758.9, -754.6)]
    for u in us:
        e.st(o, u - .45, u + .45, y - .6, y + 15.6, 1.7, C, TILE)
        e.solid(o, u - .45, u + .45, y - .6, y + 15.6, 1.7)
    a, c = min(us) - .45, max(us) + .45
    e.st(o, a, c, y + 15.6, y + 19.4, 1.9, C, TILE)
    e.box(o, a + .5, c - .5, y + 16.3, y + 18.7, .10, (.74, .66, .54, .8), off=1.9)
    rng = random.Random(3)
    for i in range(16):                                              # 浮雕：高低不一的小块，内容看不清，不编
        u = a + .9 + (c - a - 1.8) * i / 15
        h = rng.uniform(.5, 1.7)
        e.box(o, u - .22, u + .22, y + 17.5 - h / 2, y + 17.5 + h / 2, .10, (.64, .55, .43, .8), off=2.0)
    e.box(o, a + .5, c - .5, y + 4.0, y + 15.4, .06, DK, off=.03)
    for h in (4.0, 8.2, 12.0):
        e.box(o, a + .4, c - .4, y + h - .15, y + h + .15, .5, (.70, .64, .55, .8), bottom=True)


def redlab(o):
    """特种实验楼（west_0018）：砖红墙加灰竖条，底下两层大玻璃，长玻璃雨棚"""
    b = bld('特种实验楼')
    e = edge(b['p'], (-882, min(q[1] for q in b['p'])), 30)
    y, yt = b['y0'], b['ytop']
    g = Y1(o, *e.P(e.d / 2, 2))
    n = round(e.d / 7.2)
    for i in range(n + 1):
        u = min(max(e.d * i / n, .5), e.d - .5)
        e.box(o, u - .5, u + .5, y + 8.0, yt, .22, (.58, .58, .57, .7))
    e.box(o, 1.2, e.d - 1.2, g + .3, y + 7.6, .08, (.10, .20, .30, .08), off=.03)
    m = round(e.d / 2.4)
    for i in range(m + 1):
        u = 1.2 + (e.d - 2.4) * i / m
        e.box(o, u - .05, u + .05, g + .3, y + 7.6, .14, SILV, off=.03)
    for h in (g + 3.4, y + 7.6):
        e.box(o, 1.0, e.d - 1.0, h, h + .18, .2, SILV, off=.03)
    u = e.d * .5
    e.box(o, u - 9, u + 9, g + 4.0, g + 4.14, 3.6, (.50, .60, .64, .1), bottom=True)
    for q in range(-8, 9, 4):
        e.box(o, u + q - .06, u + q + .06, g + 3.8, g + 4.0, 3.6, SILV, bottom=True)
        column(o, *e.P(u + q, 3.2), Y1(o, *e.P(u + q, 3.2)), g + 3.9, .09, SILV)
    tread(o, e, u - 9, u + 9, 3.8, 5.6, 3)


def tech(o):
    """科技实验楼西裙楼：砖红大板，三开间高门廊（west_002）"""
    b = bld('科技实验楼西裙楼')
    e = max(eds(G.pos(b['p']), lambda e: e.nn[1] > .9), key=lambda e: e.d)
    y, C = b['y0'], (.60, .28, .19, .7)
    u = e.d * .5
    g = Y1(o, *e.P(u, 3))
    for q in (-10.5, -3.5, 3.5, 10.5):
        e.box(o, u + q - .7, u + q + .7, g - .2, y + 9.6, 2.6, C)
        e.solid(o, u + q - .7, u + q + .7, g - .2, y + 9.6, 2.6)
    e.box(o, u - 11.2, u + 11.2, y + 9.6, y + 12.0, 2.8, C, bottom=True)
    e.box(o, u - 9.8, u + 9.8, g + .2, y + 9.6, .10, DK, off=.04)
    for i in range(13):
        q = u - 9.6 + 19.2 * i / 12
        e.box(o, q - .05, q + .05, g + .2, y + 9.6, .18, SILV, off=.04)
    c = e.P(u, 2.84)
    sign(o, 'w26_xz', (c[0], y + 10.8, c[1]), e.nn, 1.2, 14)
    tread(o, e, u - 11, u + 11, 2.9, 4.7, 3)


WB_LIFE = L.WW.WB.LIFEC


def life(o):
    """生命科学学院南塔（west_0067）：朝西一面是粉褐色实墙，一竖条小窗，低处零星几个白色挑出的方窗；其他面照片里看不到，留普通窗"""
    b = bld('生命科学学院南塔')
    y, yt = b['y0'], b['ytop']
    fh = (yt - y) / b['n']
    for e in eds(b['p'], lambda e: e.d > 12):
        if e.nn[0] > -.8:
            continue
        e.st(o, -.02, e.d + .02, y + .02, yt + .9, .10, WB_LIFE, TILE)
        for k in range(1, b['n']):                                   # 楼梯间的一竖条小窗
            h = y + k * fh + 1.0
            e.box(o, 2.0, 3.8, h, h + 1.7, .16, (.14, .22, .28, .12))
        for i in range(3):
            u = e.d * (.34 + .24 * i)
            for k in ((2,), (1, 4), (3,))[i]:
                h = y + k * fh + .7
                e.box(o, u - 1.25, u + 1.25, h - .2, h + 2.3, .55, WT, bottom=True)
                e.box(o, u - 1.05, u + 1.05, h, h + 2.1, .03, (.14, .22, .28, .12), off=.55)


# ---------- 阶梯步道 ----------
SF = Fr(-683, 78, -39)
BEDS = [(-28.5, 3.2, -11.8, 11.8), (-5.2, 2.2, 12.4, 10.9), (16.6, 2.6, 30.8, 10.2)]


def garden(o, st):
    """图书馆路口上到严济慈广场：三段台阶夹两级平台，三个石砌花坛"""
    import green as GR
    rng = random.Random(26)
    line, prof = L.STEP_LINE, L.STEP_Y
    d = math.dist(*line)
    t = ((line[1][0] - line[0][0]) / d, (line[1][1] - line[0][1]) / d)
    ang = math.atan2(t[1], t[0])
    P = lambda u, v: (line[0][0] + t[0] * u - t[1] * v, line[0][1] + t[1] * u + t[0] * v)
    for (u0, y0), (u1, y1) in zip(prof, prof[1:]):
        if y1 - y0 < .5:
            continue
        n = round((y1 - y0) / .13)
        for i in range(n):
            u = u0 + (u1 - u0) * (i + .5) / n
            for v in np.arange(-9.0, 9.1, 1.5):
                q = P(u, v)
                a, b = SF.t, (q[0] - SF.c[0], q[1] - SF.c[1])
                fu, fv = b[0] * a[0] + b[1] * a[1], -b[0] * a[1] + b[1] * a[0]
                if any(x0 - .4 < fu < x1 + .4 and z0 - .4 < fv < z1 + .4 for x0, z0, x1, z1 in BEDS) or not -1.6 < fv < 14.4:
                    continue
                h = max(o.g.y1(*P(u + (u1 - u0) / n / 2, v)), o.g.y1(*q)) + K + .025
                o.s.box('facade', (q[0], h - .15, q[1]), ((u1 - u0) / n + .01, .3, 1.52), ang, C=(.76, .72, .66), **wk(GRANITE))
    for x0, z0, x1, z1 in BEDS:
        q = [SF(x0, z0), SF(x1, z0), SF(x1, z1), SF(x0, z1)]
        for a, c in zip(q, q[1:] + q[:1]):
            k = math.ceil(math.dist(a, c) / 2)
            for i in range(k):
                m = [a[j] + (c[j] - a[j]) * (i + .5) / k for j in (0, 1)]
                h = Y1(o, *m)
                yaw = math.atan2(c[1] - a[1], c[0] - a[0])
                o.s.box('facade', (m[0], h + .1, m[1]), (math.dist(a, c) / k + .03, .8, .36), yaw, C=(.68, .60, .54), **wk(GRANITE))
                o.solid((m[0], h + .1, m[1]), (math.dist(a, c) / k, .8, .36), yaw)
        u = x0 + .9
        while u < x1 - .6:
            v = z0 + .9
            while v < z1 - .6:
                w = SF(u + rng.uniform(-.3, .3), v + rng.uniform(-.3, .3))
                GR.bush(st, *w, rng.uniform(1.3, 1.9), rng.uniform(.5, .85), rng.choice(((.72, .92, .62), (.95, .72, .50), (.80, .98, .60))), rng.uniform(0, 3))
                v += 1.35
            u += 1.35
        c = SF((x0 + x1) / 2, (z0 + z1) / 2)
        for s in (-1, 1):
            q = SF((x0 + x1) / 2 + s * (x1 - x0) * .25, (z0 + z1) / 2)
            st.tree('mag', *q, .62, False)
            st.take(*q, 1.5)


def yanplaza(o, st):
    """严济慈铜像：坐在扶手椅上朝东北，深红花岗石座，两边苏铁和红黄盆花，斜石台外一圈修剪绿篱（west_0049、卫星图）"""
    import green as GR
    c = (-757.2, 146.0)
    f = (.77, -.64)                                                  # 朝向
    yaw = math.atan2(-f[0], f[1])
    P = lambda s, d: (c[0] + s * -f[1] + d * f[0], c[1] + s * f[0] + d * f[1])
    y = Y1(o, *c)
    Q = [(-761.5, 146.5), (-756.5, 152), (-744.5, 142), (-750, 136)]
    flat(o, Q, y + .16, (.80, .77, .71))
    slab(o, Q, y + .16, .1)
    for a, b in zip(Q, Q[1:] + Q[:1]):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        o.s.box('facade', (m[0], y - .05, m[1]), (math.dist(a, b), .42, .2), math.atan2(b[1] - a[1], b[0] - a[0]), C=(.74, .70, .64), **wk(GRANITE))
    y += .16
    RG = dict(C=(.27, .085, .07), **wallk(GRANITE))
    o.s.box('facade', (c[0], y + .12, c[1]), (3.4, .28, 3.4), yaw, **RG)
    o.s.box('facade', (c[0], y + .95, c[1]), (2.1, 1.5, 2.5), yaw, **RG)
    o.s.box('facade', (c[0], y + 1.76, c[1]), (2.4, .16, 2.8), yaw, bottom=True, **RG)
    o.solid((c[0], y + 1.0, c[1]), (2.4, 1.9, 2.8), yaw)
    q = P(0, 1.26)
    sign(o, 'yan_n', (q[0], y + 1.05, q[1]), f, .40)
    k, t = 2.8 / 1.505, y + 1.84
    B = lambda s, h, d, w: o.s.box('flat', (*(lambda p: (p[0], t + h * k, p[1]))(P(s * k, d * k)),), tuple(v * k for v in w), yaw, C=BRONZE)
    B(0, .30, -.10, (.62, .42, .50))
    B(0, .62, -.30, (.62, .66, .08))
    for s in (-.34, .34):                                            # 扶手
        B(s, .58, -.06, (.09, .08, .50))
        B(s, .42, .14, (.07, .34, .07))
    fig(o, 'yan', c, t - .2944 * k, k, yaw)
    o.solid((c[0], t + 1.2, c[1]), (1.3, 2.6, 1.6), yaw)
    rng = random.Random(5)
    for s in (-1, 1):
        q = P(s * 2.7, 1.2)
        GR.bush(st, *q, 1.9, 1.35, (.62, .86, .50), .3)
        for i in range(12):
            a = math.tau * i / 12
            w = (q[0] + 1.25 * math.cos(a), q[1] + 1.25 * math.sin(a))
            tube(o, (w[0], y + .02, w[1]), (w[0], y + .20, w[1]), .11, .14, (.50, .24, .15, .8), m=6)
            blooms(o, w[0], y + .26, w[1], .24, ((.80, .08, .06), (.92, .70, .08))[i % 2], rng)
    for a, b in ((Q[0], Q[3]), (Q[1], Q[2])):                        # 两侧绿篱
        n = (a[0] - c[0], a[1] - c[1])
        d = math.dist(a, b)
        t_ = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        nn = (-t_[1], t_[0])
        if nn[0] * (a[0] - c[0]) + nn[1] * (a[1] - c[1]) < 0:
            nn = (-nn[0], -nn[1])
        for i in range(int(d / 1.1)):
            for w in (.9, 2.0):
                q = (a[0] + t_[0] * (i + .5) * 1.1 + nn[0] * w, a[1] + t_[1] * (i + .5) * 1.1 + nn[1] * w)
                GR.bush(st, *q, 1.45, .8, (.66, .90, .60), rng.uniform(0, 3))
    for q in Q + [c]:
        st.take(*q, 2.0)


# ---------- 核院（国家同步辐射实验室）校内大门 ----------
def labgate(o, st):
    """二里河桥南头，跨同一路：灰石牌墙金字、敞开的伸缩门、高门柱挑一道弧形雨棚、白门房（2009、2021 照片；位置照卫星图桥头的喇叭口，推断）"""
    z = 373.6                                                       # 桥南头和同二路之间
    GR_ = dict(C=(.58, .58, .57), **wallk(GRANITE))
    c = (-735.6, z)
    y = Y1(o, *c)
    o.s.box('facade', (c[0], y + 1.2, c[1]), (7.0, 2.8, .7), 0, **GR_)
    o.solid((c[0], y + 1.2, c[1]), (7.0, 2.8, .7))
    sign(o, 'w26_hy', (c[0], y + 1.95, c[1] - .37), (0, -1), .52, 6.2)
    sign(o, 'w26_nsrl', (c[0], y + 1.05, c[1] - .37), (0, -1), .52, 6.2)
    p = (-716.4, z)                                                  # 门柱和弧形雨棚
    y = Y1(o, *p)
    o.s.box('facade', (p[0], y + 3.6, p[1]), (1.0, 7.6, 1.0), 0, **GR_)
    o.solid((p[0], y + 3.6, p[1]), (1.0, 7.6, 1.0))
    sign(o, 'w26_v', (p[0], y + 3.9, p[1] - .52), (0, -1), 4.6)
    for i in range(9):
        a, b = i / 9, (i + 1) / 9
        q = lambda s: (p[0] - 13.5 * s, y + 5.6 + 1.5 * math.sin(s * math.pi * .62))
        A, B = q(a), q(b)
        o.s.box('flat', ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2, z), (abs(A[0] - B[0]) + .04, .3 + abs(A[1] - B[1]), 1.7), 0, bottom=True, C=(.80, .81, .82, .4))
    c = (-713.0, z + 3.4)
    y = Y1(o, *c)
    o.s.box('glass', (c[0], y + 1.5, c[1]), (4.0, 2.4, 3.2), 0, top=False)
    o.s.box('flat', (c[0], y + .45, c[1]), (4.1, 1.1, 3.3), 0, C=WT)
    o.s.box('flat', (c[0], y + 2.95, c[1]), (5.0, .3, 4.2), 0, bottom=True, C=WT)
    o.solid((c[0], y + 1.5, c[1]), (4.1, 3.1, 3.3))
    from west_gates import folded
    folded(o, (-731.0, z + .9), math.pi / 2, 9)
    for q in ((-735.6, z), (-716.4, z), (-713, z + 3.4)):
        st.take(*q, 3.4)


def shutgate(o, c, yaw, w, style):
    """关着的后勤门：米色抹灰门柱加铝合金伸缩门，或者黑色双扇铁门（2020-09 照片）"""
    y = Y1(o, *c)
    cs, sn = math.cos(yaw), math.sin(yaw)
    P = lambda u: (c[0] + cs * u, c[1] + sn * u)
    C = (.76, .69, .56) if style == 'fold' else (.56, .55, .53)
    for s in (-1, 1):
        q = P(s * (w / 2 + .45))
        o.s.box('facade', (q[0], y + 1.4, q[1]), (.9, 3.1, .8), yaw, C=C, **wallk(CONC if style == 'fold' else GRANITE))
        o.s.box('facade', (q[0], y + 3.0, q[1]), (1.1, .18, 1.0), yaw, bottom=True, C=C, **wallk(CONC))
        o.solid((q[0], y + 1.4, q[1]), (.9, 3.1, .8), yaw)
    if style == 'fold':
        n = int(w / .42)
        for i in range(n + 1):
            q = P(-w / 2 + w * i / n)
            o.s.box('flat', (q[0], y + .78, q[1]), (.05, 1.56, .34), yaw, C=(.76, .77, .78, .3))
        for h in (.25, .8, 1.35):
            o.s.box('flat', (c[0], y + h, c[1]), (w, .05, .05), yaw, bottom=True, C=(.76, .77, .78, .3))
        h = 1.6
    else:
        for s in (-1, 1):
            q = P(s * w / 4)
            o.s.box('flat', (q[0], y + 1.25, q[1]), (w / 2 - .06, 2.5, .06), yaw, C=(.05, .05, .055, .5))
            q = P(s * .35)
            o.s.box('flat', (q[0], y + 1.2, q[1]), (.08, .5, .16), yaw, C=(.5, .5, .5, .3))
        h = 2.5
    o.solid((c[0], y + h / 2, c[1]), (w, h, .3), yaw)


# ---------- 气膜馆和冰场 ----------
RINK = (-566.4, -213.0, -553.6, -188.0)              # 冰面约 12.8 × 25 米，三百多平方米


def dome(o, b):
    """西区气膜馆：白色气膜，南头进门；里面西半边冰场（2026-01-15 启用），东半边羽毛球场，地上灰地毯。
    冰面大小照报道的约三百平方米，场地怎么摆是推断；标志、吉祥物不做"""
    p, y, lo = base(o, b)
    x0, z0, x1, z1 = L.WW.WB.W.DOME
    c = ((x0 + x1) / 2, (z0 + z1) / 2)
    a, d = (x1 - x0) / 2, (z1 - z0) / 2
    y = Y1(o, c[0], z1 + 1.5) + .04
    y = max(y, max(o.g.y1(*q) for q in G.resample(p + p[:1], 2)) + K + .02)
    b['y0'], b['ytop'] = y, y + 11
    M = 9
    s_ = lambda v, e: math.copysign(abs(v) ** e, v)
    U = [(s_(math.cos(t), .62), s_(math.sin(t), .62)) for t in np.linspace(math.pi / 2, math.pi / 2 + math.tau, 1441)]
    W = [(a * u, d * v) for u, v in U]
    cum = np.concatenate([[0], np.cumsum([math.dist(m, n) for m, n in zip(W, W[1:])])])
    N = round(cum[-1] / 2.4)
    S = [(np.interp((i + .5) / N * cum[-1], cum, [w[0] for w in W]), np.interp((i + .5) / N * cum[-1], cum, [w[1] for w in W])) for i in range(N)]

    def pt(i, j, off=0.0):
        f = math.pi / 2 * j / M
        q = math.cos(f) ** .62 if j < M else 0.0
        x, z = S[i % N]
        k = 1 - off / 18
        return c[0] + x * q * k, y + 10.9 * math.sin(f) ** .85 - off * (j > 0), c[1] + z * q * k
    door = N - 1                                                     # 最后一段正对南边
    for i in range(N):
        for j in range(M):
            if i == door and j == 0:
                continue
            for off, C in ((0, (.93, .94, .94, .8)), (.16, (.16, .50, .50, .8) if j < 2 else (.90, .87, .78, .8))):
                q = [pt(i, j, off), pt(i + 1, j, off), pt(i + 1, j + 1, off), pt(i, j + 1, off)]
                nn = np.cross(np.subtract(q[2], q[0]), np.subtract(q[3], q[1]))
                m = np.mean(q, 0) - np.array([c[0], y, c[1]])
                if (np.dot(nn, m) < 0) != (off > 0):
                    nn = -nn
                nn = nn / max(np.linalg.norm(nn), 1e-9)
                if np.dot(np.cross(np.subtract(q[3], q[0]), np.subtract(q[1], q[0])), nn) < 0:
                    q = q[::-1]
                o.s.quad('flat', *q, n=tuple(nn), C=C)
                o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
    B = [(pt(i, 0)[0], pt(i, 0)[2]) for i in range(N)]
    for i in range(N):
        if i != door:
            m = ((B[i][0] + B[(i + 1) % N][0]) / 2, (B[i][1] + B[(i + 1) % N][1]) / 2)
            e = (B[(i + 1) % N][0] - B[i][0], B[(i + 1) % N][1] - B[i][1])
            o.s.box('facade', (m[0], (lo + y) / 2 + .18, m[1]), (math.hypot(*e) + .05, y - lo + .36, .4), math.atan2(e[1], e[0]), C=(.60, .60, .58), **wk(CONC))
    for i in range(0, N, 3):                                         # 拉索
        for j in range(M - 1):
            u, v = pt(i, j), pt(i, j + 1)
            tube(o, (u[0], u[1] + .03, u[2]), (v[0], v[1] + .03, v[2]), .035, .035, (.70, .72, .74, .5), m=4)
    # 门斗：两边玻璃、平顶，前后敞开
    zd = B[door][1]
    for s in (-1, 1):
        o.s.box('glass', (c[0] + s * 1.35, y + 1.35, zd + 1.3), (.08, 2.7, 3.2), 0)
        o.solid((c[0] + s * 1.35, y + 1.35, zd + 1.3), (.1, 2.7, 3.2))
        for q in (-.3, 2.9):
            o.s.box('flat', (c[0] + s * 1.35, y + 1.35, zd + q), (.14, 2.8, .14), 0, C=SILV)
    o.s.box('flat', (c[0], y + 2.82, zd + 1.3), (3.1, .22, 3.6), 0, bottom=True, C=SILV)
    sign(o, 'w26_qm', (c[0], y + 3.35, zd + 3.0), (0, 1), .62, 4)
    ns = 8                                                           # 馆内地坪比南边路面高一米多，门口做一段矮台阶
    for i in range(ns):
        q = (c[0], zd + 3.1 + i * .36)
        g_ = Y1(o, *q)
        h = y - (y - g_) * (i + 1) / (ns + 1)
        o.s.box('facade', (q[0], (h + g_ - .2) / 2, q[1]), (2.9, h - g_ + .2, .37), 0, C=(.62, .62, .60), **wk(GRANITE))
        o.solid((q[0], (h + g_ - .2) / 2, q[1]), (2.9, h - g_ + .2, .37))
    # 地面
    fl = G.grow([G.pos(B)], -.1)[0]
    rk = RINK
    flat(o, [q for q in fl], y, (.40, .41, .43), PAINT)
    slab(o, fl, y, .3)
    o.s.box('flat', (c[0], y - .06, zd + 1.4), (2.6, .12, 3.0), 0, C=(.40, .41, .43, .9))
    o.solid((c[0], y - .08, zd + 1.4), (2.6, .15, 3.0))
    kc = 2.2
    ice = [(rk[0] + kc, rk[1]), (rk[2] - kc, rk[1]), (rk[2], rk[1] + kc), (rk[2], rk[3] - kc), (rk[2] - kc, rk[3]), (rk[0] + kc, rk[3]), (rk[0], rk[3] - kc), (rk[0], rk[1] + kc)]
    v, t = G.triangulate(G.pos(ice))
    o.s.add('flat', [(x, y + .025, z) for x, z in v], (0, 1, 0), v, t, C=(.84, .92, .96, .04))
    xm, zm = (rk[0] + rk[2]) / 2, (rk[1] + rk[3]) / 2
    H = lambda x, z, w, l, C: o.s.box('flat', (x, y + .03, z), (w, .012, l), 0, C=C)
    H(xm, zm, rk[2] - rk[0], .22, (.72, .08, .08, .05))
    for q in (-4.4, 4.4):
        H(xm, zm + q, rk[2] - rk[0], .20, (.08, .20, .62, .05))
    for i in range(24):
        a0 = math.tau * i / 24
        o.s.box('flat', (xm + 2.2 * math.cos(a0), y + .03, zm + 2.2 * math.sin(a0)), (.07, .012, .60), a0, C=(.08, .20, .62, .05))
    # 白围板：四角切斜，东边中间留一个门
    k = 2.2
    q = [(rk[2], zm - .9), (rk[2], rk[1] + k), (rk[2] - k, rk[1]), (rk[0] + k, rk[1]), (rk[0], rk[1] + k), (rk[0], rk[3] - k), (rk[0] + k, rk[3]), (rk[2] - k, rk[3]), (rk[2], rk[3] - k), (rk[2], zm + .9)]
    for m, n in zip(q, q[1:]):
        dd, yaw = math.dist(m, n), math.atan2(n[1] - m[1], n[0] - m[0])
        w = ((m[0] + n[0]) / 2, (m[1] + n[1]) / 2)
        o.s.box('flat', (w[0], y + .55, w[1]), (dd + .08, 1.1, .12), yaw, C=(.92, .93, .94, .4))
        o.s.box('flat', (w[0], y + .12, w[1]), (dd + .1, .22, .16), yaw, C=(.90, .72, .10, .5))
        o.s.box('flat', (w[0], y + 1.12, w[1]), (dd + .1, .07, .17), yaw, C=(.10, .30, .62, .5))
        o.solid((w[0], y + .58, w[1]), (dd + .1, 1.16, .16), yaw)
    # 羽毛球场：东半边三片
    for zc in (-215.5, -200.5, -185.5):
        cx = -543.6
        gq = R(cx - 3.6, zc - 7.2, cx + 3.6, zc + 7.2)
        flat(o, gq, y + .015, (.10, .36, .24), PAINT)
        for u, w, l in ((-3.05, .04, 13.4), (3.05, .04, 13.4), (-2.59, .04, 13.4), (2.59, .04, 13.4)):
            H(cx + u, zc, w, l, WT)
        for vv in (-6.7, -5.94, -1.98, 1.98, 5.94, 6.7):
            H(cx, zc + vv, 6.1, .04, WT)
        for s in (-1, 1):
            tube(o, (cx + s * 3.2, y, zc), (cx + s * 3.2, y + 1.55, zc), .04, .04, (.12, .40, .26, .4), m=6)
            o.post.append((cx + s * 3.2, y, zc, .06, 1.5))
        o.s.box('glass', (cx, y + 1.2, zc), (6.3, .7, .02), 0)
        o.s.box('flat', (cx, y + 1.54, zc), (6.3, .05, .03), 0, C=WT)
        o.solid((cx, y + .8, zc), (6.3, 1.5, .06))
    for x in (-564, -555, -546, -538.5):                             # 顶灯
        for z in (-216, -200.5, -185):
            h = y + (7.2 if x in (-564, -538.5) else 9.0) - (1.6 if abs(z + 200.5) > 10 else 0)
            o.s.box('flat', (x, h, z), (1.5, .08, .7), 0, bottom=True, C=(1.0, 1.0, .98, .3))
            o.lights.append((x, h - .3, z, 12, 1.25, 0))
    # 换鞋的长凳和一排冰鞋架
    for z in (-207, -202.6, -198.4, -194):
        o.put('bench', rk[2] + 2.0, y, z, math.pi / 2, 1)
    b['rink'] = (*rk, y)
    L.RINK_Y = y


# ---------- 图书馆前路口 ----------
def junction(o, st):
    """路口中间的斜绿篱岛：修剪绿篱，东南一侧停车（卫星图）"""
    import green as GR
    rng = random.Random(8)
    for a, b in (((-646.6, 37.0), (-633.0, 25.2)), ((-633.0, 25.2), (-626, 23.6)), ((-626, 23.6), (-620.6, 29.4))):
        d = math.dist(a, b)
        for i in range(int(d / 1.05) + 1):
            for w in (.2, 1.3, 2.4):
                t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
                q = (a[0] + t[0] * i * 1.05 - t[1] * w, a[1] + t[1] * i * 1.05 + t[0] * w)
                if G.inside([G.grow([G.pos(D_ISLE)], -.5)[0]], [q])[0]:
                    GR.bush(st, *q, 1.5, .85, (.64, .90, .60), rng.uniform(0, 3))


D_ISLE = [(-648, 37.4), (-640, 29.6), (-632.6, 23.4), (-627, 22.2), (-622, 25), (-618.4, 30.6), (-619.6, 33.6), (-624.4, 31), (-629, 28.6), (-637, 34.4), (-645, 41)]


def bikes(o, st, a, b, yaw, pr=.85, seed=1):
    rng = random.Random(seed)
    d = math.dist(a, b)
    for i in range(int(d / .72)):
        q = (a[0] + (b[0] - a[0]) * i * .72 / d, a[1] + (b[1] - a[1]) * i * .72 / d)
        if rng.random() < pr and not st.onroad([q])[0]:
            o.put('scooter' if rng.random() < .7 else 'bike', q[0], Y1(o, *q), q[1], yaw + rng.uniform(-.1, .1), 1, rng.choice(((.85, .72, .10), (.10, .50, .52), (.86, .86, .84), (.12, .12, .13), (.62, .10, .10))))


def canteen(o):
    """西区学生食堂两个大门前的四级宽台阶（全景 west_0096，2020-12-24）"""
    b = bld('西区学生食堂')
    for at in ((-867.8, -173.6), (-892.6, -154)):
        e = edge(b['p'], at, 8)
        u = min(max(e.u(*at), 5), e.d - 5)
        tread(o, e, u - 5, u + 5, .1, 2.5, 4)


def rooftops(o):
    """屋顶设备：教学楼、实验楼是一排排机组和风管，宿舍是成排的太阳能板（2026-03-13 卫星图；台数和摆法是推断）"""
    rng, n = random.Random(31), 0
    for b in L.BLD:
        k = b['name']
        lab = any(k.startswith(q) for q in ('第三教学楼C', '电一楼', '电二楼', '电三楼', '力一楼', '力二楼', '力三楼', '力四楼', '力五楼', '特种实验楼', '科技实验楼', '生命科学学院'))
        dorm = k.startswith('西区') and k.endswith('号学生公寓')
        if not (lab or dorm) or b.get('cust'):
            continue
        p = G.pos(b['p'])
        c = np.mean(p, 0)
        if not -1100 < c[0] < -330:
            continue
        e = max(eds(p), key=lambda e: e.d)
        fh = (b['ytop'] - b['y0'])
        y = b['ytop'] - {'teach': 1.2, 'dorm': 1.2, 'edorm': 1.0}.get(b['st'], .8)
        m = G.Mask(G.grow([p], -2.0))
        dep = 24
        if dorm:
            u = 3.0
            while u < e.d - 3:
                for v in (-3.2, -5.6, -8.0, -10.4):
                    q = e.P(u, v)
                    if m([q])[0] and m([e.P(u + 1.6, v - .8)])[0]:
                        o.s.box('flat', (q[0], y + .75, q[1]), (1.8, .07, 1.5), e.yaw, bottom=True, C=(.07, .10, .20, .15))
                        o.s.box('flat', (q[0], y + .35, q[1]), (.08, .7, 1.2), e.yaw, C=(.6, .6, .6, .5))
                        n += 1
                u += 2.0
        else:
            for _ in range(int(abs(G.area(p)) / 42)):
                q = e.P(rng.uniform(2, e.d - 2), -rng.uniform(2.4, dep))
                if m([q])[0]:
                    s = (rng.uniform(1.0, 3.4), rng.uniform(.6, 1.7), rng.uniform(.8, 1.8))
                    o.s.box('flat', (q[0], y + s[1] / 2, q[1]), s, e.yaw, C=(.72, .73, .73, .6))
                    n += 1
    print('      西区屋顶设备', n)


def _tent(o, st, c):
    """3 米见方的白色尖顶帐篷"""
    y = Y1(o, *c)
    Q = [(c[0] + sx * 1.5, c[1] + sz * 1.5) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for q in Q:
        yq = Y1(o, *q)
        tube(o, (q[0], yq - .1, q[1]), (q[0], y + 2.3, q[1]), .035, .035, (.75, .76, .78, .4), m=6)
        o.solid((q[0], y + 1.1, q[1]), (.1, 2.3, .1))
    for a, b in zip(Q, Q[1:] + Q[:1]):
        A, B, T = (a[0], y + 2.3, a[1]), (b[0], y + 2.3, b[1]), (c[0], y + 3.3, c[1])
        n = np.cross(np.subtract(B, A), np.subtract(T, A))
        n = n / np.linalg.norm(n) * (1 if n[1] > 0 else -1)
        for tri, m in (((A, B, T), n), ((A, T, B), -n)):
            fwd = np.dot(np.cross(np.subtract(tri[1], tri[0]), np.subtract(tri[2], tri[0])), m) < 0
            o.s.add('flat', list(tri), tuple(m), [(0, 0)] * 3, [0, 1, 2] if fwd else [0, 2, 1], C=(.93, .93, .92, .5))
        o.s.box('flat', ((a[0] + b[0]) / 2, y + 2.22, (a[1] + b[1]) / 2), (abs(a[0] - b[0]) + .03, .22, abs(a[1] - b[1]) + .03), 0, bottom=True, C=(.93, .93, .92, .5))
    st.take(*c, 2.2)


def fitness(o, st):
    """活动中心东边的圆形健身区和路口东边草地上的三顶白帐篷。位置照 2026-03-13 卫星图；帐篷也可能是那天临时搭的，卫星图只看得出有器材，器材的种类是推断"""
    BL, YE = (.10, .28, .55, .4), (.85, .62, .10, .4)
    F = Fr(-881.4, 2.6, 0)
    def post(q, h, r=.045, C=BL):
        y = Y1(o, *q)
        tube(o, (q[0], y - .1, q[1]), (q[0], y + h, q[1]), r, r, C, m=6)
        return y
    def bar(a, b, h, C=YE, r=.028):
        y = Y1(o, *a)
        tube(o, (a[0], y + h, a[1]), (b[0], y + h, b[1]), r, r, C, m=6)
    for v in (-3.2, -2.65):                                          # 双杠
        a, b = F(-3.4, v), F(-1.2, v)
        y = post(a, 1.35), post(b, 1.35)
        bar(a, b, 1.35)
    o.solid((F(-2.3, -2.92)[0], y[0] + .7, F(-2.3, -2.92)[1]), (2.3, 1.4, .65))
    a, b = F(1.2, -3.2), F(3.0, -3.2)                                # 单杠
    y = post(a, 2.2, .05), post(b, 2.2, .05)
    bar(a, b, 2.2)
    for q in (a, b):
        o.solid((q[0], y[0] + 1.1, q[1]), (.12, 2.2, .12))
    for u in (-3.0, 0, 3.0):                                         # 漫步机、扭腰器
        a, b = F(u - .55, 3.0), F(u + .55, 3.0)
        y = post(a, 1.25), post(b, 1.25)
        bar(a, b, 1.25)
        for k in (-.2, .2):
            q = F(u + k, 3.0)
            tube(o, (q[0], y[0] + 1.2, q[1]), (q[0], y[0] + .25, q[1] + .12), .02, .02, YE, m=5)
            o.s.box('flat', (q[0], y[0] + .22, q[1] + .12), (.16, .04, .34), 0, bottom=True, C=(.12, .12, .12, .2))
        o.solid((F(u, 3.0)[0], y[0] + .65, F(u, 3.0)[1]), (1.2, 1.3, .3))
    for c in ((-827.0, -27.0), (-820.6, -24.0), (-823.6, -18.6)):
        _tent(o, st, c)


def blooms(o, x, y, z, r, C, rng):
    """一小丛草花：几片斜着错开的花瓣片，不是圆球"""
    for i in range(3):
        a = rng.uniform(0, math.tau)
        d = r * rng.uniform(.1, .6)
        o.s.box('flat', (x + d * math.cos(a), y + rng.uniform(0, .07), z + d * math.sin(a)), (r * 1.1, .035, r * .8), a, C=tuple(k * rng.uniform(.82, 1.08) for k in C) + (.85,))


def library(o, st):
    """图书馆（全景 west_0041，2021-10-13）：大门左边一个二、三层挑出来的圆柱体块，中间鼓一个弧形窗；右边一整面不开窗的弧墙；
    广场上两个石砌花坛，圆盘顶的灯柱，南边一排单车。圆柱体块的大小按照片里的角度估，约 ±1 米"""
    import green as GR
    TY = L.WW.WB.BROWN
    b = bld('西区图书馆')
    p = G.pos(b['p'])
    y, hi = b['y0'], b['ytop']
    fh = (hi - 1.0 - y) / b['n']
    c, r, lo = (-579.3, -12.3), 7.45, y + fh + .1
    circ = G.pos(G.disc(*c, r, 56))
    out = lambda q: not G.inside([p], [q])[0]
    for e in eds(circ):
        if out(e.P(e.d / 2)):
            fq(o, e.P(0), e.P(e.d), lo, hi, BLANK, 3, 3, .3, TY, TILE, 0, lo, 0, e.nn)
            o._wall(e.P(0), e.P(e.d), lo, hi)
            e.box(o, 0, e.d, hi - .02, hi + .16, .10, WT, bottom=True)
    for q in G.sub([circ], [p]):
        flat(o, q, lo, WT[:3], PAINT, -1)
        flat(o, q, hi - .06, (.62, .61, .59), CONC)
    f = (-.72, .694)                                                 # 弧形窗朝广场
    w = (c[0] + f[0] * (r - .35), c[1] + f[1] * (r - .35))
    bay = G.pos(G.disc(*w, 1.75, 24))
    for e in eds(bay):
        if math.dist(e.P(e.d / 2), c) < r:
            continue
        fq(o, e.P(0), e.P(e.d), lo, hi - .5, BLANK, 3, 3, .3, TY, TILE, 0, lo, 0, e.nn)
        o._wall(e.P(0), e.P(e.d), lo, hi - .5)
        for k in (0, 1):
            h = lo + k * fh
            e.box(o, 0, e.d, h + .85, h + 2.7, .05, (.30, .46, .60, .12))
            for g in (.80, 1.55, 2.68):
                e.box(o, -.02, e.d + .02, h + g, h + g + .07, .09, WT, bottom=True)
            e.box(o, -.035, .035, h + .85, h + 2.7, .09, WT)
    for q in G.sub([bay], [circ]):
        flat(o, q, lo, WT[:3], PAINT, -1)
        flat(o, q, hi - .5, WT[:3], PAINT)
    for s in (-1, 1):                                                # 弧形窗两边各一扇
        a = math.atan2(f[1], f[0]) + s * .335
        e = min(eds(circ), key=lambda e: math.dist(e.P(e.d / 2), (c[0] + r * math.cos(a), c[1] + r * math.sin(a))))
        for k in (0, 1):
            h = lo + k * fh
            e.box(o, -.12, e.d + .12, h + .85, h + 2.7, .07, WT)
            for i in (0, 1):
                m = e.d / 2
                e.box(o, i * m - .06 + .03, (i + 1) * m + .06 - .03, h + .93, h + 2.62, .09, (.30, .46, .60, .12))
    ARC = [(-570.8, -1.9), (-571.4, 4.2), (-572.1, 6.2), (-572.0, 8.4), (-570.8, 9.9), (-568.6, 10.3)]
    for e in eds(p):                                                 # 右边的弧墙：不开窗，顶上一条斜天窗
        m = [any(math.dist(e.P(u), q) < .25 for q in ARC) for u in (0, e.d)]
        if all(m):
            e.st(o, -.03, e.d + .03, y - .3, hi - .25, .12, TY, TILE)
    # 花坛
    rng = random.Random(41)
    DG, CP = (.30, .28, .27), (.42, .26, .21)
    for bed in __import__('west_data').LIB_PLAZA['beds']:
        q = G.pos(bed)
        top = max(Y1(o, *v) for v in q) + .50
        for e in eds(q):
            g = min(Y1(o, *e.P(0)), Y1(o, *e.P(e.d)))
            e.box(o, -.02, e.d + .02, g - .3, top, .30, DG, -.30, 'facade', **wk(GRANITE))
            e.box(o, -.05, e.d + .05, top, top + .08, .40, CP, -.35, 'facade', True, **wk(GRANITE))
            v = e.P(e.d / 2, -.15)
            o.solid((v[0], (g + top) / 2 - .1, v[1]), (e.d, top - g + .4, .30), e.yaw)
        inn = G.grow([q], -.3)[0]
        flat(o, inn, top - .08, (.17, .27, .09), PAINT)
        x0, x1 = min(v[0] for v in q), max(v[0] for v in q)
        z0, z1 = min(v[1] for v in q), max(v[1] for v in q)
        mk = G.Mask(G.grow([q], -1.0))
        cx = [sum(v[i] for v in q) / len(q) for i in (0, 1)]
        for i in range(300):
            v = (rng.uniform(x0, x1), rng.uniform(z0, z1))
            if not mk([v])[0]:
                continue
            k = rng.random()
            if k < .22:
                s = rng.uniform(.8, 1.3)
                o.put('bush', v[0], top - .1, v[1], rng.uniform(0, 3), (s, s * .85, s), (.62, .88, .52))
            else:                                                    # 黄、橙、红的草花
                C = rng.choice(((.92, .72, .08), (.90, .40, .06), (.78, .10, .06), (.92, .80, .20)))
                for j in range(3):
                    u = (v[0] + rng.uniform(-.4, .4), v[1] + rng.uniform(-.4, .4))
                    if mk([u])[0]:
                        blooms(o, u[0], top + .08, u[1], .20, C, rng)
        for i in (0, 2):                                             # 灯柱：深灰圆杆，顶上一个浅色圆盘
            v = (cx[0] + (q[i][0] - cx[0]) * .72, cx[1] + (q[i][1] - cx[1]) * .72)
            tube(o, (v[0], top - .1, v[1]), (v[0], top + 3.5, v[1]), .11, .11, (.16, .18, .20, .4), m=8)
            dq = G.disc(*v, .62, 16)
            flat(o, dq, top + 3.93, (.88, .84, .74), PAINT)
            flat(o, dq, top + 3.86, (.80, .77, .68), PAINT, -1)
            for e in eds(G.pos(dq)):
                e.box(o, 0, e.d, top + 3.86, top + 3.93, .02, (.88, .84, .74, .5), -.02)
            for a in range(3):
                t = math.tau * a / 3
                tube(o, (v[0], top + 3.4, v[1]), (v[0] + .34 * math.cos(t), top + 3.84, v[1] + .34 * math.sin(t)), .025, .025, (.16, .18, .20, .4), m=5)
            o.pole(v[0], top - .1, v[1], .13, 3.8)
    bikes(o, st, (-603, 29.6), (-581, 29.4), 0, .8, 4)


ENTR = [(-1018, -169, 13.5), (-439, -12, 9), (-450, -12, 8), (-346, 36, 10), (-358, 35, 7), (-368, 33, 5.5), (-994, 152, 5), (-993, 165, 6), (-867, -278, 16), (-866, -291, 13), (-866, -306, 12), (-627, -127, 21), (-608, 104, 6), (-588.5, 118, 4.5), (-650, 140, 7), (-727, -104, 6.5), (-378, 47, 4), (-551, -168, 4), (-551, -160, 3), (-551, -152, 3), (-728.8, 343, 2.6)]       # 门口不许种树


def build(o, st):
    library(o, st)
    fitness(o, st)
    canteen(o)
    rooftops(o)
    act_bridge(o)
    halls(o)
    teach3(o)
    redlab(o)
    tech(o)
    garden(o, st)
    yanplaza(o, st)
    labgate(o, st)
    import west_27
    west_27.build(o, st)
    __import__('west_28').build(o, st)
    __import__('hosp_30').gate(o, st)
    shutgate(o, (-1101.4, 227.9), math.pi / 2, 10.0, 'fold')
    shutgate(o, (-1108.6, -219.6), -.95, 5.0, 'iron')
    junction(o, st)
    bikes(o, st, (-750, 106.0), (-722, 106.0), 0, .9, 1)
    bikes(o, st, (-906, -36), (-897, -44), .8, .85, 2)
    bikes(o, st, (-884, -26), (-879, -20), 2.4, .85, 3)
