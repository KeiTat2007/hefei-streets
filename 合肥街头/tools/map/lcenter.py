"""中校区学习园地：架空底层，二层一圈通长玻璃，白色竖纹的波浪檐。
轮廓、柱子、楼梯、采光井的位置照 2025 年公开的项目平面和剖面图量，外观照同一组实拍（只看不用，来源见 docs/places.md）。"""
import math
import numpy as np
import geo as G
import layout as L
import inner as I
from inner import Room, STONE, PAINT, WARM, DAY
from hero import sign, wallk
from build import CONC, GRANITE

K = L.KERB
W = (.90, .90, .89, .55)
GR = (.42, .44, .46, .3)
W2 = L.lc_xy
FL, SOFF, CEIL, TOP = 3.5, 2.95, 6.95, 8.4        # 二层地面、架空层顶、二层顶棚、屋檐顶，相对地面，照剖面图
BIG = [(452, 327), (604, 339), (754, 364), (901, 401), (460, 701), (561, 710), (611, 717), (710, 736)]
THIN = [(421, 393), (455, 457), (444, 535), (410, 630), (458, 612), (520, 646), (518, 576), (574, 588), (538, 518), (592, 433), (629, 401), (673, 346), (607, 306), (530, 309),
        (698, 412), (715, 454), (766, 329), (906, 440), (779, 569), (720, 544), (651, 611), (633, 521), (741, 678), (743, 740), (692, 763), (599, 740)]
WELLS = [W2(667, 389), W2(498, 614)]              # 种竹子的采光井，从地面一直通到屋顶
WR = 1.3
SPI = W2(510, 402)                                # 旋转楼梯
SR0, SR1 = .9, 2.5
SA0, SA1 = math.radians(38), math.radians(-232)   # 从东南脚上，逆着绕到南边出来
SA2 = math.radians(-28)                           # 楼板从这里开始挖空
S0, S1 = W2(742, 545), W2(692, 678)               # 直跑楼梯：地面一头、楼板一头
SW = 1.45


def cylinder(o, c, r, y0, y1, C, n=28, top=False, a0=0.0, a1=math.tau, inn=False, mat='flat'):
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        p, q = (c[0] + r * math.cos(a), c[1] + r * math.sin(a)), (c[0] + r * math.cos(b), c[1] + r * math.sin(b))
        m = (a + b) / 2
        s = -1 if inn else 1
        nn = (math.cos(m) * s, 0, math.sin(m) * s)
        o.s.quad(mat, *I.orient([(p[0], y1, p[1]), (q[0], y1, q[1]), (q[0], y0, q[1]), (p[0], y0, p[1])], nn), n=nn, **(dict(C=C) if C else {}))
    if top:
        v, t = G.triangulate(G.disc(c[0], c[1], r, n))
        o.s.add('flat', [(a, y1, b) for a, b in v], (0, 1, 0), v, t, C=C)


def wall(o, a, b, y0, y1, th, C, col=True):
    """一段薄墙，a、b 是平面上的两点；y0、y1 可以各给两头的高度"""
    ya, yb = (y0 if isinstance(y0, tuple) else (y0, y0)), (y1 if isinstance(y1, tuple) else (y1, y1))
    d = math.dist(a, b)
    if d < .01:
        return
    t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    n = (-t[1] * th / 2, t[0] * th / 2)
    P = lambda p, s, y: (p[0] + n[0] * s, y, p[1] + n[1] * s)
    for s in (1, -1):
        nn = (n[0] * s * 2 / th, 0, n[1] * s * 2 / th)
        o.s.quad('flat', *I.orient([P(a, s, yb[0]), P(b, s, yb[1]), P(b, s, ya[1]), P(a, s, ya[0])], nn), n=nn, C=C)
    for q, up in ((yb, 1), (ya, -1)):
        o.s.quad('flat', *I.orient([P(a, 1, q[0]), P(b, 1, q[1]), P(b, -1, q[1]), P(a, -1, q[0])], (0, up, 0)), n=(0, up, 0), C=C)
    for p, s, i in ((a, -1, 0), (b, 1, 1)):
        nn = (t[0] * s, 0, t[1] * s)
        o.s.quad('flat', *I.orient([P(p, 1, yb[i]), P(p, -1, yb[i]), P(p, -1, ya[i]), P(p, 1, ya[i])], nn), n=nn, C=C)
    if col:
        q = [(a[0], ya[0], a[1]), (b[0], ya[1], b[1]), (b[0], yb[1], b[1]), (a[0], yb[0], a[1])]
        o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))


def flight(R, rows, side, th=.34, rail=1.0):
    """按一排排踏步边线 [(内点, 外点, 高)] 做楼梯：踏面、踢面、底板、两侧实心栏板、斜面碰撞"""
    o = R.o
    v = lambda p, y: (p[0], y, p[1])
    for (a0, b0, h0), (a1, b1, h1) in zip(rows, rows[1:]):
        R.quad([v(a0, h1), v(a1, h1), v(b1, h1), v(b0, h1)], (0, 1, 0), STONE, (.80, .80, .78), step=3)
        f = np.array([a0[0] - a1[0] + b0[0] - b1[0], 0, a0[1] - a1[1] + b0[1] - b1[1]], float)
        R.quad([v(a0, h0), v(b0, h0), v(b0, h1), v(a0, h1)], f, STONE, (.66, .66, .65), step=3)
        R.quad([v(a0, h0 - th), v(a1, h1 - th), v(b1, h1 - th), v(b0, h0 - th)], (0, -1, 0), PAINT, (.86, .86, .85), step=3)
        q = [v(a0, h0), v(a1, h1), v(b1, h1), v(b0, h0)]
        o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
        for p, r in ((a0, a1), (b0, b1)):
            wall(o, p, r, (h0 - th, h1 - th), (h0 + rail, h1 + rail), .12, W)


def ang(c, r, a):
    return c[0] + r * math.cos(a), c[1] + r * math.sin(a)


def center(o):
    g = o.g
    ED = L.LC_OUT
    g0 = max(g.y1(*p) for p in ED) + K
    y, ys, yc, yt = g0 + FL, g0 + SOFF, g0 + CEIL, g0 + TOP
    P = G.pos(ED)
    gl = G.pos(G.grow([P], -.55, 'round')[0])
    # 楼板上的洞：两个采光井、两部楼梯
    hs = [G.disc(*c, WR, 28) for c in WELLS]
    n = 22
    arc = [SA2 + (SA1 - SA2) * i / n for i in range(n + 1)]
    hs.append([ang(SPI, SR1, a) for a in arc] + [ang(SPI, SR0, a) for a in arc[::-1]])
    d = math.dist(S0, S1)
    t = ((S1[0] - S0[0]) / d, (S1[1] - S0[1]) / d)
    nn = (-t[1], t[0])
    at = lambda u, w: (S0[0] + t[0] * u + nn[0] * w, S0[1] + t[1] * u + nn[1] * w)
    u0 = d * .24
    hs.append([at(u0, -SW / 2), at(d, -SW / 2), at(d, SW / 2), at(u0, SW / 2)])
    hs = [G.pos(h) for h in hs]

    def plate(poly, holes, yy, up, C, mat='flat', col=False):
        for q, h in G.tree(__import__('pyclipper').CT_DIFFERENCE, [poly], holes):
            v, T = G.triangulate(q, h)
            if col:
                o.col.append(np.array([(v[i][0], yy, v[i][1]) for tr in T for i in tr], float))
            if C:
                o.s.add(mat, [(a, yy, b) for a, b in v], (0, up, 0), v, T if up > 0 else [(i, k, j) for i, j, k in T], C=C)
            else:
                o.s.add(mat, [(a, yy, b) for a, b in v], (0, up, 0), v, T)
    plate(P, hs, ys, -1, (.86, .86, .85, .6))
    plate(P, hs, y, 1, (.70, .71, .71, .28), col=True)
    plate(gl, hs[:2], yc, -1, (.92, .92, .91, .6))
    plate(P, hs[:2], yt - .35, 1, W, col=True)
    o.s.add('shade', *(lambda v, T: ([(a, yt - .5, b) for a, b in v], (0, 1, 0), v, T))(*G.triangulate(P)))
    for h in hs[2:]:                                               # 洞口的板边
        for a, b in zip(h, h[1:] + h[:1]):
            m = ((b[1] - a[1]), -(b[0] - a[0]))
            l = math.hypot(*m) or 1
            q = (-m[0] / l, 0, -m[1] / l)
            o.s.quad('flat', *I.orient([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], ys, b[1]), (a[0], ys, a[1])], q), n=q, C=W)
    # 上下两道白檐，竖纹。下面那道北边高、别处低，像波浪
    sill = lambda nz: y + .62 + .75 * max(0, -nz) ** 1.5
    ring = G.resample(P + P[:1], .30)
    N = []
    for i in range(len(ring) - 1):
        a, b = ring[i - 1 if i else -2], ring[i + 1]
        l = math.dist(a, b)
        N.append(((b[1] - a[1]) / l, -(b[0] - a[0]) / l))
    ring = ring[:-1]
    H = [sill(v[1]) for v in N]
    for i, a in enumerate(ring):
        j = (i + 1) % len(ring)
        b = ring[j]
        q = (N[i][0], 0, N[i][1])
        for lo, h0, h1 in ((ys, H[i], H[j]), (yc, yt, yt)):
            o.s.quad('flat', *I.orient([(a[0], h0, a[1]), (b[0], h1, b[1]), (b[0], lo, b[1]), (a[0], lo, a[1])], q), n=q, C=W)
            ia, ib = (a[0] - N[i][0] * .5, a[1] - N[i][1] * .5), (b[0] - N[j][0] * .5, b[1] - N[j][1] * .5)
            o.s.quad('flat', *I.orient([(a[0], h0, a[1]), (b[0], h1, b[1]), (ib[0], h1, ib[1]), (ia[0], h0, ia[1])], (0, 1, 0)), n=(0, 1, 0), C=W)
            k = (-q[0], 0, -q[2])
            bot = y if lo == ys else yt - .35
            o.s.quad('flat', *I.orient([(ia[0], h0, ia[1]), (ib[0], h1, ib[1]), (ib[0], bot, ib[1]), (ia[0], bot, ia[1])], k), n=k, C=W)
            m = (a[0] + N[i][0] * .025, a[1] + N[i][1] * .025)
            o.s.box('flat', (m[0], (lo + h0) / 2, m[1]), (.13, h0 - lo - .06, .05), math.atan2(b[1] - a[1], b[0] - a[0]), top=False, C=(.84, .84, .835, .6))
    # 一圈玻璃，1.4 米一格
    gr = G.resample(gl + gl[:1], 1.4)
    for a, b in zip(gr, gr[1:]):
        m, l, yaw = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b), math.atan2(b[1] - a[1], b[0] - a[0])
        o.s.box('glass', (m[0], (y + .5 + yc) / 2, m[1]), (l, yc - y - .5, .03), yaw, top=False)
        o.s.box('flat', (a[0], (y + .5 + yc) / 2, a[1]), (.035, yc - y - .5, .09), yaw, top=False, C=(.34, .36, .38, .3))
        o.solid((m[0], (y + yc) / 2, m[1]), (l + .1, yc - y, .14), yaw)
    # 柱子
    for c in (W2(*q) for q in BIG):
        yy = g.y1(*c) + K
        cylinder(o, c, .34, yy - .2, ys, W, 20)
        cylinder(o, c, .34, y, yc, W, 20)
        o.post.append((c[0], yy, c[1], .34, yc - yy))
    for c in (W2(*q) for q in THIN):
        cylinder(o, c, .05, y, yc, W, 8)
        o.post.append((c[0], y, c[1], .06, yc - y - .1))
    # 底层的白色圆筒间、二层的卫生间
    c = W2(818, 443)
    yy = g.y1(*c) + K
    cylinder(o, c, 1.95, yy - .3, ys, W, 36)
    o.post.append((c[0], yy - .2, c[1], 1.95, ys - yy))
    c = W2(826, 450)
    cylinder(o, c, 2.4, y, yc, W, 36)
    o.post.append((c[0], y, c[1], 2.4, yc - y - .1))
    # 底层两个玻璃圆筒
    for c in (W2(580, 545), W2(605, 665)):
        yy = g.y1(*c) + K
        cylinder(o, c, 1.14, yy, ys, None, 24, mat='glass')
        for i in range(8):
            a = math.tau * i / 8
            q = ang(c, 1.15, a)
            o.s.box('flat', (q[0], (yy + ys) / 2, q[1]), (.05, ys - yy, .07), a, top=False, C=(.75, .77, .78, .3))
        o.post.append((c[0], yy - .2, c[1], 1.16, ys - yy))
    # 采光井：底下是圆花池和竹子，二层是带横框的玻璃筒，屋面开口
    for j, c in enumerate(WELLS):
        yy = g.y1(*c) + K
        cylinder(o, c, 1.5, yy - .3, yy + .42, W, 28)
        v, T = G.triangulate(G.disc(*c, 1.5, 28))
        o.s.add('flat', [(a, yy + .42, b) for a, b in v], (0, 1, 0), v, T, C=(.16, .12, .09, .9))
        cylinder(o, c, WR, ys, y, W, 28, inn=True)
        cylinder(o, c, WR, yc, yt - .35, W, 28, inn=True)
        cylinder(o, c, WR + .10, yt - .35, yt + .12, W, 28)
        cylinder(o, c, WR, yt - .35, yt + .12, W, 28, inn=True)
        cylinder(o, c, WR + .02, y, yc, None, 28, mat='glass')
        for i in range(8):
            a = math.tau * i / 8
            q = ang(c, WR + .03, a)
            o.s.box('flat', (q[0], (y + yc) / 2, q[1]), (.06, yc - y, .08), a, top=False, C=(.80, .82, .83, .3))
        for h in (y + .04, y + 1.2, yc - .05):
            cylinder(o, c, WR + .06, h - .04, h + .04, (.80, .82, .83, .3), 28)
        o.post.append((c[0], yy - .1, c[1], 1.5, .55))
        o.post.append((c[0], y, c[1], WR + .06, yc - y - .1))
        for i in range(15):                                        # 竹子：细杆加几簇叶
            a, r = i * 2.4, .28 + .7 * ((i * .37) % 1)
            q = ang(c, r, a)
            h = 4.6 + 2.6 * ((i * .61) % 1)
            o.s.box('flat', (q[0], yy + .42 + h / 2, q[1]), (.045, h, .045), a, C=(.34, .44, .16, .5))
            for e in (.55, .75, .95):
                o.put('bush', q[0], yy + .3 + h * e, q[1], a + e * 9, (.55, .75, .55), (1.0, 1.25, .62))
        for i in range(6):
            q = ang(c, .85, i * 1.05 + j)
            o.put('bush', q[0], yy + .34, q[1], i, (.75, .45, .75), (.85, 1.05, .7))
    st = Room(o, .55)
    # 直跑楼梯
    yy = g.y1(*S0) + K
    m = 20
    rows = [(at(d * i / m, -SW / 2), at(d * i / m, SW / 2), yy + (y - yy) * i / m) for i in range(m + 1)]
    flight(st, rows, nn)
    for a, b in ((at(u0 - .1, -SW / 2 - .06), at(d + 1.1, -SW / 2 - .06)), (at(u0 - .1, SW / 2 + .06), at(d, SW / 2 + .06)), (at(u0 - .1, -SW / 2 - .06), at(u0 - .1, SW / 2 + .06))):
        wall(o, a, b, y, y + 1.1, .14, W)
    # 旋转楼梯，外圈一道弧墙到顶
    yy = g.y1(*ang(SPI, 1.7, SA0)) + K
    m = 21
    rows = []
    for i in range(m + 1):
        a = SA0 + (SA1 - SA0) * i / m
        rows.append((ang(SPI, SR0, a), ang(SPI, SR1, a), yy + (y - yy) * i / m))
    flight(st, rows, None)
    for a, b in zip(arc, arc[1:]):
        wall(o, ang(SPI, SR1 + .08, a), ang(SPI, SR1 + .08, b), y, yc, .14, W)
        wall(o, ang(SPI, SR0 - .06, a), ang(SPI, SR0 - .06, b), y, y + 1.1, .10, W)
    wall(o, ang(SPI, SR0, SA2), ang(SPI, SR1, SA2), y, y + 1.1, .12, W)
    st.flush()
    # 顶灯：小圆筒灯，楼上楼下都是
    x0, z0, x1, z1 = min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)
    inn = G.grow([P], -1.6, 'round')
    for i in range(int((x1 - x0) / 3.2) + 1):
        for j in range(int((z1 - z0) / 3.2) + 1):
            c = (x0 + (i + .5) * 3.2, z0 + (j + .5) * 3.2)
            if not G.inside(inn, [c])[0] or G.inside(G.grow(hs, .3, 'round'), [c])[0]:
                continue
            for h in (ys, yc):
                v, T = G.triangulate(G.disc(*c, .11, 10))
                o.s.add('glow_warm', [(a, h - .012, b) for a, b in v], (0, -1, 0), v, [(p_, r_, q_) for p_, q_, r_ in T])
    cx, cz = L.LC
    for dx, dz in ((-6, -4), (5, -5), (-5, 6), (4, 5)):
        o.lights.append((cx + dx, yc - .5, cz + dz, 13, 1.1, 0))
        o.lights.append((cx + dx, ys - .4, cz + dz, 10, .7, 0))
    # 屋面：旋转楼梯上的圆天窗、直跑楼梯上的长条天窗
    v, T = G.triangulate(G.disc(*SPI, 1.0, 24))
    o.s.add('flat', [(a, yt - .28, b) for a, b in v], (0, 1, 0), v, T, C=(.24, .32, .36, .15))
    q = at(d * .6, 0)
    o.s.box('flat', (q[0], yt - .28, q[1]), (4.2, .2, .7), math.atan2(t[1], t[0]), C=(.62, .64, .65, .3))
    # 校名在东南凹进去的檐口上
    e = min(range(len(ring)), key=lambda i: math.dist(ring[i], W2(815, 570)))
    q, k = ring[e], N[e]
    sign(o, 'lc', (q[0] + k[0] * .5, yt - .72, q[1] + k[1] * .5), k, .8, 6)
    m = L.LC_SIGN
    yy = g.y1(*m) + K
    o.s.box('facade', (m[0], yy + .8, m[1]), (.7, 1.7, 9.0), 0, C=(.80, .79, .76), **wallk(GRANITE))
    o.solid((m[0], yy + .8, m[1]), (.7, 2, 9.0))
    sign(o, 'gate', (m[0] + .37, yy + .95, m[1]), (1, 0), .85, 8.4)
    o.L_lc = dict(c=[cx, cz], y=round(y, 2))
    o.under.append(dict(k='deck', p=[[round(a, 1), round(b, 1)] for a, b in G.resample(P + P[:1], 3)[:-1]], y=round(y, 2)))
    # 西边绕着架空层的三级矮台阶
    for i, r in enumerate((1.6, 2.3, 3.0)):
        q = G.grow([P], r, 'round')[0]
        for a, b in zip(q, q[1:] + q[:1]):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if m[0] < W2(400, 0)[0] - .5 and W2(0, 330)[1] < m[1] < W2(0, 660)[1]:
                yy = g.y1(*m) + K
                l, yaw = math.dist(a, b), math.atan2(b[1] - a[1], b[0] - a[0])
                o.s.box('flat', (m[0], yy + .05 + .08 * i, m[1]), (l + .1, .2 + .16 * i, .72), yaw, C=(.80, .80, .78, .7))
                o.solid((m[0], yy + .05 + .08 * i, m[1]), (l + .1, .2 + .16 * i, .72), yaw)
