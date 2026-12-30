"""0.18.0 新做的几处：近代物理楼跨路连廊、计算小楼、鸿基广场、北区南门、中校区西北角那栋高楼的屋顶。
依据写在 docs/places.md 的 0.18.0 一节，照片只看不用。"""
import math
import random
import numpy as np
import geo as G
import layout as L
from build import fq, roof, parapet, BLANK, WIN, SMALL, CURTAIN, TILE, GRANITE, CONC, PAINT, METAL
from builds import ring, band, edges, sgn, wk
from east_ext import Ed, eds
from hero import booth, boom, sign

K = L.KERB
WTILE = (.86, .86, .83)
DK = (.10, .12, .14, .15)


def slab(o, P, y, up=1, C=(.72, .71, .68, .7), col=False):
    P = G.pos(P)
    v, t = G.triangulate(P)
    o.s.add('flat', [(a, y, b) for a, b in v], (0, up, 0), v, t if up > 0 else [(i, k, j) for i, j, k in t], C=C)
    if col:
        o.col.append(np.array([(v[i][0], y, v[i][1]) for tr in t for i in tr], float))


def phylink(o):
    """近代物理楼到单分子科学楼的过街连廊：白瓷砖、一层高、架在方柱上，柱子伸出屋面，底下是路（全景 east_0029，2021-10-09；卫星图 2026-03-13）"""
    g = o.g
    x0, x1, z0, z1 = 441.3, 466.7, 596.0, 602.6
    P = G.pos(G.rect(x0, z0, x1, z1))
    y = max(g.y1(x, z) for x in (x0, 460, x1) for z in (z0, z1)) + K
    s, t, r = y + 3.9, y + 4.5, y + 7.9
    ring(o, P, s, t + .95, BLANK, 3, 3, WTILE, TILE)
    ring(o, P, t + .95, r + .6, BLANK, 3, 3, WTILE, TILE)
    slab(o, P, s, -1, (.66, .66, .63, .8))
    o.solid(((x0 + x1) / 2, (s + r) / 2, (z0 + z1) / 2), (x1 - x0, r - s, z1 - z0))
    roof(o, P, r)
    parapet(o, P, r, .6, tint=WTILE, layer=TILE)
    for e in eds(P, lambda e: abs(e.nn[1]) > .8):
        for i in range(8):                                             # 一排两扇的窗
            u = e.d * (i + .5) / 8
            e.box(o, u - .85, u + .85, t + 1.0, t + 2.6, .06, (.84, .85, .86, .4), .01)
            for q in (-1, 1):
                e.box(o, u + q * .40 - .36, u + q * .40 + .36, t + 1.08, t + 2.52, .03, DK, .06)
            e.box(o, u - 1.0, u + 1.0, t + .88, t + 1.0, .16, (.74, .74, .71, .7), bottom=True)
        e.box(o, 0, e.d, t - .04, t + .06, .10, (.62, .62, .60, .7), bottom=True)
    for x in (447.0, 453.0, 456.0, 463.3, 466.2):                              # 方柱贴着两边墙面，伸出屋面
        for z in (z0 - .05, z1 + .05):
            yy = g.y1(x, z)
            o.s.box('facade', (x, (yy + r + 1.4) / 2, z), (.55, r + 1.4 - yy, .7), 0, C=WTILE, **wk(TILE))
            o.solid((x, (yy + s) / 2, z), (.55, s - yy, .7))
    for x in (453.0, 466.2):
        o.s.box('facade', (x, s - .3, (z0 + z1) / 2), (.5, .6, z1 - z0), 0, bottom=True, C=WTILE, **wk(TILE))
    # 东头路边一间带百叶的白色设备间，几级台阶
    a, c, p, q = 463.6, 469.6, 603.2, 608.6
    yy = g.y1(466, 606) + K
    o.s.box('facade', ((a + c) / 2, yy + .5, (p + q) / 2), (c - a, 1.4, q - p), 0, C=(.82, .82, .79), **wk(TILE))
    o.s.box('facade', ((a + c) / 2 + .6, yy + 2.4, (p + q) / 2), (c - a - 1.2, 2.5, q - p - .2), 0, C=(.90, .90, .88), **wk(PAINT))
    o.s.box('flat', ((a + c) / 2 + .6, yy + 3.72, (p + q) / 2), (c - a - .8, .16, q - p + .2), 0, bottom=True, C=(.60, .60, .58, .7))
    o.s.box('flat', (a + 1.16, yy + 2.5, 606.2), (.08, .8, 1.5), 0, C=(.16, .17, .18, .6))
    o.solid(((a + c) / 2, yy + 1.8, (p + q) / 2), (c - a, 3.8, q - p))


def dormlink(o):
    """东校区 366、367 号学生公寓之间的连廊：卫星图（2026-03-13）和 OSM 都有这条约 7 米宽、比两头楼矮的窄条；
    底下架空、层数、立面没有近照，是推断。原来错做成和 367 号一样高的六层实心楼"""
    g = o.g
    x0, x1, z0, z1 = 232.9, 240.1, 542.4, 561.8
    P = G.pos(G.rect(x0, z0, x1, z1))
    C = (.80, .77, .69)
    y = max(g.y1(x, z) for x in (x0, x1) for z in (z0, z1)) + K
    s, r = y + 3.5, y + 10.3
    ring(o, P, s, r + .8, BLANK, 3, 3, C, TILE)
    slab(o, P, s, -1, (.70, .69, .66, .8))
    o.solid(((x0 + x1) / 2, (s + r) / 2, (z0 + z1) / 2), (x1 - x0, r - s, z1 - z0))
    roof(o, P, r)
    parapet(o, P, r, .8, tint=C, layer=TILE)
    for e in eds(P, lambda e: abs(e.nn[0]) > .8):
        for i in range(5):
            u = e.d * (i + .5) / 5
            for f in (0, 1):
                h = s + .35 + f * 3.3
                e.box(o, u - 1.25, u + 1.25, h + .75, h + 2.45, .06, (.84, .85, .86, .4), .01)
                for q in (-1, 1):
                    e.box(o, u + q * .60 - .55, u + q * .60 + .55, h + .83, h + 2.37, .03, DK, .06)
                e.box(o, u - 1.4, u + 1.4, h + .63, h + .75, .16, (.66, .65, .62, .7), bottom=True)
        for f in (0, 1):
            e.box(o, 0, e.d, s - .04 + f * 3.45, s + .30 + f * 3.45, .10, (.62, .61, .58, .7), bottom=True)
    for i in range(6):                                                   # 两排方柱，中间和两侧都走得过去
        z = z0 + .7 + (z1 - z0 - 1.4) * i / 5
        for x in (x0 + .4, x1 - .4):
            yy = g.y1(x, z)
            o.s.box('facade', (x, (yy + s) / 2, z), (.5, s - yy, .5), 0, C=C, **wk(TILE))
            o.solid((x, (yy + s) / 2, z), (.5, s - yy, .5))
    for i in range(3):
        o.lights.append(((x0 + x1) / 2, s - .4, z0 + (z1 - z0) * (i + .5) / 3, 9, 1.0, 0))


def x_calc(o, b):
    """计算小楼：米灰方格瓷砖，窗间墙垛高出女儿墙，东北角一道圆头的瓷砖雨篷，底下深色玻璃门厅和弧形台阶（全景 east_0030，2021-10-09）"""
    y, yt = b['y0'], b['ytop']
    T = b['c']
    for e in eds(b['fp'], lambda e: e.d > 9):
        n = max(1, round(e.d / 7.4))
        for i in range(n + 1):
            u = min(max(e.d * i / n, .5), e.d - .5)
            lo = y + 4.8 if e.nn[1] < -.8 and u < 13 else y - .3
            e.st(o, u - .5, u + .5, lo, yt + .9, .22, T, TILE)
    e = max(eds(b['fp'], lambda e: e.nn[1] < -.8), key=lambda e: e.d)
    f = min(eds(b['fp'], lambda e: e.nn[0] > .8), key=lambda q: -q.P(q.d / 2)[0])
    for q, a, c in ((e, .3, 10.6), (f, max(0, f.d - 4.2), f.d - .2)):
        q.box(o, a, c, y + .02, y + 3.4, .10, DK, .02)
        n = max(2, round((c - a) / 1.45))
        for i in range(n + 1):
            u = a + .04 + (c - a - .08) * i / n
            q.box(o, u - .035, u + .035, y + .02, y + 3.4, .06, (.50, .52, .54, .3), .12)
        q.box(o, a, c, y + 2.35, y + 2.42, .05, (.50, .52, .54, .3), .12)
    c0, c1 = e.P(10.9, 0), e.P(0, 0)                                    # 西端、东北角
    z = min(c0[1], c1[1])
    P = max(G.union([G.pos(G.rect(c0[0], z - 2.5, c1[0], z + .8)), G.pos(G.disc(c1[0], z + .35, 2.85, 40))]), key=lambda p: abs(G.area(p)))
    P = G.pos(P)
    ring(o, P, y + 3.5, y + 4.65, BLANK, 3, 3, T, TILE)
    slab(o, P, y + 3.5, -1, (.80, .80, .77, .6))
    slab(o, P, y + 4.65, 1, (.56, .55, .53, .8), col=True)
    for x, zz in ((c0[0] + .5, z - 2.0), ((c0[0] + c1[0]) / 2, z - 2.0), (c1[0] - .3, z - 1.9), (c1[0] + 2.0, z + 1.2)):
        gy = o.g.y1(x, zz)
        o.s.box('facade', (x, (gy + y + 3.5) / 2, zz), (.5, y + 3.5 - gy, .5), 0, C=T, **wk(TILE))
        o.solid((x, y + 1.5, zz), (.5, 4.0, .5))
    g = min(o.g.y1(*p) for p in P[::4]) + K                              # 弧形台阶
    n = max(1, math.ceil((y - g) / .16))
    for i in range(n):
        q = G.pos(G.grow([P], .32 * i, 'round')[0]) if i else P
        h = y - .01 - (y - g) * i / n
        ring(o, q, g - .4, h, BLANK, 3, 3, (.56, .40, .36), GRANITE, col=False)
        slab(o, q, h, 1, (.58, .44, .40, .5), col=True)
    L.KEEP2.append(G.grow([P], 1.5, 'round')[0])


def x_vent(o, b):
    """单分子科学楼：原来的门厅，西头屋面上几根深色排风管（全景 east_0030 右侧）"""
    from east_ext import x_door
    x_door(o, b)
    for i, (x, z) in enumerate(((470.5, 598), (473.4, 598.4), (478.5, 599), (484, 602))):
        o.s.box('flat', (x, b['ytop'] + 1.2, z), (.42, 2.6, .42), 0, C=(.20, .19, .18, .6))
        o.s.box('flat', (x, b['ytop'] + 2.6, z), (.62, .2, .62), 0, bottom=True, C=(.16, .15, .15, .6))


def x_hongji(o, b):
    """鸿基广场：米色瓷砖，每层一道橙色腰线，朝金寨路一面挂满广告牌，北边两个楼梯间高出屋面
    （街景 2020-12-25、2022-03-24；2025 年公开的学习园地航拍）"""
    y, yt = b['y0'], b['ytop']
    OR, T = (.74, .34, .20, .7), b['c']
    h1, fh = 4.4, 3.4
    p = b['fp']
    for f in range(1, b['n']):
        yy = y + h1 + (f - 1) * fh
        if yy < yt:
            band(o, p, yy - .11, yy + .11, .07, OR)
    band(o, p, yt - .45, yt + .05, .55, (.80, .76, .68, .7))
    for e in eds(p, lambda e: e.nn[0] > .5 or e.nn[1] > .9 and e.d < 8):
        if e.d < 4:
            continue
        a, c = (.6, e.d - 2.6) if e.d > 20 else (.1, e.d - .1)
        lo, hi = y + h1 + .9, y + h1 + 3.6 * fh
        e.box(o, a, c, lo - .9, lo, .55, (.16, .17, .19, .5), bottom=True)
        e.box(o, a, c, lo, hi, .42, (.40, .42, .44, .5), bottom=True)
        if e.d > 20:
            for i, C in enumerate(((.62, .78, .84), (.84, .86, .84), (.88, .88, .86))):
                u0, u1 = a + (c - a) * i / 3 + .12, a + (c - a) * (i + 1) / 3 - .12
                e.box(o, u0, u1, lo + .2, hi - .2, .05, (*C, .4), .42)
                if i < 2:
                    e.box(o, u0, u1, lo + .2, lo + 2.0, .02, (.36, .58, .30, .4), .47)
                    e.box(o, u0, u1, lo + 2.0, lo + 2.7, .02, (.22, .42, .70, .4), .47)
            for i in range(9):                                          # 转角一条木色格栅
                e.box(o, e.d - 2.4, e.d - 1.9, lo + (hi - lo) * i / 9, lo + (hi - lo) * i / 9 + .7, .25, (.40, .22, .12, .7), bottom=True)
    for x, z, w, d, h in ((192.0, 85.0, 11.6, 11.5, 6.4), (228.8, 88.2, 9.0, 11.0, 3.6), (205, 96, 9, 6, 2.8)):
        q = G.orect(x, z, w, d, 4.3)
        ring(o, G.pos(q), yt - 1.1, yt + h, SMALL if h > 5 else BLANK, 3.6, 3.4, T, TILE, 1)
        roof(o, G.pos(q), yt + h)
        parapet(o, G.pos(q), yt + h, .5, tint=T, layer=TILE)


def x_nwa(o, b):
    """中校区西北角高楼：两头各一块高出屋面（2026-03-13 卫星图），名称和外观没有近照，近似"""
    p = G.pos(b['p'])
    x0, x1, z0, z1 = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p)
    for a, c in ((x0, x0 + 12), (x1 - 13, x1 - 6)):
        q = G.pos(G.rect(a, z0 + .1, c, z1 - .1))
        yt = b['ytop']
        ring(o, q, yt - 1.1, yt + 3.4, BLANK, 3, 3, b['c'], TILE)
        roof(o, q, yt + 3.4)
        parapet(o, q, yt + 3.4, .6, tint=b['c'], layer=TILE)


def northgate(o):
    """北区南门：黄山路北侧两栋楼之间的通道，左边米色方门柱挂白底竖牌，右边蓝色道闸机（全景 north_0016，2021-10-13）"""
    g = o.g
    x, z = 439.4, -319.6
    y = g.y1(x, z) + K
    ST = (.80, .77, .70)
    for w, y0, y1 in ((1.9, -.3, .5), (1.5, .5, 4.1), (1.8, 4.1, 4.3), (2.05, 4.3, 4.55), (1.5, 4.55, 4.75)):
        o.s.box('facade', (x, y + (y0 + y1) / 2, z), (w, y1 - y0, w), 0, bottom=True, C=ST, **wk(GRANITE))
    o.solid((x, y + 2.2, z), (1.7, 5, 1.7))
    o.s.box('flat', (x, y + 2.3, z + .78), (.92, 3.3, .07), 0, bottom=True, C=(.95, .95, .94, .35))
    sign(o, 'nq_v', (x, y + 2.42, z + .83), (0, 1), 2.8, 1)
    sign(o, 'nq_s', (x, y + .82, z + .83), (0, 1), .16, 1)
    yy = g.y1(450.2, z) + K
    for q in (442.0, 449.6):
        o.s.box('flat', (q, yy + .75, z - 2), (.45, 1.5, .4), 0, C=(.05, .22, .62, .4))
        o.s.box('glow_white', (q, yy + 1.15, z - 1.79), (.3, .35, .02), 0)
        o.solid((q, yy + .75, z - 2), (.45, 1.5, .4))
    boom(o, 442.4, z - 2, yy, 0, 3.4, up=True)
    booth(o, (450.0, z - 5.0), 0, 1.9, 1.9)


EXT = dict(calc=x_calc, vent=x_vent, hongji=x_hongji, nwa=x_nwa)


def build(o):
    phylink(o)
    dormlink(o)
    northgate(o)
