"""家属区南头和中科大幼儿园门口，运动场主席台，近代物理楼的蓝玻璃楼梯间。

依据：学校三维校园地图的实拍全景（只看不用，不进游戏）——幼儿园和家属区 east_00105（2020-12-19），
运动场 east_0013、近代物理楼 east_0029（2021-10-09）；位置照 2026-03-13 卫星图。
幼儿园的猫头鹰标志、横幅文字没有照搬，只写园名。"""
import math
import random
import numpy as np
import geo as G
import layout as L
from build import fq, BLANK, CURTAIN, TILE, GRANITE, CONC, PAINT, METAL, SMALL
from builds import ring, band, sgn, wk
from east_ext import Ed, eds, x_door

K = L.KERB
PINK = (.86, .69, .61)
GREY = (.60, .58, .55)
NAVY = (.075, .11, .34, .45)


def _ed(a, c, side):
    """a→c 的一段墙；side：外侧朝哪个点"""
    d = math.dist(a, c)
    t = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
    n = (-t[1], t[0])
    if (side[0] - a[0]) * n[0] + (side[1] - a[1]) * n[1] < 0:
        n = (-n[0], -n[1])
    return Ed(a, c, t, n, d)


def lattice(o, a, c, side, gap=()):
    """预制花格围墙：下面水泥矮墙，上面一格格套方，墩子隔开（east_00105）"""
    e = _ed(a, c, side)
    n = max(1, round(e.d / 2.4))
    w = e.d / n
    LC = (.74, .71, .66, .8)
    for i in range(n):
        u0, u1 = i * w, (i + 1) * w
        if any(g0 < (u0 + u1) / 2 < g1 for g0, g1 in gap):
            continue
        y = o.g.y1(*e.P((u0 + u1) / 2)) + K
        e.st(o, u0, u1, y - .5, y + .95, .24, GREY, CONC, -.12)
        for u in (u0, u1):
            e.st(o, u - .15, u + .15, y - .5, y + 1.82, .32, GREY, CONC, -.16)
        e.box(o, u0 + .1, u1 - .1, y + 1.68, y + 1.78, .20, LC, -.10, bottom=True)
        m = 3
        s = (w - .3) / m
        for j in range(m):                                            # 套方：一个大框，里面一个小框，横竖连起来
            c0, yc = u0 + .15 + s * (j + .5), y + 1.32
            for r in (s * .43, s * .20):
                h = min(r, .33)
                for x0, x1, y0, y1 in ((-r, r, h - .05, h), (-r, r, -h, -h + .05), (-r, -r + .05, -h, h), (r - .05, r, -h, h)):
                    e.box(o, c0 + x0, c0 + x1, yc + y0, yc + y1, .10, LC, -.05, bottom=True)
            e.box(o, c0 - s * .5, c0 - s * .20, yc - .03, yc + .03, .10, LC, -.05, bottom=True)
            e.box(o, c0 + s * .20, c0 + s * .5, yc - .03, yc + .03, .10, LC, -.05, bottom=True)
        e.solid(o, u0, u1, y - .4, y + 1.8, .30, -.15)


def x_bay(o, b):
    """老住宅的粉色凸窗：从二层到顶一摞，窗是一圈，窗上有彩色遮阳篷（east_00105）"""
    y, yt = b['y0'], b['ytop']
    rng = random.Random(int(b['fp'][0][0] * 10))
    AW = ((.18, .36, .62, .7), (.45, .30, .55, .7), (.20, .45, .36, .7), (.22, .40, .66, .7))
    for e in eds(b['fp'], lambda e: e.d > 8 and (e.nn[1] > .7 or e.nn[0] < -.7)):
        west = e.nn[0] < -.7
        k = 2 if west else max(2, round(e.d / 8.5))
        for i in range(k):
            u = e.d * (i + .5) / k
            w, dep = 1.7, 1.25
            if u - w < .4 or u + w > e.d - .4:
                continue
            n = max(1, round((yt - y - 1.0) / 2.9))
            fh = (yt - y - .6) / n
            for f in range(n):
                ya = y + .6 + f * fh
                if f:
                    e.st(o, u - w, u + w, ya, ya + .95, dep, PINK, TILE)
                    e.box(o, u - w + .05, u + w - .05, ya + .95, ya + fh - .12, dep - .08, (.10, .14, .16, .15))
                    for q in range(5):
                        v = u - w + .04 + (2 * w - .08) * q / 4
                        e.box(o, v - .035, v + .035, ya + .95, ya + fh - .12, .06, (.86, .87, .86, .4), dep - .09)
                    for d in (.02, dep / 2):
                        for v in (u - w, u + w):
                            e.box(o, v - .03, v + .03, ya + .95, ya + fh - .12, .06, (.86, .87, .86, .4), d)
                    e.st(o, u - w - .05, u + w + .05, ya + fh - .14, ya + fh, dep + .08, (.80, .74, .68), CONC)
                    if rng.random() < .55:
                        c = rng.choice(AW)
                        e.box(o, u - w * .9, u + w * .9, ya + fh - .42, ya + fh - .36, .75, c, dep, bottom=True)
                        e.box(o, u - w * .9, u + w * .9, ya + fh - .60, ya + fh - .36, .04, c, dep + .73, bottom=True)
            e.solid(o, u - w, u + w, y + .6 + fh, yt, dep)


def kin(o):
    """幼儿园门口：蓝色拱门、蓝色传达室、写园名的灰墙，门口斑马线和凸面镜"""
    import monument as M
    g = o.g
    Y = lambda x, z: g.y1(x, z) + K
    # 传达室
    y = Y(806, 29)
    BL, TR = (.24, .58, .82), (.88, .92, .94, .5)
    o.s.box('facade', (806.6, y + 1.35, 29.0), (3.4, 3.3, 5.6), 0, C=BL, **wk(PAINT))
    o.s.box('flat', (806.6, y + 3.08, 29.0), (3.9, .18, 6.1), 0, bottom=True, C=TR)
    o.s.box('flat', (806.6, y + 3.24, 29.0), (3.6, .16, 5.8), 0, C=(.30, .62, .84, .5))
    o.solid((806.6, y + 1.5, 29.0), (3.4, 3.2, 5.6))
    w = Ed((804.9, 26.2), (804.9, 31.8), (0, 1), (-1, 0), 5.6)
    for u in (1.4, 4.0):
        w.box(o, u - .62, u + .62, y + .95, y + 2.35, .05, (.86, .90, .92, .4), .01)
        w.box(o, u - .52, u + .52, y + 1.03, y + 2.27, .04, (.09, .13, .16, .15), .03)
        for s in (-1, 1):                                             # 玫红窗帘
            w.box(o, u + s * .66 - .13, u + s * .66 + .13, y + 1.25, y + 2.55, .09, (.80, .16, .40, .8), .05)
        w.box(o, u - .85, u + .85, y + 2.42, y + 2.66, .14, (.80, .16, .40, .8), .05, bottom=True)
    # 写园名的灰墙，斜着接到路口，再顺着小路往南
    e = _ed((804.8, 32.0), (802.9, 40.6), (790, 34))
    y = Y(803.5, 36)
    e.st(o, 0, e.d, y - .5, y + 2.5, .28, GREY, CONC, -.14)
    e.box(o, -.05, e.d + .05, y + 2.5, y + 2.6, .38, (.70, .69, .66, .7), -.19, bottom=True)
    e.solid(o, 0, e.d, y - .4, y + 2.6, .30, -.15)
    q = e.P(e.d / 2, .16)
    sgn(o, 'kin', (q[0], y + 1.45, q[1]), e.nn, 1.35, mx=6.4)
    f = _ed((802.9, 40.6), (803.4, 47.5), (790, 44))
    f.st(o, 0, f.d, y - .5, y + 2.7, .28, (.64, .59, .52), CONC, -.14)
    f.solid(o, 0, f.d, y - .4, y + 2.7, .30, -.15)
    f = _ed((806.9, 17.4), (815.5, 12.6), (808, 8))
    f.st(o, 0, f.d, y - .5, y + 2.3, .28, GREY, CONC, -.14)
    f.solid(o, 0, f.d, y - .4, y + 2.3, .30, -.15)
    # 蓝色拱门：一大一小两个弯，大的头上两只尖角、两道笑眼
    x = 806.8
    y = Y(x, 21.5)

    def arc(zc, yc, r, a0, a1, th, n):
        P = [(x, yc + r * math.sin(a0 + (a1 - a0) * i / n), zc + r * math.cos(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        for a, b in zip(P, P[1:]):
            M.tube(o, a, b, th, th, NAVY, 1.0, 8)
    arc(20.4, y + .9, 2.45, math.radians(-18), math.radians(198), .30, 18)
    arc(24.5, y + .3, 1.35, math.radians(-8), math.radians(150), .22, 12)
    for s in (-1, 1):
        a = math.radians(90 + s * 30)
        p = (x, y + .9 + 2.6 * math.sin(a), 20.4 + 2.6 * math.cos(a))
        M.tube(o, p, (x, p[1] + .62, p[2] + (.30 if math.cos(a) > 0 else -.30)), .26, .03, NAVY, 1.0, 7)
        for i in range(4):
            t0, t1 = math.radians(200 + i * 35), math.radians(200 + (i + 1) * 35)
            c = (y + 3.42, 20.4 + s * .62)
            M.tube(o, (x - .29, c[0] + .20 * math.sin(t0), c[1] + .20 * math.cos(t0)), (x - .29, c[0] + .20 * math.sin(t1), c[1] + .20 * math.cos(t1)), .035, .035, (.94, .95, .96, .5), 1.0, 5)
    for z in (17.75, 22.95, 25.7):
        o.solid((x, y + 1.0, z), (.6, 2.4, .6))
    # 白色伸缩门，关着
    for i in range(27):
        z = 17.9 + i * .31
        o.s.box('flat', (x + .75, y + .62, z), (.26 if i % 2 else .10, 1.24, .05), 0, top=False, C=(.90, .91, .90, .4))
    for h in (.12, .70, 1.22):
        o.s.box('flat', (x + .75, y + h, 21.95), (.07, .05, 8.2), 0, bottom=True, C=(.90, .91, .90, .4))
    o.solid((x + .75, y + .7, 21.95), (.35, 1.4, 8.4))
    # 凸面镜
    mx, mz = 779.6, 21.4
    y = Y(mx, mz)

    def mirror():
        M.tube(o, (mx, y - .1, mz), (mx, y + 2.5, mz), .045, .045, (.80, .80, .80, .4), 1.0, 8)
        c_, r_ = np.array((mx + .08, y + 2.75, mz - .08)), np.array((.707, 0, .707))
        R = [c_ + .46 * (r_ * math.cos(i * math.tau / 20) + np.array((0, math.sin(i * math.tau / 20), 0))) for i in range(20)]
        for a, b in zip(R, R[1:] + R[:1]):
            M.tube(o, a, b, .06, .06, (.92, .28, .08, .5), 1.0, 6)
        n = np.array((.707, 0, -.707))
        for s in (1, -1):
            T = [(0, i + 1, (i + 1) % 20 + 1) for i in range(20)]
            P = np.array([c_ + n * s * .06, *R])
            if np.dot(np.cross(P[2] - P[0], P[1] - P[0]), n * s) < 0:
                T = [(a, c, b) for a, b, c in T]
            o.s.add('flat', P, tuple(n * s), (0, 0), T, C=(.62, .70, .74, .05) if s > 0 else (.55, .56, .57, .6))
    o.piece('mirror', 'mirror', (mx, y, mz), 0, mirror)
    o.pole(mx, y, mz, .06, 2.4)
    # 斑马线
    for i in range(6):
        c = (797.4, 17.4 + i * .85)
        Q = [(c[0] - 1.5, c[1] - .22), (c[0] + 1.5, c[1] - .22), (c[0] + 1.5, c[1] + .22), (c[0] - 1.5, c[1] + .22)]
        o.s.quad('mark', *[(a, g.y1(a, b) + .02, b) for a, b in Q], n=(0, 1, 0), C=(.86, .86, .84, .7))


def stand(o):
    """西看台：砖色高台基，中间主席台有大顶棚，两边一排排深绿座椅（east_0013，2021-10-09）；
    顶棚位置和大小照 2026-03-13 卫星图：东西 13 米，南北 24 米"""
    X = lambda z: 284.4 + (z - 232) / 129 * 8
    e = _ed((X(358), 358.0), (X(236), 236.0), (330, 300))
    U = lambda z: (358.0 - z) / 122 * e.d
    y = min(o.g.y1(*e.P(u, .6)) for u in np.linspace(0, e.d, 12)) + K
    BR, H = (.47, .40, .39), 1.9
    s0, s1 = U(308.5), U(284.5)                                        # 主席台
    GN, RL = (.07, .16, .13, .5), (.10, .36, .24, .5)
    for a, c in ((0, s0), (s1, e.d)):
        e.st(o, a, c, y - .7, y + H, 5.4, BR, TILE, -5.4)
        e.solid(o, a, c, y - .6, y + H, 5.4, -5.4)
        for i in range(5):                                             # 五排，越往后越高
            h = y + H + .38 * (i + 1)
            e.st(o, a + .05, c - .05, y + H - .1, h, .82, (.62, .61, .59), CONC, -1.95 - .82 * i)
            e.solid(o, a + .05, c - .05, y + H, h, .82, -1.95 - .82 * i)
            n = int((c - a - 1.2) / .52)
            for j in range(n):
                if j % 24 in (22, 23):                                 # 过道
                    continue
                u = a + .6 + j * .52
                e.box(o, u + .03, u + .47, h, h + .07, .40, GN, -1.75 - .82 * i, bottom=False)
                e.box(o, u + .03, u + .47, h + .05, h + .36, .05, GN, -1.90 - .82 * i)
        m = int((c - a) / 2.0)                                         # 前沿、背后的绿栏杆
        for off, base_ in ((-.10, y + H), (-5.38, y + H + 1.9)):
            for r in (.55, 1.0):
                e.box(o, a, c, base_ + r - .025, base_ + r + .025, .05, RL, off, bottom=True)
            for j in range(m + 1):
                u = a + (c - a) * j / m
                e.box(o, u - .03, u + .03, base_, base_ + 1.0, .05, RL, off)
            e.solid(o, a, c, base_, base_ + 1.0, .08, off)
        k = int((c - a) / 6.5)
        for j in range(k):                                             # 台基上的小窗
            u = a + (c - a) * (j + .5) / k
            e.box(o, u - .6, u + .6, y + 1.05, y + 1.42, .03, (.86, .86, .84, .5), .005)
            e.box(o, u - .54, u + .54, y + 1.10, y + 1.37, .03, (.07, .08, .09, .2), .02)
    # 主席台
    D, T = 12.6, y + 7.7
    W = (.56, .57, .59)
    e.st(o, s0, s1, y - .7, y + H, D, BR, TILE, -D)
    e.solid(o, s0, s1, y - .6, y + H, D, -D)
    e.box(o, s0 + 8.2, s1 - 8.2, y + .02, y + 1.6, .04, (.10, .10, .11, .3), .005)
    e.st(o, s0, s1, y + H, T, .35, W, TILE, -D)                         # 背墙
    e.st(o, s0 + 2.4, s1 - 2.4, y + H, T - .5, .25, (.50, .52, .56), TILE, -6.2)
    e.solid(o, s0, s1, y + H, T, .4, -6.25)
    for a, c in ((s0 + .3, s0 + 2.6), (s1 - 2.6, s1 - .3)):             # 两头的墙，前沿留出过道
        e.st(o, a, c, y + H, T, D - 1.6, W, TILE, -D)
        e.solid(o, a, c, y + H, T, D - 1.6, -D)
        e.box(o, a + .5, c - .5, T - 1.5, T - .7, .35, (.10, .10, .11, .4), -1.6, bottom=True)      # 音箱
    # 大顶棚：前高后低，前沿往外挑；木色斜底，金色压边，顶面白
    a, c = s0 - .9, s1 + .9
    f0, f1 = 1.5, -D - .3
    yf, yb = T + 1.25, T + .35
    q = lambda u, d, h: (*[v for v in (e.P(u, d)[0], h, e.P(u, d)[1])],)
    A, B, C_, D_ = q(a, f0, yf), q(c, f0, yf), q(c, f1, yb), q(a, f1, yb)
    import inner as I
    o.s.quad('flat', *I.orient([A, B, C_, D_], (0, 1, 0)), n=(0, 1, 0), C=(.90, .90, .89, .6))
    lo = [q(a + 1.6, -1.8, T - .02), q(c - 1.6, -1.8, T - .02)]
    o.s.quad('flat', *I.orient([q(a, f0, yf - .5), q(c, f0, yf - .5), lo[1], lo[0]], (0, -1, 0)), n=(e.nn[0] * .4, -.92, e.nn[1] * .4), C=(.62, .40, .27, .5))
    o.s.quad('flat', *I.orient([lo[0], lo[1], q(c - 1.6, f1, T - .02), q(a + 1.6, f1, T - .02)], (0, -1, 0)), n=(0, -1, 0), C=(.60, .60, .60, .7))
    e.box(o, a, c, yf - .55, yf + .04, .12, (.70, .55, .34, .35), f0, bottom=True)
    for u, sg in ((a, -1), (c, 1)):
        n = (e.t[0] * sg, 0, e.t[1] * sg)
        o.s.quad('flat', *I.orient([q(u, f0, yf), q(u, f1, yb), q(u, f1, yb - .55), q(u, f0, yf - .55)], n), n=n, C=(.70, .55, .34, .35))
        v = u - sg * 1.6
        o.s.quad('flat', *I.orient([q(u, f0, yf - .5), q(u, f1, yb - .5), q(v, f1, T - .02), q(v, -1.8, T - .02)], (0, -1, 0)), n=(n[0] * .5, -.86, n[2] * .5), C=(.62, .40, .27, .5))
    o.s.quad('flat', *I.orient([D_, C_, q(c, f1, yb - .55), q(a, f1, yb - .55)], (-e.nn[0], 0, -e.nn[1])), n=(-e.nn[0], 0, -e.nn[1]), C=(.80, .80, .79, .6))
    e.solid(o, a, c, T, T + .9, D + 1.6, -D - .2)
    # 台前栏杆、两边往外下的台阶
    st = 3.7
    for r in (.55, 1.0):
        e.box(o, s0 + st + 1.2, s1 - st - 1.2, y + H + r - .03, y + H + r + .03, .05, (.76, .77, .78, .3), -.10, bottom=True)
    e.solid(o, s0 + st + 1.2, s1 - st - 1.2, y + H, y + H + 1.0, .08, -.12)
    for j in range(9):
        u = s0 + st + 1.2 + (s1 - s0 - 2 * st - 2.4) * j / 8
        e.box(o, u - .03, u + .03, y + H, y + H + 1.0, .05, (.76, .77, .78, .3), -.10)
    n = 12
    for sg, u0 in ((1, s0 + .1), (-1, s1 - .1)):
        for i in range(n):
            u = u0 + sg * i * .30
            h = y + H * (i + 1) / n
            p, r = sorted((u, u + sg * .30))
            e.st(o, p, r, y - .3, h, 1.3, (.62, .60, .58), CONC, 0)
        L_ = n * .30
        p, r = sorted((u0 + sg * L_, u0 + sg * (L_ + .9)))
        e.st(o, p, r, y - .3, y + H, 1.3, (.62, .60, .58), CONC, 0)
        e.solid(o, p, r, y - .3, y + H, 1.3, 0)
        V = [(e.P(u0, 0), y - .02), (e.P(u0 + sg * L_, 0), y + H), (e.P(u0 + sg * L_, 1.3), y + H), (e.P(u0, 1.3), y - .02)]
        V = [(v[0], h, v[1]) for v, h in V]
        o.col.append(np.array([V[0], V[1], V[2], V[0], V[2], V[3]], float))
        for i in range(0, n + 1, 3):                                   # 外侧扶手
            u, h = u0 + sg * i * .30, y + H * i / n
            e.box(o, u - .025, u + .025, h, h + .95, .05, (.76, .77, .78, .3), 1.22)
            if i < n:
                e.box(o, *sorted((u, u + sg * .9)), h + .93 + H / n * 1.5, h + .98 + H / n * 1.5, .05, (.76, .77, .78, .3), 1.22, bottom=True)
        p, r = sorted((u0 + sg * .3, u0 + sg * (L_ + .9)))
        e.solid(o, p, r, y, y + H + .9, .06, 1.25)
        L.KEEP2.append([e.P(p, 0), e.P(r, 0), e.P(r, 3), e.P(p, 3)])


def x_phy(o, b):
    """近代物理楼东面：南头蓝玻璃圆楼梯间，北头一条蓝玻璃，中间门厅、灰铝板大雨篷，底下两层红花岗石"""
    y, yt = b['y0'], b['ytop']
    BLU, RED, AL = (.16, .52, 1.0), (.60, .43, .37), (.66, .66, .65)
    e = max(eds(b['fp'], lambda e: e.nn[0] > .8), key=lambda e: e.d)
    U = lambda z: min(max(e.u(455, z), 0), e.d)
    lo = min(o.g.y1(*e.P(u, 1)) for u in np.linspace(0, e.d, 8)) - .4
    # 圆楼梯间：一层一道灰箍
    c = e.P(U(639.0), 1.6)
    P = G.disc(c[0], c[1], 2.9, 20) if G.area(G.disc(c[0], c[1], 2.9, 20)) > 0 else G.disc(c[0], c[1], 2.9, 20)[::-1]
    P = [(c[0] + 2.9 * math.cos(i * math.pi / 10), c[1] + 2.9 * math.sin(i * math.pi / 10)) for i in range(20)]
    P = G.pos(P)
    top = yt + 2.4
    n = max(2, round((top - y - .6) / 3.7))
    fh = (top - y - .6) / n
    ring(o, P, lo, y + .6, BLANK, 3, 3, (.62, .60, .57), CONC, 0, col=False)
    ring(o, P, y + .6, top, CURTAIN, .9, fh / 3, BLU, METAL, n * 3, col=False)
    for i in range(n + 1):
        band(o, P, y + .6 + i * fh - .16, y + .6 + i * fh + .16, .10, (.62, .60, .56, .6))
    v, tr = G.triangulate(P)
    o.s.add('facade', [(a, top + .16, q) for a, q in v], (0, 1, 0), v, tr, C=(.60, .59, .57), **wk(CONC))
    o.solid((c[0], (lo + top) / 2, c[1]), (4.1, top - lo, 4.1), 0)
    o.solid((c[0], (lo + top) / 2, c[1]), (4.1, top - lo, 4.1), math.pi / 4)
    # 北头直的一条蓝玻璃
    a, d = sorted((U(605.7), U(610.3)))
    e.box(o, a - .25, d + .25, y, yt + .8, .55, (.80, .77, .72, .7))
    m = max(2, round((yt - y) / 3.7))
    fq(o, e.P(a, .58), e.P(d, .58), y + .3, yt + .4, CURTAIN, (d - a) / 3, (yt - y + .1) / m / 2, .4, BLU, METAL, 0, y, m * 2, e.nn)
    for i in range(m + 1):
        yy = y + .3 + (yt - y + .1) * i / m
        e.box(o, a, d, yy - .14, yy + .14, .10, (.62, .60, .56, .6), .56, bottom=True)
    e.solid(o, a - .25, d + .25, lo, yt, .6)
    # 门厅
    u = U(623.5)
    a, d = u - 7.5, u + 7.5
    e.st(o, a - 1.2, d + 1.2, y + 4.4, y + 7.0, .9, RED, GRANITE)
    x_door(o, dict(b, door_at=u))
    for i in range(6):                                                 # 斜底灰铝板大雨篷
        p, q = a + 15 * i / 6 + .03, a + 15 * (i + 1) / 6 - .03
        F = lambda w, dd, h: (e.P(w, dd)[0], h, e.P(w, dd)[1])
        import inner as I
        o.s.quad('flat', *I.orient([F(p, 4.2, y + 5.9), F(q, 4.2, y + 5.9), F(q, 4.2, y + 4.7), F(p, 4.2, y + 4.7)], (e.nn[0], 0, e.nn[1])), n=(e.nn[0], 0, e.nn[1]), C=(*AL, .35))
        o.s.quad('flat', *I.orient([F(p, 4.2, y + 4.7), F(q, 4.2, y + 4.7), F(q, .9, y + 4.0), F(p, .9, y + 4.0)], (0, -1, 0)), n=(e.nn[0] * .2, -.98, e.nn[1] * .2), C=(.42, .42, .42, .4))
    e.box(o, a, d, y + 5.9, y + 6.0, 4.2, (.55, .55, .54, .6))
    for w, sg in ((a, -1), (d, 1)):
        nn = (e.t[0] * sg, 0, e.t[1] * sg)
        F = lambda dd, h: (e.P(w, dd)[0], h, e.P(w, dd)[1])
        o.s.quad('flat', *I.orient([F(0, y + 5.9), F(4.2, y + 5.9), F(4.2, y + 4.7), F(.9, y + 4.0)], nn), n=nn, C=(*AL, .35))
    e.solid(o, a, d, y + 4.0, y + 6.0, 4.2)


def taihu(o):
    """太湖路中间的灰色护栏和两条黄线（街景 2022-09-20）；路口、水马附近断开"""
    ln = L.ROADS['thn']['line']
    g = o.g
    GR = (.52, .54, .56, .5)
    tot = G.cum(ln)[-1]
    n = int(tot / 2.4)
    for i in range(n):
        (x, z), t = G.at(ln, (i + .5) * 2.4)
        (a, b), _ = G.at(ln, i * 2.4)
        if not (278 < x < 312 or 350 < x < 362 or 384 < x < 545 or 600 < x < 690 or 722 < x < 800):
            continue
        y = g.y1(x, z)
        yaw = math.atan2(t[1], t[0])

        def rail():
            for h in (.28, .92):
                o.s.box('flat', (x, y + h, z), (2.4, .05, .05), yaw, bottom=True, C=GR)
            for k in range(9):
                u = -1.2 + .13 + k * .267
                o.s.box('flat', (x + t[0] * u, y + .60, z + t[1] * u), (.03, .62, .03), yaw, top=False, C=GR)
            o.s.box('flat', (a, y + .50, b), (.12, 1.0, .12), yaw, C=GR)
            o.s.box('flat', (a, y + .05, b), (.34, .10, .50), yaw, C=(.60, .61, .62, .6))
        o.piece('rail', 'rail', (x, y, z), yaw, rail)
        o.solid((x, y + .5, z), (2.4, 1.0, .12), yaw, soft=True)


def build(o):
    import m18
    m18.build(o)
    kin(o)
    taihu(o)
    lattice(o, (779.2, 13.6), (800.5, 13.6), (790, 20), gap=((8.5, 10.8),))
    lattice(o, (779.0, -11.0), (779.2, 13.6), (770, 0), gap=((9.0, 11.2),))
